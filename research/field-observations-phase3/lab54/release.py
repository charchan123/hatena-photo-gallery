"""Fail closed at the preparation boundary. No approval or publish function."""
from threading import Lock


def require_safe(diff, sizes):
    if any(diff["needs_review"].values()):
        raise ValueError("種ID・分類・名称を確認してください")
    if any(diff["photos"][k] for k in ("removed","retired_or_deleted","no_longer_accepted")) or diff["representative"]["removed"]:
        raise ValueError("画像の除外・退役を確認してください")
    if diff["events"]["removed"] or diff["ranks"]["compared"]!=366:
        raise ValueError("観察の減少または日別資料の不足")
    for before,after in sizes:
        if min(before,after)<=0 or abs(before-after)>before*.2:
            raise ValueError("件数の変化を確認してください")


def prepare(event,previous,current,expected):
    if event.get("result")!="success" or event.get("published")!=expected or current["pages"]!=expected:
        raise ValueError("公開版を確認できません")
    if current["source"]!="lab54" or previous["source"]!="lab54":
        raise ValueError("合成パックだけを扱います")
    for d in (previous,current):
        if len({s["id"] for s in d["species"]})!=len(d["species"]):
            raise ValueError("重複した種ID")
        if any(len(rows)!=366 for rows in d["daily"].values()):
            raise ValueError("日別資料が不足しています")
    from update_live import changes
    def sample(d):
        units={(k,m,n) for m,counts in d["counts"]["all"].items() if not m.startswith("w")
               for k,count in counts.items() for n in range(count)}
        photos={u:{} for u in units}
        return photos,set(photos),units,b''
    old,new=sample(previous),sample(current)
    delta=changes(previous,current,{}, {},old,new)
    require_safe(delta,[(len(old[0]),len(new[0]))])
    return {"before":len(old[0]),"after":len(new[0]),"species":len(current["species"]),
            "changed":delta["ranks"]["normal_changed"],"season":delta["ranks"]["seasonal_count_changed"],
            "sourceDate":current["sourceDate"],"model":current["model"],"filter":current["filterVersion"]}


class Staging:
    """Only switches between two bundled synthetic versions in process memory."""
    def __init__(self,summary):
        self.summary=summary
        self.lock=Lock()
        self.pending=False
        self.revision=1
        self.history=["合成資料 1 で起動"]

    def preview(self,step):
        with self.lock:
            if step=="prepare" and self.revision==1:
                self.pending=True
                self.history.append("差分を確認し、試験用の資料 2 を準備")
            elif step=="simulate" and self.pending:
                self.revision=2
                self.pending=False
                self.history.append("端末の取得先を合成資料 2 に切替")
            elif step=="rollback" and self.revision==2:
                self.revision=1
                self.history.append("合成資料 1 に復旧")
            elif step!="view":
                raise ValueError("Invalid transition")
            return dict(self.summary,revision=self.revision,pending=self.pending,history=self.history[-5:])
