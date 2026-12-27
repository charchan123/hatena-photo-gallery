"""Rebuild CSV from sanitized event evidence. Require actual verifier output for every window."""
from pathlib import Path
import csv,json
root=Path(__file__).resolve().parent
rows=[]
for file in sorted(root.glob("run-*.json")):
    result=json.loads(file.read_text())
    events=result['events']
    for e in events:
        assert e['sha']==result['sha'] and int(e['api'])==result['api']
        if e['kind']!='timedEnd':continue
        minutes=e['minutes']
        def at(stage):
            return next((p for p in events if p['kind']==stage and p.get('minutes')==minutes),{})
        start=at('timedStart')
        verify=at('verify')
        m=e['metrics']
        # No timed window was established. Keep this in the run evidence only.
        if not m: continue
        v=verify.get('metrics',{})
        target=12*minutes
        samples=[p for p in events if p['kind']=='sample' and p.get('minutes')==minutes and p['span']<minutes*60-5]
        ok=bool(start and verify.get('ok') and m.get('window')==target and m.get('match') and
                m.get('segments')==1 and m.get('marks')==2 and m.get('failures')==0 and
                m.get('missing')==0 and m.get('requests')==m.get('releases') and e.get('lock')=='absent'
                and v.get('web')==v.get('restoredPoints')==m.get('points') and v.get('restoredMarks')==2
                and v.get('restoredMetres')==m.get('metres') and v.get('restoredSegments')==1 and
                samples and all(p['fgs'] for p in samples))
        rows.append(dict(run=result['run'],job=result['job'],sha=result['sha'],api=result['api'],
            minutes=minutes,beginUTC=start.get('utc'),endUTC=e.get('utc'),verifiedUTC=verify.get('utc'),
            target=target,percentage=round(100*m.get('window',0)/target,2),**m,**v,
            fgsObserved=sum(p['fgs'] for p in samples),samples=len(samples),lockAfter=e.get('lock'),
            windowVerdict='pass' if ok else 'review',jobConclusion=result['conclusion']))
assert rows
with (root/'windows.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for v in rows for k in v)),lineterminator='\n')
    writer.writeheader()
    for row in sorted(rows,key=lambda v:(v['minutes'],v['api'])):
        writer.writerow(row)
        print(row['minutes'],row['api'],row['windowVerdict'],row['jobConclusion'])
