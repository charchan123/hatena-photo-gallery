"""Read ONE GitHub job log on stdin. Emit allowlisted aggregates, not arbitrary log text."""
import json,re,sys

def review(raw):
    lines=[re.sub(r"^\d{4}-\d\d-\d\dT\S+ +","",s).strip() for s in raw.splitlines()]
    def line(pattern):
        return next((x for v in lines if (x:=re.fullmatch(pattern,v))),None)
    api=line(r"PASS boot API (30|36)")
    result={"api":int(api[1]) if api else None}
    for key,msg in [
        ("install","install kinoko-lab01"),("launch","launch"),("archive","encrypted save"),
        ("stop","force stop"),("notRestarted","no automatic restart"),
        ("authenticated","Keystore open after guest unlock and force stop, marks and report"),
        ("mock","emulator GPS delivery and RAM-only guard"),
        ("trial","timed stop, two marks, save and release"),
        ("trialRead","encrypted five minute result recovered")]:
        match=line("(PASS|FAIL) "+re.escape(msg))
        result[key]=None if not match else match[1]=="PASS"
    for symbol,key in [("-","restricted"),("+","exempt")]:
        m=line("during run / forced idle "+re.escape(symbol)+r" (True|False) exempt (True|False) FGS (True|False) token (listed|disabled|absent|unknown|True|False)")
        result[key]=None if not m else dict(idle=m[1]=='True',exempt=m[2]=='True',foreground=m[3]=='True',
            request=m[4] if m[4] not in ('True','False') else 'unknown')
    metrics={}
    for s in lines:
        if s.startswith("timed metrics "):
            for k,v in re.findall(r"\('(points|segments|missing|marks|seconds|requests|releases|saved|match)', '(\d{1,10}|true|false)'\)",s):
                metrics[k]=int(v) if v.isdecimal() else v=="true"
    result['trialMetrics']=metrics
    m=line("active after auto stop (absent|listed|disabled|unknown)")
    result['after']=m[1] if m else 'unknown'
    result["needsReview"]=not (
        all(result.values()) and result["after"]=='absent' and metrics.get("match") is True
        and metrics.get("missing")==0 and metrics.get("segments")==1 and metrics.get("marks")==2
        and metrics.get("requests",0)>0 and metrics.get("releases")==metrics.get("requests")
        and metrics.get("saved",0)>0 and metrics.get("seconds",0)>=300
        and all(result[k]["idle"] and result[k]["foreground"] and result[k]["exempt"]==(k=="exempt")
                and result[k]["request"] in ("listed","disabled") for k in ("restricted","exempt")))
    return result
if __name__=="__main__":
    result=review(sys.stdin.read(2000000))
    print(json.dumps(result,sort_keys=True,indent=2))
    sys.exit(2 if result['needsReview'] else 0)
