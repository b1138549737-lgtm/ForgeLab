"""Read a user-opened sample only. Never open/activate/close projects or change settings."""
import argparse
import base64
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import stat
import subprocess
from .diagram import _analyze, digest

REPO = Path(__file__).resolve().parents[2]
EX = REPO / "examples" / "eda"
EXE = Path(r"D:\tool2\lceda-pro\lceda-pro.exe")

def safe_local(path, root, *, allow_missing=False):
    """Fail closed on all reparse points below root and on resolved escapes."""
    root = root.absolute()
    path = path.absolute()
    suffix = path.relative_to(root)
    for directory in (root, *(root.joinpath(*suffix.parts[:n])
                              for n in range(1,len(suffix.parts)+1))):
        try:
            info = directory.lstat()
        except FileNotFoundError:
            if allow_missing:
                continue
            raise
        if stat.S_ISLNK(info.st_mode) or getattr(info,"st_file_attributes",0) & 0x400:
            raise ValueError("Reparse point or symbolic link in capture path")
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("Capture path outside project")
    return path


def call(args, timeout=90):
    p = subprocess.run([str(EXE), *args], capture_output=True, timeout=timeout, check=True)
    data = json.loads(p.stdout.decode("utf-8-sig").strip())
    if data.get("ok") is not True:
        raise ValueError("EDA command failed: " + str(data.get("error","unknown")))
    return data


def snapshot(project):
    files = {}
    for path in project.parent.rglob("*"):
        if path.is_symlink() or getattr(path.lstat(),"st_file_attributes",0) & 0x400:
            raise ValueError("link not allowed inside sample")
        if path.is_file() and path.suffix.lower() in {".eprj3",".esch2",".ecfg",".evar",".epcb2",".epan2"}:
            if project.parent not in path.resolve().parents:
                raise ValueError("sample escape")
            files[path.relative_to(project.parent).as_posix()] = digest(path.read_bytes())
    return digest(json.dumps(files,sort_keys=True).encode()), files


def select_session(rows, project, session):
    found = [r for r in rows if r.get("sessionId")==session and
             str(r.get("status","")).lower() in {"alive","open","opened","ready","active","running","connected"} and
             isinstance(r.get("path"),str) and Path(r["path"]).resolve()==project.resolve()]
    if len(found)!=1: raise ValueError("No unique known-live session at this exact project path.")
    return found[0]


def export(rev,session):
    # No externally supplied paths; never operate on other projects or the 555 exercise.
    name = "ForgeLab-"+rev
    project = EX / "native" / name / (name+".eprj3")
    if not re.fullmatch(r"[AB]",rev) or not project.is_file() or project.resolve()!=project:
        raise ValueError("Not the expected local sample")
    safe_local(project, REPO)
    idx = json.loads(project.read_text(encoding="utf-8-sig"))
    pages=[k for k,v in idx["profile"]["sheets"].items() if v.get("title")=="Bus"]
    if len(pages)!=1 or not re.fullmatch(r"[a-fA-F0-9]{16,32}",pages[0]):
        raise ValueError("No unique Bus page")
    page = pages[0]
    start, files=snapshot(project)
    mapping_file=safe_local(EX/"interface.json", REPO)
    mapping_bytes=mapping_file.read_bytes()
    evidence=safe_local(EX/"evidence", REPO, allow_missing=True)
    diag=call(["doctor"])["value"]
    if diag.get("connected") is not True or diag.get("versionMatch") is not True:
        raise ValueError("Existing matched bridge not connected")
    matched=select_session(call(["session","list"])["value"],project,session)
    js = """
const pg=await eda.dmt_SelectControl.getCurrentDocumentInfo();
if(!pg||pg.documentType!==1||pg.uuid!==PAGE) throw Error('WRONG_PAGE');
const sync=await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:60000});
if(!sync||sync.ok!==true) throw Error('SCHEMATIC_NOT_READY');
const file=await eda.sch_ManufactureData.getNetlistFile('ForgeLab','Protel2');
if(!file||!file.size||file.size>1048576) throw Error('EMPTY_NETLIST');
const bytes=new Uint8Array(await file.arrayBuffer());
const again=await eda.dmt_SelectControl.getCurrentDocumentInfo();
if(!again||again.uuid!==pg.uuid||again.tabId!==pg.tabId) throw Error('FOCUS_CHANGED');
let binary=''; for(let i=0;i<bytes.length;i+=4096) binary+=String.fromCharCode(...bytes.subarray(i,i+4096));
return {page:pg.uuid,tab:pg.tabId,documentType:pg.documentType,syncOk:sync.ok,bytes:bytes.length,b64:btoa(binary)};
""".replace("!==PAGE","!=="+json.dumps(page))
    receipt=call(["invoke","--session",session,"--timeout","90000","--code",js],100)
    val=receipt["value"]
    if val.get("syncOk") is not True or val.get("page")!=page or val.get("documentType")!=1:
        raise ValueError("Invalid inner export receipt")
    raw=base64.b64decode(val["b64"],validate=True)
    if not raw or len(raw)!=val["bytes"] or start!=snapshot(project)[0]:
        raise ValueError("Empty, truncated or changed input during export")
    if mapping_bytes!=safe_local(mapping_file,REPO).read_bytes():
        raise ValueError("Mapping changed during export")
    cap=dict(schema_version=1,evidence_kind="real",board_rev=rev,sheet_id=page,expected_sheet_id=page,
             project_relpath=project.relative_to(REPO).as_posix(),project_snapshot_ref=start,eda_version=diag["bridgeVersion"],
             format="Protel2",netlist_path="export.net",sync_ok=True)
    out=safe_local(evidence/(name+"-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")),
                   REPO, allow_missing=True)
    out.mkdir(exist_ok=False,parents=True)
    safe_local(out,REPO)
    with safe_local(out/"export.net", REPO, allow_missing=True).open("xb") as f:
        f.write(raw)
    def put(name, obj):
        with safe_local(out/name,REPO,allow_missing=True).open("x",encoding="utf-8") as f:
            json.dump(obj,f,indent=2,ensure_ascii=False)
    put("capture.json",cap)
    put("provenance.json",dict(export_page=page,tab=val.get("tab"),sync_ok=True,raw_sha256=digest(raw),
        raw_size=len(raw),snapshot_files=files,interface_sha256=digest(mapping_bytes),
        session=session,session_status=matched["status"],version=diag["bridgeVersion"]))
    put("diagram.json",_analyze(raw,cap,json.loads(mapping_bytes),verified_capture=True))
    return out


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision",choices=["A","B"])
    p.add_argument("session",help="An already-live session ID for this exact ForgeLab project")
    args=p.parse_args()
    print(export(args.revision,args.session))
