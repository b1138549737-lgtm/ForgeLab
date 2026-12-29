"""Read tabular attachments in memory. No extraction, Office automation or macros."""
from pathlib import Path, PurePosixPath
from io import BytesIO
from itertools import islice
import re
import stat
from zipfile import ZipFile, BadZipFile
from src.web_intake.bom import LIMIT, sources, table_rows

MAX_BYTES=8*1024*1024
SHEET_TYPES=(".xlsx",".csv",".tsv",".txt",".md")
FORMATS=(*SHEET_TYPES,".zip")

def _archive(blob):
    z=ZipFile(BytesIO(blob))
    files=z.infolist()
    if len(files)>1200 or sum(f.file_size for f in files)>64*1024*1024:
        raise ValueError("压缩包过大，请单独选择物料文件。")
    for f in files:
        p=PurePosixPath(f.filename.replace("\\","/"))
        if (p.is_absolute() or ".." in p.parts or ":" in f.filename or f.flag_bits & 1 or
                stat.S_ISLNK(f.external_attr>>16) or len(f.filename)>400):
            raise ValueError("不处理加密、越界或带链接的归档。")
    return z

def _workbook(blob,label):
    with _archive(blob) as z:
        if any(n.lower().endswith((".bin",".vba")) or n.startswith("xl/externalLinks/")
               or n.lower().startswith("xl/embeddings/") for n in z.namelist()):
            raise ValueError("不解析含宏、外部引用或嵌入对象的表格。")
        if sum(f.file_size for f in z.infolist())>16*1024*1024:
            raise ValueError("工作簿展开过大。")
    from openpyxl import load_workbook
    from openpyxl.xml import DEFUSEDXML
    if not DEFUSEDXML:
        raise ValueError("缺少 XML 保护，请改用 CSV。")
    book=load_workbook(BytesIO(blob),read_only=True,data_only=False,keep_links=False)
    groups=[]
    try:
        if len(book.worksheets)>12:
            raise ValueError("工作表过多，请单独导出目标工作表。")
        for sheet in book.worksheets:
            if sheet.sheet_state!="visible":continue
            sheet.reset_dimensions()
            matrix=[]
            for row in islice(sheet.iter_rows(max_col=55),LIMIT+1):
                if len(matrix)>=LIMIT:
                    raise ValueError("工作表超过 800 行，请拆分。")
                matrix.append(["公式待核" if c.data_type=="f" else c.value for c in row])
            name=f"{label} / {sheet.title}"
            rows=table_rows(matrix,name)
            if rows: groups.append(dict(title=name,rows=rows))
    finally:
        book.close()
    return groups

def decode_file(name,blob,*,allow_zip=True):
    suffix=Path(name).suffix.lower()
    if not blob or len(blob)>MAX_BYTES:
        raise ValueError("请输入非空且不超过 8 MiB 的文件。")
    try:
        if suffix==".zip" and allow_zip:
            with _archive(blob) as z:
                candidates=[f for f in z.infolist() if not f.is_dir() and f.file_size<=MAX_BYTES
                            and not Path(f.filename).name.startswith(("~$","."))
                            and Path(f.filename).suffix.lower() in SHEET_TYPES
                            and (re.search(r"bom|物料|采购|元件|元器件|材料清单|parts.list",f.filename,re.I)
                                 or Path(f.filename).suffix.lower() in (".csv",".tsv",".xlsx"))]
                if len(candidates)>10 or sum(f.file_size for f in candidates)>12*1024*1024:
                    raise ValueError("候选太多，请单独选择 BOM。")
                groups=[]
                for f in candidates:
                    try:
                        groups+=decode_file(f.filename,z.read(f),allow_zip=False)
                    except ValueError:
                        continue
                return groups
        if suffix==".xlsx":
            return _workbook(blob,name)
        if suffix not in SHEET_TYPES: raise ValueError("请用 XLSX、CSV、TSV 或 ZIP。旧 XLS 需另存。")
        if blob.startswith((b"\xff\xfe",b"\xfe\xff")):
            text=blob.decode("utf16")
        else:
            try: text=blob.decode("utf-8-sig")
            except UnicodeDecodeError: text=blob.decode("gb18030")
        if "\x00" in text or len(text)>48000 or len(text.splitlines())>LIMIT:
            raise ValueError("文本过长或含二进制内容，请拆分。")
        return sources(text,[],origin=name)
    except (BadZipFile,UnicodeError,KeyError,RuntimeError,NotImplementedError,EOFError,OverflowError):
        raise ValueError("表格无法读取，可能损坏或不受支持。") from None

