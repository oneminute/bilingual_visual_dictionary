"""Build a self-contained, private study book from a local DK PDF."""
import base64, io, json, re, sys
from pathlib import Path
import fitz
from PIL import Image

def extract(page):
    rows = []
    zh = ''
    prev = False
    for block in page.get_text('dict', flags=0)['blocks']:
        for line in block['lines']:
            for s in line['spans']:
                t = ' '.join(s['text'].split())
                if not t:
                    continue
                f = s['font']
                if 'MHei' in f and not (re.search('[a-zA-Z]',t) and s['size']>10 and not re.search('[一-龥]',t)):
                    if not prev:
                        zh = ''
                    zh += t
                    prev = True
                    continue
                prev = False
                if ('BlissProPN-Medium' not in f and 'MHei' not in f) or not re.search('[a-zA-Z]', t):
                    continue
                size = round(s['size'],1)
                x,y,r,b = s['bbox']
                if y < 28 or y > 630 or t.lower()=='vocabulary':
                    zh = ''
                    continue
                if not zh and rows and abs(rows[-1][5]-y)<16 and (abs(rows[-1][2]-x)<85 or size>10):
                    rows[-1][0] += ' '+t
                    rows[-1][2] = min(rows[-1][2],x)
                    rows[-1][4] = max(rows[-1][4],r)
                    rows[-1][5] = max(rows[-1][5],b)
                else:
                    rows.append([t,zh,x,y,r,b,size])
                zh = ''
    for row in rows:
        en = re.sub(r"^I (?!need |have |want )", "", row[0]) if page.number < 300 else row[0]
        row[0] = re.sub(r" *\(v\)$", "", en).strip()
        if en == "Which bus goes to…?":
            row[1] = "哪路车去…？"
        if en == "Do you stop at…?":
            row[1] = "在…停吗？"
    return sorted(rows,key=lambda a:(a[3],a[2]))

if __name__=='__main__':
    doc=fitz.open(sys.argv[1])
    assert len(doc)==362, 'Expected the 362-page edition'
    data=[extract(p) if 12<=i<=324 else [] for i,p in enumerate(doc)]
    template=Path(__file__).with_name('template.html').read_text(encoding='utf8')
    with open('WordGarden.html','w',encoding='utf8') as out:
        out.write(template.replace('/*BOOK*/',json.dumps(data,ensure_ascii=False).replace('<','\\u003c')))
        for i,page in enumerate(doc):
            buf=io.BytesIO()
            m=page.get_pixmap(matrix=fitz.Matrix(2.3,2.3))
            Image.frombytes('RGB',(m.width,m.height),m.samples).save(buf,'JPEG',quality=83)
            out.write(f'<script type="text/plain" id="p{i}">'+base64.b64encode(buf.getvalue()).decode()+'</script>')
        out.write('<script>start()</script></body></html>')
