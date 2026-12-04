import datetime as dt
import re
import unicodedata
from decimal import Decimal

TYPES = 'OBR|PR|OR|OTHER'
FULL = re.compile(rf'({TYPES}) - (\d+) - (\d{{4}}-\d{{2}}-\d{{2}}) - (.+)\.pdf',re.I)
SHORT = re.compile(rf'(\d{{4}}-\d{{2}}-\d{{2}})_({TYPES})_(\d+)\.pdf',re.I)
RESERVED = re.compile(r'^(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\.|$)', re.I)

def clean(value):
    value=unicodedata.normalize('NFC',str(value))
    value=''.join(' ' if unicodedata.category(c).startswith('C') or c in '<>:"/\\|?*' else c for c in value)
    value=re.sub(r'\s+',' ',value).strip(' .')
    value=value.replace(' - ',' – ')
    if RESERVED.match(value): value='_'+value
    return value

def clip(value, limit):
    return value.encode('utf-8')[:limit].decode('utf-8','ignore').rstrip(' .')

def make_name(kind,control,date,payee,particulars,office,amount,limit=160):
    kind=kind.upper()
    if not re.fullmatch(TYPES,kind) or not re.fullmatch(r'\d+',control): raise ValueError('Invalid type or control')
    fields=[clean(x) for x in (payee,particulars,office)]
    if not all(fields): raise ValueError('Missing filename metadata')
    tail=f'{Decimal(amount):.2f}'
    prefix=f'{kind} - {control} - {date.isoformat()} - '
    budget=limit-len((prefix+' - '*3+tail+'.pdf').encode('utf-8'))
    if budget<12: raise ValueError('Filename budget too small')
    sizes=[min(len(x.encode('utf-8')),budget//3) for x in fields]
    remaining=budget-sum(sizes)
    for i in (1,0,2):
        extra=min(remaining,len(fields[i].encode('utf-8'))-sizes[i]); sizes[i]+=extra; remaining-=extra
    return prefix+' - '.join([clip(x,n) for x,n in zip(fields,sizes)]+[tail])+'.pdf'

def valid_name(name):
    m=FULL.fullmatch(name)
    try:
        if m:
            parts=m[4].split(' - ')
            if len(parts)!=4 or not all(parts) or any(clean(p)!=p for p in parts) or not re.fullmatch(r'\d+\.\d{2}',parts[-1]): return None
            return dt.date.fromisoformat(m[3]),m[1].upper(),m[2]
        m=SHORT.fullmatch(name)
        if m: return dt.date.fromisoformat(m[1]),m[2].upper(),m[3]
    except ValueError: pass
    return None

LABEL = re.compile(r'\b(?P<label>CONTROL\s*(?:NO\.?|NUMBER|#)?|DATE(?:\s+RECEIVED)?|PAYEE|PARTICULARS?|(?:DEPT\.?\s*/?\s*)?OFFICE|DEPARTMENT|TOTAL\s+AMOUNT|AMOUNT)\s*[:#]?\s*',re.I)
def metadata(text):
    matches=list(LABEL.finditer(text))
    result={}
    for i,m in enumerate(matches):
        value=text[m.end():matches[i+1].start() if i+1<len(matches) else len(text)].strip()
        key=m['label'].upper()
        if key.startswith('CONTROL'):
            v=re.match(r'\d{3,12}\b',value); key='control'; value=v[0] if v else ''
        elif key.startswith('DATE'):
            v=re.match(r'(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})|(\d{4})-(\d{2})-(\d{2})',value)
            key='date'; value=''
            if v:
                try: value=dt.date(int(v[3]),int(v[1]),int(v[2])) if v[1] else dt.date(int(v[4]),int(v[5]),int(v[6]))
                except ValueError: pass
        elif 'AMOUNT' in key:
            v=re.match(r'(?:PHP|₱|P)?\s*(\d[\d,]*\.\d{2})\b',value,re.I); key='amount'; value=v[1].replace(',','') if v else ''
        elif key.startswith('PARTICULAR'): key='particulars'
        elif key=='PAYEE': key='payee'
        else: key='office'
        if isinstance(value,str): value=' '.join(value.split())
        if value:
            if key in result and result[key]!=value: result[key]=None
            else: result[key]=value
    return result