def read_local_bytes(path, *, limit=MAX_BYTES):
    p=Path(path)
    if not p.is_absolute() or str(p).startswith("\\\\") or ":" in str(p)[2:]:
        raise ValueError("请选择本机盘符中的普通文件。")
    for item in (*p.parents,p):
        info=item.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info,"st_file_attributes",0)&0x400:
            raise ValueError("不读取链接或重解析点。")
    if not stat.S_ISREG(info.st_mode) or info.st_size>limit:
        raise ValueError(f"请选择普通文件，最大 {limit//1048576} MiB。大包请单独选择 BOM、固件或源码。")
    with p.open("rb") as handle:
        data=handle.read(limit+1)
        if len(data)>limit:raise ValueError("文件大小变化，请重新选择。")
        return data

def read_local(path):
    return decode_file(Path(path).name,read_local_bytes(path))

def append_linked_tables(data):
    """Open at most one first-party public BOM link. Never enumerate remote URLs."""
    from src.web_intake.public_page import public_bom_bytes
    from src.web_intake.fetch import FetchError
    from urllib.parse import urlsplit
    project=data.get("source_url","")
    if data.get("source_status")!="live" or urlsplit(project).hostname!="oshwhub.com":
        return data
    for item in data.get("items",[]):
        name=item.get("filename") or ""
        url=item.get("url","")
        if (item.get("access_kind")!="direct_artifact" or not url or urlsplit(url).hostname!="oshwhub.com" or
                not re.search(r"bom|元件|元器件|物料|采购|材料清单",name+" "+item.get("title",""),re.I)
                or Path(name).suffix.lower() not in (".csv",".xlsx",".zip")):
            continue
        try:
            batches=decode_file(name,public_bom_bytes(url,project))
            data["source_detail"]="已读取公开说明和一份站内 BOM 直链。未访问网盘、登录内容或运行附件。"
            data.setdefault("bom_sources",[]).extend(batches)
            data["bom_notice"]="已读取站内表格附件。" if batches else "附件可读，但未识别出数量表头。"
        except (OSError,ValueError,FetchError,RuntimeError):
            data["bom_notice"]="未能解析站内附件，请在原页核对后手动导入。"
        break
    return data


def read_picture(path):
    """Windows' local OCR, no cloud or image persistence. Retain only as provisional hints."""
    import subprocess,os
    from .picture import recognize
    try:
        text=recognize(path)
    except (ValueError,subprocess.SubprocessError,OSError) as error:
        raise ValueError("本机 OCR 无法识别。请用清晰的 PNG、JPEG，或改用表格。") from error
    from src.web_intake.bom import clean
    from src.web_intake.discovery import PART,ASSEMBLE,CAUTION
    notes=[x[:105] for x in (clean(s) for s in text.splitlines()) if x and
            (PART.search(x) or ASSEMBLE.search(x) or CAUTION.search(x) or re.search("[a-zA-Z]{2,7}[0-9]{2,}",x))]
    result=sources(text,[],origin="本地图片")
    for source in result:
        for row in source["rows"]:
            row.update(status="图片待核",basis="OCR 识别，逐项对照原图")
    return result,"\n".join(notes[:50]) or text[:1200]
