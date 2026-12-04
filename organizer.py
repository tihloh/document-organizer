import json, argparse, datetime as dt, logging, os, re, time, uuid, hashlib
from pathlib import Path
import fitz, cv2, numpy as np, pytesseract

NAME = re.compile(r'(\d{4}-\d{2}-\d{2})_(PR|OBR|OTHER)_(\d+)\.pdf', re.I)
CONFIG = json.loads(Path(__file__).with_name('config.example.json').read_text(encoding='utf-8'))
QR = re.compile(CONFIG['recognition']['qr_pattern'], re.I)

def load_config(path):
    def merge(base, custom):
        for key, value in custom.items():
            if key not in base: raise ValueError(f'Unknown config key: {key}')
            if isinstance(base[key], dict):
                if not isinstance(value, dict): raise ValueError(f'Expected object: {key}')
                merge(base[key], value)
            else: base[key] = value
    if path.exists():
        with path.open(encoding='utf-8-sig') as f: merge(CONFIG, json.load(f))
    for key in ('poll_seconds','stability_seconds'):
        if CONFIG['processing'][key] <= 0: raise ValueError(f'{key} must be positive')
    if not 72 <= CONFIG['ocr']['dpi'] <= 600: raise ValueError('OCR dpi must be 72-600')
    for key in ('small_width_points','small_height_points'):
        a,b=CONFIG['recognition'][key]
        if not 0<a<b: raise ValueError(f'Invalid {key}')
    global QR
    QR=re.compile(CONFIG['recognition']['qr_pattern'],re.I)

class Storage:
    def __init__(self, root):
        self.root=Path(root).resolve()
    def __truediv__(self, key):
        first, *rest = key.split('/')
        p=Path(CONFIG['paths'][first])
        return (self.root / p).joinpath(*rest)


def valid_name(name):
    m = NAME.fullmatch(name)
    if not m: return None
    try: return dt.date.fromisoformat(m[1]), m[2].upper(), m[3]
    except ValueError: return None

def image(page):
    pix = page.get_pixmap(matrix=fitz.Matrix(CONFIG['ocr']['dpi']/72,CONFIG['ocr']['dpi']/72), colorspace=fitz.csGRAY, alpha=False)
    return np.frombuffer(pix.samples, np.uint8).reshape(pix.height,pix.width)

def small(page):
    w,h=sorted([page.rect.width,page.rect.height])
    a,b=CONFIG['recognition']['small_width_points']; c,d=CONFIG['recognition']['small_height_points']
    return a <= w <= b and c <= h <= d

def recognize(page):
    im=image(page); detector=cv2.QRCodeDetector(); qr=''
    # Try native and enhanced crops; the QR is normally on the left half.
    for a in (im, im[int(im.shape[0]*.30):int(im.shape[0]*.75), :int(im.shape[1]*.5)]):
        for b in (a,cv2.threshold(a,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)[1]):
            try: s,_,_=detector.detectAndDecode(b)
            except cv2.error: continue
            if QR.fullmatch(s): qr=s; break
        if qr: break
    header=im[:int(im.shape[0]*.33)]
    texts=[]
    for a in (header,cv2.threshold(header,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)[1]):
        texts.append(pytesseract.image_to_string(a,lang=CONFIG['ocr']['language'],config='--psm 6').upper())
    types=set(); dates=set(); controls=set(); slip=False
    for t in texts:
        m=re.search(r'\b(OBR|PR)\s+ROUTING\s+SLIP\b',t)
        if m: types.add(m[1]); slip=True
        m=re.search(r'CONTROL\s*[#:]?\s*(\d{3,10})\b',t)
        if m: controls.add(m[1])
        m=re.search(r'DATE\s*[:]?\s*(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})',t)
        if m:
            try: dates.add(dt.date(int(m[3]),int(m[1]),int(m[2])))
            except ValueError: pass
    if qr: types.add(qr.rsplit('_',1)[1].upper()); slip=True
    name=None
    if slip and len(types)==len(dates)==len(controls)==1:
        name=f'{next(iter(dates))}_{next(iter(types))}_{next(iter(controls))}.pdf'
    return slip,name,qr

def inspect(path):
    with fitz.open(path) as doc:
        if not len(doc) or len(doc)%2: return [], 'Expected duplex pairs; odd page count'
        starts=[]
        for i in range(0,len(doc),2):
            if not small(doc[i]): continue
            slip,name,qr=recognize(doc[i])
            logging.info('Candidate page %d: slip=%s name=%s QR=%s',i+1,slip,name,qr)
            if not slip: return [],f'Uncertain small-sheet boundary at page {i+1}'
            starts.append((i,name))
        if not starts or starts[0][0]!=0: return [],'No confirmed first routing slip'
        return [(a,starts[j+1][0] if j+1<len(starts) else len(doc),n) for j,(a,n) in enumerate(starts)],None

