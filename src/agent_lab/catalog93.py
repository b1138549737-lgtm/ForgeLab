"""LCSC public catalog thumbnails. Only a validated catalog code leaves the PC."""
import base64
import io
import json
import os
from pathlib import Path
import re
import tempfile
import threading
import time
from html.parser import HTMLParser

from PIL import Image, ImageOps
from src.agent_lab.products import fetch, url

_SLOTS = threading.BoundedSemaphore(3)
_LOCK = threading.Lock()
_LIMIT = 160
_TTL = 14 * 86400


class Metadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ''
        self.inside = False
        self.images = set()

    def handle_starttag(self, tag, attrs):
        if tag == 'title':
            self.inside = True
        if tag == 'meta':
            fields = dict(attrs)
            if fields.get('property') == 'og:image':
                self.images.add(fields.get('content') or '')

    def handle_endtag(self, tag):
        if tag == 'title':
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.title += data


def identify(code, source):
    url(code)
    meta = Metadata()
    meta.feed(source)
    fields = meta.title.strip().split('|')
    if len(fields) < 3 or fields[-1].strip().upper() != 'LCSC' or not meta.images:
        raise ValueError('product')
    pattern = (r'https://assets\.lcsc\.com/images/lcsc/[0-9]+x[0-9]+/'
               r'[^/?#\\\s]+_' + code + r'(?:_[a-zA-Z0-9_-]+)?\.(?:png|jpe?g)')
    options = [s for s in meta.images if re.fullmatch(pattern, s)]
    if not options:
        raise ValueError('image')
    return fields[0].strip(), min(options,key=lambda x:('_front' not in x,x))


def miniature(blob):
    with Image.open(io.BytesIO(blob)) as image:
        if image.format not in ('PNG','JPEG') or image.width * image.height > 5000000:
            raise ValueError('dimensions')
        image.thumbnail((360,360))
        pic = ImageOps.exif_transpose(image).convert('RGBA')
        surface = Image.new('RGB', pic.size, 'white')
        surface.paste(pic, mask=pic.getchannel('A'))
        out = io.BytesIO()
        surface.save(out, 'JPEG', quality=86)
        return base64.b64encode(out.getvalue()).decode('ascii')


def load(code, directory):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (code + '.json')
    try:
        if time.time()-path.stat().st_mtime < _TTL and path.stat().st_size < 500000:
            item = json.loads(path.read_text('utf8'))
            if item['code'] == code and item['model'] and isinstance(item['photo'],str):
                return item
    except (ValueError, TypeError, KeyError, OSError):
        pass
    model, link = identify(code, fetch(url(code)).decode('utf8','replace'))
    item = dict(code=code,model=model,photo=miniature(fetch(link)))
    with _LOCK:
        try:
            with tempfile.NamedTemporaryFile('w',dir=directory,delete=False,encoding='utf8') as tmp:
                json.dump(item,tmp)
            Path(tmp.name).replace(path)
            files = sorted((f for f in directory.glob('C*.json') if re.fullmatch(r'C[1-9][0-9]{0,9}\.json',f.name)),key=lambda f:f.stat().st_mtime)
            for f in files[:-_LIMIT]:
                f.unlink(missing_ok=True)
        except OSError:
            pass
    return item


def photo(code, label, directory=None):
    if not isinstance(code,str) or not re.fullmatch(r'C[1-9][0-9]{0,9}',code):
        return {'status':'invalid'}
    if not isinstance(label,str) or len(label)>600 or not label.endswith(' '+code):
        return {'status':'invalid'}
    try:
        with _SLOTS:
            item = load(code,directory or Path(os.environ.get('LOCALAPPDATA',Path.home()))/'ForgeLab'/'catalog93')
        model = item['model']
        if not model or not (label.upper().startswith(model.upper()+' ')):
            return {'status':'different'}
        return dict(status='ok',code=code,model=model,photo='data:image/jpeg;base64,'+item['photo'])
    except Exception:
        return {'status':'unavailable'}
