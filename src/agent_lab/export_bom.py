"""Export full CSV tables from GitHub blobs already inspected by the trial."""
import argparse
import json
import re
from pathlib import Path, PurePosixPath

from src.intake.bom_file import decode_file
from src.web_intake.bom import export_csv, paired
from .resources import GITHUB, get


def export(record, out):
    sources=record.get("provenance",{})
    for tag,ref in sources.items():
        name=ref.get("path","")
        if not re.fullmatch("F[0-9]+",tag) or not ref.get("bytes") or PurePosixPath(name).suffix.lower() not in (".xlsx",".csv",".tsv"):
            continue
        repo,blob=ref.get("repo",""),ref.get("blob","")
        if not GITHUB.fullmatch("https://github.com/"+repo) or not re.fullmatch("[a-f0-9]{40}",blob):
            continue
        url=f"https://api.github.com/repos/{repo}/git/blobs/{blob}"
        data=get(url,raw=True)
        if len(data)!=ref["bytes"]:
            raise ValueError("文件长度变化")
        for i, sheet in enumerate(decode_file(name,data),1):
            for row in sheet["rows"]:
                row["source"]+=f" · {repo} @ {blob}"
            dest=out/f"{tag}-{i}.csv"
            with dest.open("x",encoding="utf-8-sig",newline="") as f:
                f.write(export_csv(sheet["rows"]))
            print(dest,sheet["title"],len(sheet["rows"]),len(paired(sheet["rows"])))


if __name__=="__main__":
    args=argparse.ArgumentParser()
    args.add_argument("trial",type=Path)
    args.add_argument("index",type=int)
    args.add_argument("folder",type=Path)
    args.add_argument("--confirm-github",required=True,action="store_true")
    p=args.parse_args()
    row=p.trial.read_text(encoding="utf-8-sig").splitlines()[p.index-1]
    p.folder.mkdir(exist_ok=False)
    export(json.loads(row),p.folder)