def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def unique(folder,name):
    p=folder/name
    return p if not p.exists() else folder/f'{p.stem}_{uuid.uuid4().hex[:10]}{p.suffix}'

def move(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    os.link(src,dst); src.unlink()

def organize(src,name,root):
    date,kind,no=valid_name(name)
    dst=root/'repository'/str(date.year)/kind.lower()/f'{date.month:02}'/f'{date}_{kind}_{no}.pdf'
    if dst.exists():
        folder=root/'duplicates' if sha(src)==sha(dst) else root/'review'/'conflicts'
        dst=unique(folder,name)
    move(src,dst); logging.info('Moved %s -> %s',src.name,dst)

def process(src,root):
    spans,error=inspect(src)
    if error:
        move(src,unique(root/'review'/'batches',src.name)); logging.warning('%s: %s',src.name,error); return
    job=root/'processing'/uuid.uuid4().hex; job.mkdir()
    staged=job/'original.pdf'; move(src,staged)
    with fitz.open(staged) as doc:
        for j,(a,b,name) in enumerate(spans):
            out=job/f'part_{j+1}.pdf'
            with fitz.open() as part:
                part.insert_pdf(doc,from_page=a,to_page=b-1); part.save(out)
            with fitz.open(out) as check:
                if len(check)!=b-a: raise RuntimeError('Page count mismatch')
            if name: organize(out,name,root)
            else: move(out,unique(root/'review',f'SCAN_{job.name[:10]}_{j+1}.pdf'))
    move(staged,unique(root/'originals',src.name)); job.rmdir()

def main():
    p=argparse.ArgumentParser(); p.add_argument('--config',type=Path,default=Path(__file__).with_name('config.json')); p.add_argument('--root'); p.add_argument('--setup-check',action='store_true'); p.add_argument('--inspect'); p.add_argument('--tesseract'); args=p.parse_args()
    load_config(args.config)
    if args.tesseract or CONFIG['ocr']['executable']: pytesseract.pytesseract.tesseract_cmd=args.tesseract or CONFIG['ocr']['executable']
    elif os.name=='nt' and Path(r'C:\Program Files\Tesseract-OCR\tesseract.exe').exists(): pytesseract.pytesseract.tesseract_cmd=r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    pytesseract.get_tesseract_version()
    if any(lang not in pytesseract.get_languages(config='') for lang in CONFIG['ocr']['language'].split('+')): raise ValueError('Configured OCR language data is missing')
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
    if args.inspect:
        print(inspect(Path(args.inspect))); return
    root=Storage(args.root or CONFIG['paths']['root'])
    locations=[(root/d).resolve() for d in ('incoming','processing','repository','review','duplicates','logs','originals')]
    if any(a==b or a in b.parents or b in a.parents for i,a in enumerate(locations) for b in locations[i+1:]): raise ValueError('Storage directories must not overlap')
    for p in locations: p.mkdir(parents=True,exist_ok=True)
    if len({p.stat().st_dev for p in locations}) != 1: raise ValueError('All storage directories must be on one filesystem')
    for d in ('review/batches','review/conflicts'): (root/d).mkdir(parents=True,exist_ok=True)
    if args.setup_check:
        # Verify directory write permissions and the hard-link operation used by archive moves.
        for p in locations + [root/'review/batches',root/'review/conflicts']:
            probe=p/('.setup-'+uuid.uuid4().hex)
            link=probe.with_suffix('.link')
            try:
                with probe.open('xb') as f: f.write(b'setup check')
                os.link(probe,link)
            finally:
                link.unlink(missing_ok=True)
                probe.unlink(missing_ok=True)
        print('Setup checks passed. Storage is ready:',root.root)
        return
    logging.getLogger().addHandler(logging.FileHandler(root/'logs'/'organizer.log',encoding='utf-8'))
    if any((root/'processing').iterdir()): logging.warning('Unfinished processing jobs exist; inspect manually before recovery.')
    seen={}
    while True:
        current=set()
        for folder in ('incoming','review'):
            for src in (root/folder).glob('*.pdf'):
                current.add(src)
                try:
                    st=src.stat(); sig=(st.st_size,st.st_mtime_ns); prev=seen.get(src)
                    if not prev or prev[0]!=sig: seen[src]=(sig,time.monotonic()); continue
                    if time.monotonic()-prev[1]<CONFIG['processing']['stability_seconds']: continue
                    if folder=='review' and not valid_name(src.name): continue
                    if folder=='incoming': process(src,root)
                    else:
                        with fitz.open(src) as doc:
                            if not len(doc): raise ValueError('Empty PDF')
                        organize(src,src.name,root)
                    seen.pop(src,None)
                except Exception: logging.exception('Processing failed: %s',src); seen.pop(src,None)
        seen={k:v for k,v in seen.items() if k in current}; time.sleep(CONFIG['processing']['poll_seconds'])

if __name__=='__main__': main()
