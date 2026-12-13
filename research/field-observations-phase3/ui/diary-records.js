"use strict";

// Display only. Never mutate the stored, hashed payload or infer taxonomy from a name.
function visitCounts(p) {
  const rows=p.details?.rows ?? [];
  const normalize=name=>name.normalize("NFKC").trim();
  const disputed=new Set(conflictingRows(p.details,p.species).map(r=>r.id));
  const found=new Set(p.species.filter(id=>!disputed.has(id)).map(id=>normalize(species[id])));
  const missed=new Set();
  let unknown=0, memos=0;
  for (const r of rows) {
    if (r.memo.trim()) memos++;
    if (disputed.has(r.id)) continue;
    if (r.state==="searched") missed.add(normalize(species[r.id]));
    if (!r.id && r.state==="found") {
      if (r.identified) found.add(normalize(r.name));
      else unknown++;
    }
  }
  for (const name of found) missed.delete(name);
  return {found:found.size,missing:missed.size,unknown,memos};
}
function durationLabel(p) {
  const min=Math.floor(p.seconds/60),sec=p.seconds%60;
  return (p.method==="estimate" ? "約" : "")+(min>=60 ? Math.floor(min/60)+"時間" : "")+
    min%60+"分"+(sec ? sec+"秒" : "");
}
function recordSummary(container,p,heading="p") {
  const {found,missing,unknown,memos}=visitCounts(p);
  const date=node(heading,new Intl.DateTimeFormat("ja-JP",{dateStyle:"long",timeZone:"Asia/Tokyo"})
    .format(new Date(p.date+"T12:00:00+09:00")));
  date.className="record-date";
  const meta=node("p",areas[p.area]+"　·　探索時間 "+durationLabel(p));
  meta.className="record-meta";
  const stats=node("div",""); stats.className="record-stats";
  for (const [label,count,unit] of [["発見",found,"種"],["未発見",missing,"種"],["未同定",unknown,"件"],["メモ",memos,"件"]]) {
    const item=node("div",label+" ");
    const number=node("strong",String(count));
    number.append(node("small",unit)); item.append(number); stats.append(item);
  }
  container.replaceChildren(date,meta,stats);
}
function recordActions(group,row,compact=false) {
  group.replaceChildren();
  function add(label,callback) {
    const button=node("button",label);
    button.type="button"; button.className="secondary";
    button.addEventListener("click",()=>{
      if (get("saved-dialog").open) get("saved-dialog").close();
      callback();
    });
    group.append(button);
  }
  add(compact?"確認・修正":"記録を確認・修正",()=>edit(row));
  add(compact?"ブログ執筆用":"ブログ執筆用の記録",()=>openBlog(row.payload));
  if (!compact) {
    add("新しい探索記録",()=>{
      get("save-receipt").hidden=true;
      get("save-status").textContent="";
      tell("");
      if (!active && !draftHasWork(draftSnapshot()) && !reviewRows.length && fromNavigation()) {
        applyNavigation(fromNavigation());
        renderReview();
      }
      fields.date.focus({preventScroll:true});
      get("entry-h").scrollIntoView({block:"start"});
    });
    const link=node("a","発生ナビへ戻る");link.href="index.html";group.append(link);
  }
}
function showReceipt(row) {
  recordSummary(get("receipt-data"),row.payload);
  recordActions(get("receipt-actions"),row);
  get("save-receipt").hidden=false;
  recordSummary(get("saved-data"),row.payload);
  recordActions(get("saved-actions"),row);
  const dialog=get("saved-dialog");
  dialog.showModal();
  dialog.scrollTop=0;
}
function closeToReceipt() {
  get("saved-dialog").close();
  get("receipt-title").focus({preventScroll:true});
  get("save-receipt").scrollIntoView({block:"center"});
}
get("close-saved").addEventListener("click",closeToReceipt);
get("saved-dialog").addEventListener("cancel",event=>{event.preventDefault();closeToReceipt();});

