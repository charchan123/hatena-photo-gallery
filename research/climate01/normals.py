from weather import *
from lxml import html
import re
events=pd.read_csv(R/'events.csv')
rows=[]
for name,b,x,y,h,a in sites:
    if b not in ('47654','47640','47656'):continue
    for m in sorted({int(v[5:7]) for v in events[events.area==a].date}):
        url=f'https://www.data.jma.go.jp/stats/etrn/view/nml_sfc_d.php?prec_no={49 if b=="47640" else 50}&block_no={b}&year=&month={m}&day=&view='
        try:
            data=fetch(url,f'nml-{b}-{m}',7)
            doc=html.fromstring(data.decode())
            assert name+'（' in doc.xpath('//h3')[0].text_content()
            table=[[v.text_content().strip() for v in r] for r in doc.xpath('//tr[@class="mtx"]')]
            assert '平均気温' in table[0][2] and table[1][2]=='1991～2020'
            for row in table[3:]:
                if re.fullmatch(r'[0-9]+日',row[0]) and re.fullmatch(r'-?[.0-9]+',row[2]):
                    rows.append([name,'%02d-%02d'%(m,int(row[0][:-1])),float(row[2]),url])
            pd.DataFrame(rows,columns=['station','md','nml','url']).to_csv(R/'normals.csv',index=False)
            print(name,m,len(rows),flush=True)
        except Exception as e:print(name,m,repr(e),flush=True)
