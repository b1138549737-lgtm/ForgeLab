"""Local subprocess only. Requires the user's existing Whisper and imageio-ffmpeg."""
import json,re,sys,subprocess
from pathlib import Path
from imageio_ffmpeg import get_ffmpeg_exe

video=Path(sys.argv[2])
if sys.argv[1]=='download':
    root=Path(__file__).resolve().parents[2]
    sys.path.insert(0,str(root/'.forgelab-build/video48'))
    from yt_dlp import YoutubeDL
    import shutil
    class Quiet:
        def debug(self,*a):pass
        info=warning=error=debug
    ff=video/'ffmpeg.exe'
    shutil.copyfile(get_ffmpeg_exe(),ff)
    try:
        opts=dict(quiet=True,logger=Quiet(),noplaylist=True,playlist_items='1',cachedir=False,
                  socket_timeout=15,retries=1,fragment_retries=1,concurrent_fragment_downloads=1,
                  outtmpl=str(video/'lesson.%(ext)s'),ffmpeg_location=str(ff),merge_output_format='mp4',
                  max_filesize=800*1024**2,format='bv[ext=mp4][height<=720]+ba[ext=m4a]/b[ext=mp4][height<=720]',
                  writesubtitles=True,subtitleslangs=['zh.*','ai-zh.*'],subtitlesformat='srt',
                  match_filter=lambda info,**kw:'超过 60 分钟' if (info.get('duration') or 0)>3600 else None)
        with YoutubeDL(opts) as dl:
            info=dl.extract_info(sys.argv[3],download=True)
            result=dict(title=str(info.get('title',''))[:90],duration=info.get('duration'))
    finally:
        ff.unlink(missing_ok=True)
    print(json.dumps(result,ensure_ascii=True))
    sys.exit(0)
cmd=[get_ffmpeg_exe(),'-nostdin','-hide_banner','-protocol_whitelist','file','-f',('matroska' if video.suffix.lower() in ('.mkv','.webm') else 'mov'),'-i',str(video)]
def call(extra):
    return subprocess.run(cmd+extra,capture_output=True,timeout=100,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
if sys.argv[1]=='info':
    text=call([]).stderr.decode('utf8','replace')
    h,m,s=re.search(r'Duration:\s*(\d+):(\d+):([\d.]+)',text).groups()
    length=3600*int(h)+60*int(m)+float(s)
    if not 0<length<=3600 or 'Video:' not in text:raise ValueError()
    result=dict(length=length,audio='Audio:' in text)
    if 'Subtitle:' in text:
        result['subtitle']=call(['-map','0:s:0','-f','srt','-']).stdout[:512000].decode('utf8','replace')
elif sys.argv[1]=='speech':
    import numpy as np
    import whisper
    model=Path.home()/'.cache/whisper/base.pt'
    if not model.is_file():raise ValueError()
    pcm=call(['-map','0:a:0','-t','3600','-af','aresample=async=1:first_pts=0','-ar','16000','-ac','1','-f','s16le','-'])
    pcm.check_returncode()
    data=np.frombuffer(pcm.stdout,np.int16).astype(np.float32)/32768
    import torch
    gpu=torch.cuda.is_available()
    model=whisper.load_model(str(model),device='cuda' if gpu else 'cpu')
    result=[]
    for offset in range(0,len(data),16000*120):
        decoded=model.transcribe(data[offset:offset+16000*120],language='zh',fp16=gpu,temperature=0,condition_on_previous_text=False,verbose=None)
        result.extend([[offset/16000+r['start'],offset/16000+r['end'],r['text'].strip(),round(r['no_speech_prob'],3),round(r['avg_logprob'],3)] for r in decoded['segments']])
elif sys.argv[1]=='play49':
    import base64
    when=float(sys.argv[3])
    if not 0<=when<3600:raise ValueError()
    cmd[-2:-2]=['-ss',str(when)]
    p=call(['-t','18','-vf','scale=800:-2,fps=20','-pix_fmt','yuv420p','-c:v','libx264','-threads','3','-preset','veryfast','-crf','24','-maxrate','1100k','-bufsize','1500k','-c:a','aac','-b:a','96k','-movflags','frag_keyframe+empty_moov','-f','mp4','-'])
    if not 10<len(p.stdout)<5000000 or p.stdout[4:8]!=b'ftyp':raise ValueError()
    result='data:video/mp4;base64,'+base64.b64encode(p.stdout).decode()
elif sys.argv[1]=='frame':
    import base64
    when=float(sys.argv[3])
    if not 0<=when<3600:raise ValueError()
    cmd[-2:-2]=['-ss',str(when)]
    p=call(['-frames:v','1','-vf',r'scale=min(960\,iw):-2','-an','-c:v','mjpeg','-q:v','3','-f','image2pipe','-'])
    if not p.stdout.startswith(b'\xff\xd8') or len(p.stdout)>1500000:raise ValueError()
    result='data:image/jpeg;base64,'+base64.b64encode(p.stdout).decode()
else:raise ValueError()
print(json.dumps(result,ensure_ascii=True))