let historyLog=[], historyGroups, historyTab="visit", limit=5;
function draw(rows,tab="visit") {
  historyLog=rows;
  const superseded=new Set(rows.map(r=>r.payload.replaces).filter(Boolean));
  historyGroups={visit:[],revision:[],forecast:[]};
  for (const row of rows) {
    const key=row.kind==="forecast" ? "forecast" : superseded.has(row.hash) ? "revision" : "visit";
    historyGroups[key].push(row);
  }
  // Most recent exploration first, even after a late correction to an old trip.
  historyGroups.visit.sort((a,b)=>b.payload.date.localeCompare(a.payload.date)||b.ordinal-a.ordinal);
  historyGroups.forecast.reverse();
  historyGroups.revision.reverse();
  switchHistory(tab);
}
function switchHistory(tab) {
  historyTab=tab;limit=5;
  get("history-help").textContent={
    visit:"探索結果や発見したキノコ、探索時間、メモを確認できます。",
    forecast:"保存した候補です。探索結果との答え合わせに使います。",
    revision:"探索記録を修正する前の内容を確認できます。"
  }[tab];
  get("entries").scrollTop=0;
  for (const b of document.querySelectorAll("[data-list]")) b.setAttribute("aria-pressed",String(b.dataset.list===tab));
  renderHistory();
}
function renderForecast(section,p) {
  const localName=typeof NAV_BOUNDARIES==="undefined"?null:NAV_BOUNDARIES.find(r=>r.id===p.scope)?.name;
  const region=p.scope==="all"?"全地域":localName ||
    (/^\d{5}$/.test(p.scope||"")?"市町村コード "+p.scope:areas[p.area]);
  section.append(node("h3",p.date+" の週 ・ "+region));
  section.append(node("p","保存 "+dayText(p.createdAt)+" "+formatTime.format(new Date(p.createdAt))));
  const names=new Map(p.candidates.map(c=>[c.species,c]));
  const displayName=c=>real?c.name:species[c.species];
  if (p.retrospective || p.model==="retrospective-fixture-v42") section.append(node("p","事後入力の候補（評価対象外）"));
  else if(!real) section.append(node("p","試験用の候補"));
  if(Array.isArray(p.visible)) {
    const label=p.lane==="reference"?"外部資料の参考候補":
      {highlight:"今週の注目候補",season:"季節候補",all:"すべての候補",past:"過去の観察記録"}[p.level];
    section.append(node("strong",label+" ・ 保存時の画面 "+p.visible.length+"種"));
    if(p.visible.length){
      const list=node(p.retrospective?"ul":"ol","");
      list.className="saved-visible";
      for(const key of p.visible) list.append(node("li",displayName(names.get(key))));
      section.append(list);
    }else section.append(node("p","保存時の絞り込みでは該当する種がありませんでした。"));
  }else section.append(node("p","旧版の保存記録には、画面に表示していた種の情報がありません。"));
  const all=node("details","");
  all.className="saved-all";
  all.append(node("summary","全候補の詳細（"+p.candidates.length+"種）"));
  const groups=[
    ["通常候補",c=>c.lane==="normal"],
    ["外部参考候補",c=>c.lane==="reference" && c.source!=="research"],
    ["図鑑未掲載・研究用候補",c=>c.source==="research"]
  ];
  for(const [label,match] of groups) {
    const items=p.candidates.filter(match);
    if(!items.length) continue;
    all.append(node("h4",label+"（"+items.length+"種）"));
    const list=node(p.retrospective?"ul":"ol","");
    for(const c of items){
      const li=node("li",displayName(c)+(real?" · "+sourceLabels[c.source]:""));
      if(!p.retrospective)li.value=c.rank;
      list.append(li);
    }
    all.append(list);
  }
  section.append(all);
  if(real){
    const data=node("details","");
    data.append(node("summary","データの詳細"),node("p","モデル "+p.model),
      node("p","データ識別番号 "+p.dataVersion),node("p","絞り込み版 "+(p.filterVersion||"記録なし")));
    section.append(data);
  }
}
function renderHistory() {
  const group=historyGroups[historyTab];
  const container=get("entries");
  if (limit===5) container.replaceChildren();
  if (!group.length) container.append(node("p",{visit:"保存した探索記録はありません。",forecast:"保存した予測候補はありません。",revision:"修正前の記録はありません。"}[historyTab]));
  for (const row of group.slice(container.childElementCount,limit)) {
    const section=node("article",""),p=row.payload;
    const detail=text=>{const line=node("p",text);line.className="detail";section.append(line);};
    if (row.kind==="forecast") {
      renderForecast(section,p);
    } else {
      const old=historyTab==="revision";
      recordSummary(section,p,"h3");
      const method={automatic:"自動計測",manual:"手入力",estimate:"概算",corrected:"計測または記録を修正"}[p.method];
      detail([outcomes[p.result],p.photo?"撮影あり":"撮影なし",method].join(" ・ "));
      const hasConflict=conflictingRows(p.details,p.species).length>0;
      if (hasConflict) detail("要確認：旧版の確認結果に食い違いがあります。該当種の集計は保留です。");
      if (old) {
        detail("修正前の履歴（集計対象外）");
        const info=node("details","");
        info.append(node("summary","修正前の内容を見る"));
        const text=node("p",hasConflict ? "内容の確認が必要です。" : blogText(p,true)); text.style.whiteSpace="pre-wrap";info.append(text);section.append(info);
      } else {
        const prior=matchFor(historyLog,row);
        if (prior && p.species.length) {
          for (const [lane,label] of [["normal","通常候補"],["reference","参考候補"]]) {
            const hits=prior.payload.candidates.filter(c=>c.lane===lane && p.species.includes(c.species));
            if (prior.payload.visible) detail(label+"の画面表示との一致 "+hits.filter(c=>prior.payload.visible.includes(c.species)).length+"種");
            detail(label+"："+(hits.map(c=>species[c.species]+"（"+c.rank+"位）").join("、") || "記録との一致なし"));
          }
        } else if (prior) detail("評価対象となる種の観察なし");
        else detail(p.method==="automatic" ? "探索前に保存した候補なし" : "事前予測評価の対象外");
      }
    }
    const stamp=node("time","保存 "+new Date(p.createdAt).toLocaleString("ja-JP",{timeZone:"Asia/Tokyo"}));
    stamp.dateTime=p.createdAt;section.append(stamp);
    if (historyTab==="visit") {
      const group=node("div","");group.className="record-actions compact";
      recordActions(group,row,true);section.append(group);
    }
    container.append(section);
  }
  get("history-count").textContent="全"+group.length+"件中 "+Math.min(limit,group.length)+"件を表示"+
    (historyTab==="visit" ? " ・ 探索日順" : " ・ 保存順");
  get("show-more").hidden=limit>=group.length;
}
for (const b of document.querySelectorAll("[data-list]")) b.addEventListener("click",()=>switchHistory(b.dataset.list));
get("show-more").addEventListener("click",()=>{
  const first=limit;
  limit+=5;
  renderHistory();
  const card=get("entries").children[first];
  if (card) {card.tabIndex=-1;card.focus({preventScroll:true});card.scrollIntoView({block:"start"});}
});
