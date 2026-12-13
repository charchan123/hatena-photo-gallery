// Installed only in a private build. Both pages resolve the same versioned week.
globalThis.LiveFeed = (() => {
  "use strict";
  const data=NAV_DATA, names=new Map(data.species.map((s,i)=>[s.id,i]));
  const weekMs=604800000, base=Date.parse(data.asOf);
  const offset=t=>Math.floor((t-base)/weekMs);
  const anchor=t=>base+offset(t)*weekMs;
  const coverage=area=>Object.hasOwn(data.forecast,area);
  const profile=(time,area)=>data.daily?data.daily[area]?.[Forecast.iso(time).slice(5)]:data.forecast[area]?.[offset(time)];
  function frame(today,relative,archive=""){
    if(!data.daily || (!archive && relative>=0)) return Forecast.period(today,relative,archive);
    const cutoff=Forecast.stamp(today);
    const start=anchor(archive?Forecast.stamp(archive):cutoff)+relative*weekMs;
    return {start,end:Math.min(start+6*Forecast.DAY,cutoff-Forecast.DAY),mode:"past",cutoff};
  }
  function annual(year){
    if(!data.daily) return data.annual;
    const points=[];
    for(let t=Date.UTC(year,0,1);t<Date.UTC(year+1,0,1);t+=weekMs){
      points.push({date:Forecast.iso(t),...profile(t,"all")});
    }
    return points;
  }
  const rankSource={blog:"ブログ",external:"国内標本",both:"国内標本＋図鑑",literature:"図鑑の時期",research:"未掲載・研究用"};
  function summary(frame,area,ref,focus=null,filter=null,level="all") {
    const w=offset(frame.start), actual=frame.mode==="past";
    const scope=ref && actual ? "national" : area;
    const stats=data.counts[scope]?.["w"+w];
    const scores=profile(frame.start,area);
    let rows=[];
    if (actual && w<0 && stats) {
      rows=Object.entries(stats).sort(([a,x],[b,y])=>y-x||a.localeCompare(b))
        .map(([k,count])=>({i:names.get(k),count,source:ref?"external":"blog",tier:"actual"}));
    } else if (!actual && scores) {
      rows=(ref?scores.reference:scores.normal.map(k=>[k,"blog"]))
        .map(([k,source],i)=>({i:names.get(k),source,rank:i+1}));
    }
    const eligible=rows.filter(r=>actual || ref || includes(scores.stages?.[data.species[r.i].id],level));
    const entries=eligible.filter(r=>(focus===null || r.i===focus) && (!filter || filter.has(r.i)))
      .map(r=>({...r,highlight:!actual && !ref && scores.stages?.[data.species[r.i].id]==="highlight"}));
    return {entries,primary:entries.length,supported:rows.length>0};
  }
  function includes(stage,level) {
    return level==="all" || stage==="highlight" || (level==="season" && stage==="season");
  }
  function calendar(ref,area,year) {
    const bins=data.counts[ref?"national":area];
    return data.species.map(s=>Array.from({length:12},(_,m)=>{
      const month=bins?.[year+"-"+String(m+1).padStart(2,"0")];
      return {count:month?.[s.id]||0,known:!!month && (ref ? s.hasVouchers : s.hasEvents)};
    }));
  }
  function handoff(params) {
    if(params.get("version")!==data.version) return null;
    const scope=params.get("scope"),date=params.get("date"),t=Date.parse(date);
    if(!coverage(scope)||!Number.isFinite(t)||Forecast.iso(t)!==date) return null;
    const today=Forecast.stamp(Forecast.jst());
    const past=data.daily?params.get("mode")==="past":t<base;
    if(data.daily && (past ? (t>=today || t!==anchor(t)) : (t<today || t>today+4*weekMs))) return null;
    if(!data.daily && (offset(t)>4||offset(t)<-3000 || (t>=base && t!==anchor(t)))) return null;
    const frame={start:t,mode:past?"past":"candidate"};
    const candidates=[];
    for(const ref of [false,true]){
      if(ref && past) continue; // A museum voucher is not an observation on a blog outing.
      for(const [idx,r] of summary(frame,scope,ref).entries.entries()){
        const s=data.species[r.i];
        candidates.push({species:s.id,source:r.source,rank:idx+1,lane:ref?"reference":"normal",name:s.name});
      }
    }
    if(!candidates.length) return null;
    const level=params.get("level");
    const lane=params.get("lane");
    const visible=(params.get("visible")||"").split(",").filter(Boolean);
    const profiles=profile(t,scope);
    const extra=data.filterVersion ? {
      filterVersion:data.filterVersion, level:past?"past":level, lane, visible
    } : {};
    if(data.filterVersion && (!["highlight","season","all"].includes(level) || !["normal","reference"].includes(lane) ||
        visible.some(k=>!candidates.some(c=>c.species===k && c.lane===lane &&
        (past || lane==="reference" || includes(profiles?.stages[k],level)))))) return null;
    return {...extra,date,scope,area:scope.startsWith("19")?"yamanashi":scope.startsWith("22")?"shizuoka":"other",
      model:data.model,dataVersion:data.version,generatedAt:data.generatedAt,retrospective:past,candidates};
  }
  function card(card,kind,item,position) {
    const stat=card.querySelector(".card-stat");
    if(item.rank) {
      const order=document.createElement("strong");
      order.className="display-rank";
      order.textContent=position+"位";
      order.title=(item.source==="blog"?"通常候補":"外部資料")+"の元順位 "+item.rank+"位";
      stat.append(order, " · ");
    }
    if(item.highlight) {
      const flag=document.createElement("span");
      flag.className="highlight-badge";flag.textContent="注目";
      card.querySelector("h3").after(flag);
    }
    stat.append(rankSource[item.source]+
      (item.count?" "+item.count+"件":"")+" · "+(kind.photographed?"撮影済み":"未撮影"));
    if(!kind.guide) { stat.append(" · 図鑑未掲載"); return; }
    const detail=document.createElement("details");
    const title=document.createElement("summary");
    title.textContent="図鑑の基本情報";
    detail.append(title);
    for(const [label,value] of [["学名",kind.scientific],["発生時期",kind.season],["生育環境",kind.habitat],
        ["生態",kind.ecology],["出典",kind.sources?"図鑑に"+kind.sources+"件":"出典一覧なし"]]){
      const p=document.createElement("p");p.textContent=label+"　"+(value||"未確認");detail.append(p);
    }
    detail.className="live-guide";
    stat.after(detail);
  }
  return {summary,calendar,handoff,anchor,coverage,card,includes,frame,annual};
})();
