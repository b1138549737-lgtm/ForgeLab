"""Read selected public ZIP members without unpacking or executing a project."""
import io
import re
import time
import zipfile
from urllib.parse import urlsplit
from src.providers.compatible import _DirectTLS


class RemoteZip(io.RawIOBase):
    def __init__(self,url):
        if not re.fullmatch(r'https://image\.lceda\.cn/(?:attachments|oshwhub/project)/[\w/-]+\.zip',url,re.I):
            raise ValueError('not public zip')
        self.path=urlsplit(url).path
        self.pos=self.total=self.requests=self.size=0
        self.deadline=time.monotonic()+75
        self.cache={}
        self.conn=None
        self.etag=None

    def close(self):
        if getattr(self,'conn',None):self.conn.close()
        super().close()

    def seekable(self):return True
    def tell(self):return self.pos

    def seek(self,offset,whence=0):
        if not self.size:self.fetch(0,15)
        pos=(0,self.pos,self.size)[whence]+offset
        if not 0<=pos<=self.size:raise OSError('outside')
        self.pos=pos
        return pos

    def fetch(self,start,end):
        if self.requests>=32 or self.total+end-start+1>7000000 or time.monotonic()>self.deadline:
            raise ValueError('range budget')
        if not self.conn:self.conn=_DirectTLS('image.lceda.cn',443,timeout=12)
        self.requests+=1
        self.conn.request('GET',self.path,headers={'Range':f'bytes={start}-{end}','Accept-Encoding':'identity'})
        res=self.conn.getresponse()
        span=re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)',res.getheader('Content-Range',''))
        if res.status!=206 or not span or list(map(int,span.groups()[:2]))!=[start,end]:raise ValueError('range')
        size=int(span[3])
        if self.size and (self.size!=size or self.etag!=res.getheader('ETag')):raise ValueError('changed')
        self.etag=res.getheader('ETag')
        self.size=size
        raw=res.read(end-start+2)
        if len(raw)!=end-start+1:raise ValueError('short read')
        self.cache[start]=raw
        self.total+=len(raw)

    def read(self,n=-1):
        if not self.size:self.fetch(0,15)
        a=self.pos
        b=self.size if n<0 else min(self.size,a+n)
        if a==b:return b''
        if b-a>6800000:raise ValueError('directory too big')
        start=next((i for i,data in self.cache.items() if i<=a and i+len(data)>=b),None)
        if start is None:
            start=max(0,self.size-131072) if a>self.size-131072 else a
            self.fetch(start,min(self.size,max(b,start+98304))-1)
        self.pos=b
        return self.cache[start][a-start:b-start]


def hints(z):
    files=[]
    for f in z.infolist():
        name=f.filename.replace('\\','/')
        if re.search(r'(?i)(?:^|/)(?:\.|lib/|libraries/|build/|vendor/|examples/|drivers/|third_party/)|secret|passwd|credential|password|token|private|wifi|auth|cert',name):continue
        if not re.search(r'(?i)\.(?:ino|cpp|c|h|hpp)$|(?:^|/)platformio\.ini$',name):continue
        if f.flag_bits&1 or f.file_size>260000 or f.file_size>max(1,f.compress_size)*80:continue
        files.append(f)
    def rank(f):
        path=f.filename.lower()
        return (not path.endswith(('main.cpp','main.c','.ino','platformio.ini')),not re.search('sensor|display|pin|config|i2c|oled|bsp|dht',path),len(path))
    out=[]
    for f in sorted(files,key=rank)[:16]:
        try:
            raw=z.read(f)
        except (OSError,ValueError,RuntimeError,zipfile.BadZipFile):continue
        text=raw.decode('utf8','replace')
        text=re.sub(r'(?s)/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"',lambda m:'\n'*m[0].count('\n')+' ',text)
        pattern=r'(?im)^\s*(?:board|framework)\s*=\s*[\w.-]{1,42}\s*$|^\s*#define[ \t]+\w*(?:SDA|SCL|LED|DHT|MOSI|SCK|MISO|TFT|BUZZER|BUTTON)\w*[ \t]+\d{1,3}\b|\b(?:Wire\d*|SPI|[a-z0-9_]*(?:bmp|aht|dht|oled|tft|lcd|sht|display|sensor|bh1750)[a-z0-9_]*)\.(?:begin|init|readTemperature|readHumidity|readPressure|readLightLevel|readRawTemperature)\s*\([a-z0-9_, .]{0,42}\)'
        for m in re.finditer(pattern,text):
            clue=m[0].strip()
            if not clue.isascii() or len(clue)>82 or re.search('(?i)secret|password|token|oc_sk_|key|ssid',clue):continue
            leaf=f.filename.replace('\\','/').split('/')[-1]
            if not re.fullmatch(r'[a-zA-Z0-9_.-]{1,60}',leaf):leaf='source'
            pair=[leaf+' L'+str(text.count('\n',0,m.start()+len(m[0])-len(clue))+1),clue]
            if pair not in out:out.append(pair)
        if len(out)>=32:break
    return out[:32]


def inspect(url):
    with RemoteZip(url) as f:
        with zipfile.ZipFile(f,metadata_encoding='gbk') as z:
            result=hints(z)
            if not result:
                nested=[i for i in z.infolist() if re.search(r'(?i)\.zip$',i.filename) and not re.search(r'(?i)gerber|pcb|3d|stl|hardware',i.filename) and i.compress_size<=6500000 and i.file_size<=7500000 and i.compress_size*30>=i.file_size and not i.flag_bits&1]
                if len(nested)==1:
                    with zipfile.ZipFile(io.BytesIO(z.read(nested[0])),metadata_encoding='gbk') as child:
                        result=hints(child)
        return result,f.total
