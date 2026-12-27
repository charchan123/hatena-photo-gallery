"""Read completed job log via stdin and emit only allowlisted measurements.

Usage: python lab3/collect.py <head sha> <run> <job> <api> <conclusion> < job.log
Never persist the original stream. Reject foreign SHAs and unknown fields.
"""
import sys,re,json
sha,run,job,api,state=sys.argv[1:]
assert re.fullmatch('[0-9a-f]{40}',sha) and run.isdecimal() and job.isdecimal()
assert api in ('30','36','37') and state in ('success','failure','cancelled','timed_out')
validkeys=set("""batteryStart batteryEnd thermalStart thermalEnd api wifi data route bt peer dark sha kind utc plan minutes span lock fgs state deep exempt lps mIsActive mIsEnabled
mSupportedConfig mEnabledByDefaultConfig mStandbyTimeoutConfig supported ok errors metrics points
segments missing marks requests releases seconds saved match failures window metres maxGap offMs
lateMs overMs cpuMs pssKiB enable disable idle standby web restoredPoints restoredMetres restoredMarks
restoredSegments results action operation values before after delta exit""".split())
def safe(x):
    if isinstance(x,dict):return all(k in validkeys and safe(v) for k,v in x.items())
    if isinstance(x,list):return all(safe(v) for v in x)
    if type(x) in (bool,int):return True
    return isinstance(x,str) and bool(re.fullmatch(r'[a-zA-Z0-9 +,_.:-]{1,70}',x))
events=[]
for line in sys.stdin:
    if 'LAB03 {' not in line:continue
    e=json.loads(line.partition('LAB03 ')[2])
    if not safe(e) or e['sha']!=sha or e['api']!=api:raise SystemExit('unrecognized metric or source')
    events.append(e)
result={'run':int(run),'job':int(job),'sha':sha,'api':int(api),'conclusion':state,
        'events':events,'status':'incomplete'}
if events:
    result.update(start=events[0]['utc'],lastEvent=events[-1]['utc'],plan=events[0]['plan'])
    expected={'reconnect':[5],'overlap':[],'regular':[5],'qpr':[],'upgrade':[],'stages':[5,10,30,60],'mixed':[],'idle':[],'extended':[60],'api':[5],'short':[],'stress':[],'both':[10,30],'five':[5],'ten':[10],'half':[30],'hour':[60],'three':[180],'fiveHours':[300]}
    seen=[e['minutes'] for e in events if e['kind']=='verify' and e['ok']]
    clean=all(e.get('ok',True) for e in events)
    if result['plan']=='fiveHours':
        clean=clean and any(e['kind']=='intermediate' and e['ok'] for e in events)
    if result['plan']=='mixed':
        clean=clean and sum(e['kind']=='mixedSample' for e in events)==25 and any(e['kind']=='mixed' for e in events)
    if result['plan']=='stress':
        clean=clean and sum(e['kind']=='recovery' for e in events)==5 and any(e['kind']=='keyloss' for e in events)
    if state=='success' and clean and expected[result['plan']]==seen:result['status']='pass'
    elif state!='success' or not clean:result['status']='review'
json.dump(result,sys.stdout,indent=2)
print()
