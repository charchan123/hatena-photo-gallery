"""Out-of-year retrieval of published species. No pseudo-absences, no fitting to holdout."""
import numpy as np,pandas as pd
import sys
from weather import R
sys.path.insert(0,str(R/'p'))
from live_model import together,circular
def score(train,test):
    rows=[]
    for date,group in test.groupby('date'):
        assert group.station.nunique()==1
        q=group.iloc[0]
        assert date not in set(train.date)
        gap=np.array([circular(date,t) for t in train.date])
        A=np.array([together(date,t) for t in train.date])
        B=A*np.exp(-0.5*((train.t7-q.t7)/5)**2)
        C=B*np.exp(-0.5*((np.log1p(train.p14)-np.log1p(q.p14))/1.5)**2)
        D=C*np.exp(-0.5*(((train.slope_deg-q.slope_deg)/2)**2+((train.tree_share-q.tree_share)/.15)**2))
        geo=np.where(train.station==q.station,1,np.where(train.area.str[:2]==q.area[:2],.25,0))
        W=A*geo
        for model,vals in {'month':(train.date.dt.month==date.month).astype(float),'week':(gap<=3).astype(float),'A':A,'A_area':W,'B_area':B*geo,'C_area':C*geo,'B':B,'C':C,'D_ref':D}.items():
            scores=pd.Series(np.asarray(vals),index=train.species).groupby(level=0).sum().round(12)
            scores=scores[scores>0]
            for key in group.species:
                first=ties=0
                if key in scores:
                    first=1+int((scores>scores[key]).sum());ties=int((scores==scores[key]).sum())
                ranks=np.arange(first,first+ties) if first else np.array([np.inf])
                rows.append([date,q.station,key,model,len(train),train.date.nunique(),train.species.nunique(),len(scores),first,ties,(ranks<=5).mean(),(ranks<=10).mean(),(1/ranks).mean()])
    return pd.DataFrame(rows,columns='date station species model train train_dates train_species candidates first ties top5 top10 rr'.split())
def main():
    e=pd.read_csv(R/'features.csv',parse_dates=['date'])
    env=pd.read_csv('environment.csv')
    e=e[(e.source=='ERA')&(e.status=='complete_tp')].merge(env,on='station')
    tr=e[e.year==2025];te=e[e.year==2026]
    assert tr.date.max()<te.date.min() and len(e)==len(tr)+len(te)
    def evaluate(fit,target,part):
        z=score(fit,target)
        z['fold']=part
        return z
    outputs=[evaluate(tr,te,'2026')]
    for st in sorted(te.station.unique()):
        outputs.append(evaluate(tr[tr.station!=st],te[te.station==st],'new_'+st))
    for d in sorted(tr.date.unique()):
        fit=tr[tr.date<d]
        if fit.date.nunique()>=5:outputs.append(evaluate(fit,tr[tr.date==d],'rolling25'))
    # optimism diagnostic: remove the complete date; excludes self, but allows later 2025 rows
    for d in sorted(tr.date.unique()):
        outputs.append(evaluate(tr[tr.date!=d],tr[tr.date==d],'loo25'))
    city=e[e.link=='municipal']
    outputs.append(evaluate(city[city.year==2025],city[city.year==2026],'cities_only'))
    j=pd.read_csv(R/'features.csv',parse_dates=['date'])
    j=j[(j.source=='JMA') & j.t7.notna() & j.p14.notna()].merge(env,on='station')
    outputs.append(evaluate(j[j.year==2025],j[j.year==2026],'JMA_pair'))
    z=pd.concat(outputs,ignore_index=True)
    z.to_csv(R/'ranks.csv',index=False)
    summary=z.groupby(['fold','model']).agg(n=('date','size'),dates=('date','nunique'),known=('first',lambda s:(s>0).sum()),top5=('top5','sum'),top10=('top10','sum'),mrr=('rr','mean'),candidates=('candidates','median'),train_min=('train','min'),train_max=('train','max')).round(5)
    summary.to_csv('models.csv')
    print(summary.loc['2026'])
    print(summary[summary.index.get_level_values(1).isin(['A','C'])])
    print(len(tr),tr.date.nunique(),tr.species.nunique(),len(te),te.species.nunique(),tr.species.value_counts().value_counts())
    main=z[z.fold=='2026'].pivot_table(index=['date','species'],columns='model',values='rr')
    result=[]
    for key in ['B','C','D_ref','A_area','B_area','C_area']:
        base=main.A_area if key in ['B_area','C_area'] else main.A
        d=(main[key]-base).groupby(level=0).agg(['sum','size'])
        rng=np.random.default_rng(231)
        idx=rng.integers(len(d),size=(10000,len(d)))
        delta=d['sum'].values[idx].sum(1)/d['size'].values[idx].sum(1)
        result.append([key,(main[key]-base).mean(),*np.quantile(delta,[.025,.975]),(d['sum']>0).sum(),(d['sum']<0).sum()])
    pd.DataFrame(result,columns='contrast delta_mrr p025 p975 better_days worse_days'.split()).round(5).to_csv('uncertainty.csv',index=False)
    print(pd.read_csv('uncertainty.csv'))
    for sample in [tr,te]:
        print(sample.groupby('station').date.agg(['size','nunique']))
    # Change neither parameters nor rank rule after seeing evaluation
if __name__=='__main__':main()
