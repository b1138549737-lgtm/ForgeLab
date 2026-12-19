"""Write new standalone ForgeLab folder-format schematics. No EDA invocation.
Original reduced symbols: a display connector and the relevant WROOM-1 pins.
This is a signal-path drawing, not a fabrication-ready hardware design.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import uuid


def uid(label):
    return uuid.uuid5(uuid.NAMESPACE_URL, "urn:forgelab:eda:v1:" + label).hex


def emit(rev, root):
    title = "ForgeLab-" + rev
    folder = root / title
    folder.mkdir(parents=True, exist_ok=False)
    sch = folder / "sch" / "Display"
    sch.mkdir(parents=True)
    board, schematic, page = [uid(rev + k)[:16] for k in ("board", "sch", "page")]
    owner = uid("owner")
    client = hashlib.md5(owner.encode(), usedforsecurity=False).hexdigest()[:16]
    ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    date = datetime.fromtimestamp(ms/1000, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    profile = dict(boards={board:dict(uuid=board,title="Board1",zIndex=1)},
                   schematics={schematic:dict(uuid=schematic,name="Display",board=board,source="",version=str(ms),updateTime=ms)},
                   sheets={page:dict(uuid=page,title="Bus",schematic_uuid=schematic,zIndex=1,source="",version=str(ms),updateTime=ms)},
                   owner=dict(uuid=owner),pcbs={},panels={},blockSymbols={},simSchematics={},simulations={})
    idx = dict(name=title,owner_uuid=owner,creator_uuid=owner,modifier_uuid=owner,created_at=date,updated_at=date,
               format="folder",profile=profile,config=dict(defaultSheet=page,settings={}),default_sheet=page,
               boards=[],branch_uuid="",ticket=1,g_ticket=1,content="",archive=False,cbb_project=0,thumb="",
               pcb_count=0,block_symbol_attrs_groups={})
    (folder / (title + ".eprj3")).write_text(json.dumps(idx,indent=2),encoding="utf-8")
    rows = []
    def rec(tag, body, rid=None):
        hdr = dict(type=tag,ticket=len(rows)+1)
        if tag!="DOCHEAD":
            hdr["id"]=rid or uid(tag+str(len(rows)))[:16]
        rows.append(json.dumps(hdr,separators=(",",":"))+"||"+json.dumps(body,separators=(",",":"))+"|")
        return hdr.get("id")
    def head(tag, ident):
        rec("DOCHEAD",dict(docType=tag,client=client,uuid=ident,updateTime=ms,version=str(ms),editVersion="2.3.0",user={}))
    def save(p):
        p.write_text("\n".join(rows)+"\n",encoding="utf-8")
        rows.clear()
    head("SCH",schematic)
    rec("META",dict(title="Display",source="",board=board,zIndex=1),"META")
    save(sch/"Display.ecfg")
    (sch/"Display.evar").write_bytes(b"")
    def attr(parent,key,val,part=None,x=None,y=None,show=False):
        b=dict(parentId=parent,key=key,value=val,x=x,y=y,keyVisible=False,valueVisible=show,rotation=0,
               align="LEFT_BOTTOM",fontSize=7,zIndex=len(rows)+1,yAxisDirection="up",locked=False,
               color=None,fillColor=None,fontFamily=None,strikeout=False,underline=False,italic=False,fontWeight=False)
        if part: b.update(partId=part,groupId="",version="2.0")
        return rec("ATTR",b)
    # Only the bus endpoints are populated on U1; it is not a full WROOM CAD library part.
    parts=[("J1","ForgeLab OLED interface",[(1,"GND",60),(2,"3V3",40),(3,"SDA",20),(4,"SCL",-20)],200),
           ("U1","ESP32-S3-WROOM-1",[(18,"IO10",60),(12,"IO8",20),(17,"IO9",-20)],500)]
    for ref,name,pins,pos in parts:
        part=uid(ref+"part")[:16]; sym=uid(ref+"symbol")[:16]; dev=uid(ref+"device")[:16]
        head("SYMBOL",sym);rec("META",dict(title=name,description="Signal path only",docType=2,source="",tags=[]),"META")
        rec("CANVAS",dict(originX=0,originY=0,yAxisDirection="up"),"CANVAS")
        side=-1 if ref=="J1" else 1
        rec("PART",dict(BBOX=[min(0,side*95),75,max(0,side*95),-35],title=""),part)
        common=dict(partId=part,groupId="",locked=False,yAxisDirection="up")
        rec("RECT",dict(**common,zIndex=1,dotX1=min(10*side,95*side),dotY1=75,
                        dotX2=max(10*side,95*side),dotY2=-35,strokeColor=None,strokeStyle=None,
                        strokeWidth=None,fillColor=None,fillStyle=None,cornerRadius=0,rotation=0))
        for n,label,y in pins:
            pin=rec("PIN",dict(**common,zIndex=len(rows)+1,x=0,y=y,length=10,rotation=180 if side<0 else 0,
                                display=True,color=None,pinShape="NONE"))
            attr(pin,"Pin Number",str(n),part,-6 if side>0 else 2,y+2,True)
            attr(pin,"Pin Name",label,part,15 if side>0 else -60,y,True)
            attr(pin,"Pin Type","Undefined",part)
        attr("","Name",name,part);attr("","Designator",ref[0]+"?",part)
        head("DEVICE",dev);rec("META",dict(title=name,source="",tags=[],images=[],
             attributes=dict(Symbol=sym,Name=name,Designator=ref[0]+"?",Description="Signal excerpt")),"META")
    head("SCH_PAGE",page)
    rec("META",dict(title="Bus",schematic=schematic,source="",zIndex=1),"META")
    rec("CANVAS",dict(originX=0,originY=0,yAxisDirection="up"),"CANVAS")
    for ref,name,pins,x in parts:
        sym=uid(ref+"symbol")[:16];dev=uid(ref+"device")[:16]
        inst=rec("COMPONENT",dict(partId=uid(ref+"part")[:16],x=x,y=300,rotation=0,isMirror=False,
            attrs=dict(Footprints="[]",Devices="[]",DeviceName=json.dumps(dict(name=name,uuid=dev,source="")),
                       FootprintName=None,Symbols="[]",pinClass={},differentialPairClass={}),
            zIndex=len(rows)+1,yAxisDirection="up"))
        attr(inst,"Symbol",sym);attr(inst,"Device",dev);attr(inst,"Unique ID",uid(ref)[:12])
        attr(inst,"Name",name,x=x-40,y=249,show=True);attr(inst,"Designator",ref,x=x-10,y=385,show=True)
    for net,points in [("N_DATA",[(200,320),(500,320)] if rev=="A" else [(200,320),(360,320),(360,360),(500,360)]),
                       ("N_CLK",[(200,280),(500,280)])]:
        wire=rec("WIRE",dict(zIndex=len(rows)+1,yAxisDirection="up"))
        for (x,y),(u,v) in zip(points,points[1:]):
            rec("LINE",dict(startX=x,startY=y,endX=u,endY=v,lineGroup=wire,yAxisDirection="up",
                            strokeColor=None,strokeWidth=None,strokeStyle=None,fillColor=None,fillStyle=None))
        attr(wire,"NET",net,x=265,y=points[0][1],show=True)
    save(sch/"Bus.esch2")


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination",type=Path,help="New A/B folders will be created here; no overwrite.")
    root=p.parse_args().destination
    for rev in ("A","B"):
        emit(rev, root)
