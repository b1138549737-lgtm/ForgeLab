"""Only source-bound IDs go to the model. It never chooses network destinations."""
import asyncio
import json
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit, unquote, urljoin
from .reader import cleaned
from .resources import GITHUB, EXT, MAX_BYTES, get, inspect, repository


_site_limited=False


class Research:
    def __init__(self,url,lib):
        self.url,self.lib=url,lib
        self.repos={}
        self.files={}
        self.provenance={}
        self.results={}
        self.log=[]
        if getattr(lib,'interactive',False):
            self.results['W1']='用户已确认原页，详见 P 段。'
            self.log.append(['W1','read',sum(map(len,lib.blocks.values()))])
        self.notify=lambda _:None
        self.lock=asyncio.Lock()
        self.discover(lib.links)

    def discover(self,links):
        for link in links:
            url=urljoin(self.url,link)
            match=GITHUB.match(url)
            if match:
                name="/".join(match.groups()).removesuffix(".git")
                if name not in self.repos.values() and len(self.repos)<4:
                    self.repos["G"+str(len(self.repos)+1)]=name
            u=urlsplit(url)
            if (u.netloc in {"oshwhub.com","static.oshwhub.com","raw.githubusercontent.com"} and
                    not u.query and not u.fragment and u.scheme=="https"):
                self.register(unquote(u.path.split("/")[-1]),url,0)

    def register(self,name,url,size):
        if (PurePosixPath(name).suffix.lower() not in EXT or size>MAX_BYTES or
                re.search("secret|password|credential|token|private|wifi",name,re.I)):
            return ""
        for k,v in self.files.items():
            if v[1]==url:
                return k
        k="F"+str(len(self.files)+1)
        self.files[k]=(name,url)
        return k

    def catalog(self):
        return {"仓库":self.repos,"可读文件":{i:cleaned(v[0]) for i,v in list(self.files.items())[:32]}}

    async def capture(self,ident,fn):
        async with self.lock:
            if ident not in self.results:
                if len(self.results)>=9:
                    return {"error":"本项目调查预算已用完"}
                try:
                    self.notify({'W':'浏览网页','G':'读取仓库目录','F':'核对文件'}[ident[0]]+'  ·  '+ident)
                    text=await fn()
                    if not text.strip():
                        raise ValueError("empty")
                    self.lib.partial |= len(text)>5600
                    self.results[ident]=text[:5600]
                    self.log.append([ident,"read",len(text)])
                except Exception as e:
                    reason=str(e) if re.fullmatch("HTTP [0-9]{3}|cooldown|empty|size|access|not_file|TimeoutError|ModuleNotFoundError",str(e)) else type(e).__name__
                    self.results[ident]=None
                    self.log.append([ident,"unavailable",reason])
            value=self.results[ident]
            if not value:
                return {"error":"本次未读到内容，需人工确认，不能推断资源不存在"}
            self.lib.blocks[ident]=value
            self.lib.read.add(ident)
            return {ident:value}

    async def browse_page(self,repo_id:str='') -> dict:
        """不填参数时渲染当前立创项目。填已有G编号可浏览该仓库公开说明。只读，不可登录。"""
        if repo_id and repo_id not in self.repos:
            return {"error":"未知仓库"}
        source="https://github.com/"+self.repos[repo_id] if repo_id else self.url
        async def fetch():
            global _site_limited
            if _site_limited and not repo_id:
                raise ValueError("cooldown")
            if getattr(sys,'frozen',False):
                from .browser import render
                data=await asyncio.wait_for(asyncio.to_thread(render,source),40)
            else:
                data=await self.source_browser(source)
            if data is None:
                raise ValueError('empty')
            if "error" in data:
                if not repo_id and data["error"] in {"HTTP 401","HTTP 403","HTTP 418","HTTP 429"}:
                    _site_limited=True
                raise ValueError(data["error"])
            if not data["lines"]:
                raise ValueError("empty")
            if not repo_id:
                self.discover(data["links"])
            original="\n".join(self.lib.blocks.values())
            more=[cleaned(t) for t in data["lines"] if t not in original]
            return "渲染后可见 "+str(len(data["lines"]))+" 行。入口（含静态） "+json.dumps(self.catalog(),ensure_ascii=False)+"\n"+"\n".join(s for s in more if s)[:2500]
        return await self.capture("W"+repo_id if repo_id else "W1",fetch)

    async def github_tree(self,repo_id:str) -> dict:
        """按 G 编号获取作者链接的 GitHub 公共默认分支文件树。F 编号可进一步查看正文。"""
        if repo_id not in self.repos:
            return {"error":"请选择目录中的G编号"}
        async def fetch():
            name=self.repos[repo_id]
            sha,files,partial=await asyncio.to_thread(repository,name)
            self.provenance[repo_id]={"repo":name,"tree":sha,"partial":partial}
            lines=[name+" tree "+sha+(" 部分目录" if partial else " 相关文件") +"，仅路径，不代表读过文件。"]
            for _,_,path,url,size in files:
                tag=self.register(path,url,size)
                if tag:
                    self.provenance[tag]={"repo":name,"path":cleaned(path),"blob":url.split("/")[-1]}
                lines.append((tag or "仅目录")+" "+cleaned(path)[:120])
            return "\n".join(lines)
        return await self.capture(repo_id,fetch)

    async def inspect_attachment(self,file_id:str) -> dict:
        """读取已发现的 F 编号表格、ZIP目录与包内BOM、README、文本或草图节选。绝不运行文件。"""
        if file_id not in self.files:
            return {"error":"请选择已有文件编号"}
        async def fetch():
            name,url=self.files[file_id]
            blob=await asyncio.to_thread(get,url,MAX_BYTES,urlsplit(url).hostname=="api.github.com")
            content=await asyncio.to_thread(inspect,name,blob)
            if name.lower().endswith(('.ino','.cpp','.c','.h')):
                local={PurePosixPath(v[0]).name for k,v in self.files.items()
                       if self.provenance.get(k,{}).get('repo') and
                       self.provenance[k]['repo']==self.provenance.get(file_id,{}).get('repo')}
                content='\n'.join(s+' （仓库内有同名文件，先核对相对路径，不作外部安装依据）'
                                  if ' 依赖 ' in s and PurePosixPath(s.split(' 依赖 ')[1]).name in local
                                  else s for s in content.splitlines())
            if not content.strip():
                raise ValueError("empty")
            self.provenance.setdefault(file_id,{"path":cleaned(name)})["bytes"]=len(blob)
            return cleaned(name)+"（节选）\n"+content
        return await self.capture(file_id,fetch)

    async def source_browser(self,source):
            import importlib.util
            exe=sys.executable if importlib.util.find_spec("playwright") else sys._base_executable
            proc=await asyncio.create_subprocess_exec(exe,"-B","-X","utf8",str(Path(__file__).with_name("browser.py")),
                    source,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL)
            try:
                data=json.loads((await asyncio.wait_for(proc.communicate(),38))[0])
            finally:
                if proc.returncode is None:
                    proc.kill()
                    await proc.wait()
            return data
