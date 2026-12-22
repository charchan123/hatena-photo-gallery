"""Download only monthly tables overlapping pre-declared public sample windows."""
from weather import *
from lxml import html
import re,calendar
def parse(blob,name,y,m,b):
    doc=html.fromstring(blob.decode())
    title=''.join(doc.xpath('//h3//text()'))
    assert name+'（' in title and f'{y}年{m}月' in title,title
    data=[]
    for r in doc.xpath('//tr[@class="mtx"][td]'):
        c=[v.text_content().strip() for v in r.xpath('td')]
        if not c[0].isdigit():continue
        assert int(c[0])==len(data)+1
        def num(x,zero=False):
            if zero and x=='--':return 0.
            return float(x) if re.fullmatch('-?[0-9]+(?:[.][0-9]+)?',x) else None
        s=len(b)==5
        p=c[3 if s else 1]
        z=dict(station=name,date=dt.date(y,m,int(c[0])),p_raw=p,p=num(p,True))
        if s or b!='0989':
            assert len(c)>=(19 if s else 18)
            for key,j in zip(['t','tx','tn','rh','wind','sun','snowfall_cm','depth_cm'],[6,7,8,9,11,16,17,18] if s else [4,5,6,7,9,15,16,17]):
                z[key]=num(c[j],key in ['sun','snowfall_cm','depth_cm'])
                z[key+'_raw']=c[j]
        data.append(z)
    assert len(data)==calendar.monthrange(y,m)[1]
    return data
def collect(extra=False):
    e=pd.read_csv(R/'events.csv')
    rows=[];meta=[]
    for name,b,x,y,h,a in sites:
        if b=='0438' or (b in ('47657','0433','0441'))!=extra:continue
        if b=='47657':a=['22203','22225']
        else:a=[a]
        months=sorted({(v.year,v.month) for d in e[e.area.isin(a)].date for v in pd.date_range(end=d,periods=31)})
        for yr,m in months:
            url='https://www.data.jma.go.jp/stats/etrn/view/daily_%s1.php?prec_no=%s&block_no=%s&year=%s&month=%s&day=&view='%('s' if len(b)==5 else 'a',49 if x>=35.4 else 50,b,yr,m)
            try:
                blob=fetch(url,f'jma-{b}-{yr}-{m}',4)
                dat=parse(blob,name,yr,m,b)
                rows+=dat;meta.append([url,hashlib.sha256(blob).hexdigest()])
                pd.DataFrame(rows).to_csv(R/('extra.csv' if extra else 'jma.csv'),index=False)
                pd.DataFrame(meta,columns=['url','sha256']).to_csv(R/('extra-sources.csv' if extra else 'jma-sources.csv'),index=False)
                print(name,yr,m,len(dat),flush=True)
            except Exception as err:
                print(name,yr,m,repr(err),flush=True)
                if isinstance(err,subprocess.CalledProcessError):return

if __name__=='__main__':
    collect();collect(True)
