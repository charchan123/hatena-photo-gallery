/* Only for the isolated, downloadable preview. No network transport. */
(() => {
  const buckets = new Map();
  window.turnstile = {render(place,options){
    const button=document.createElement('button');
    button.type='button';button.textContent='人間確認を試す（模擬）';
    button.onclick=()=>options.callback('preview');place.append(button);return 1;
  },remove(){}};
  const ok=data=>new Response(JSON.stringify(data),{headers:{'Content-Type':'application/json'}});
  window.fetch=async(input,options={})=>{
    if(input==='research-comments-config.json')return ok({enabled:true,api_url:'https://preview.invalid',release_approval:'preview',turnstile_site_key:'mock'});
    if(input==='https://preview.invalid/v1/case-activity')return ok({case_ids:[]});
    if(!String(input).startsWith('https://preview.invalid/v1/cases/'))throw Error('offline');
    const url=new URL(input),thread=url.pathname.split('/')[3];
    if(!buckets.has(thread))buckets.set(thread,[]);
    const rows=buckets.get(thread);
    if(options.body){
      const req=JSON.parse(options.body);
      if(url.pathname.endsWith('/delete')){
        const item=rows.find(x=>x.id===url.pathname.split('/').at(-2));
        if(!item||item.owner!==req.delete_token)return new Response('{}',{status:403});
        item.state='deleted';return ok({});
      }
      if(!url.pathname.endsWith('/comments'))return ok({});
      const comment={seq:rows.length+1,id:crypto.randomUUID(),created_at:new Date().toISOString(),body:req.body,nickname:req.nickname,state:'published'};
      rows.push({...comment,owner:req.delete_token});return ok({comment});
    }
    const q=url.searchParams;
    const start=q.has('latest')?Math.max(0,rows.length-10):q.has('before')?Math.max(0,+q.get('before')-11):+q.get('after')||0;
    return ok({comments:rows.slice(start,start+10).map(({owner,...item})=>item),next_cursor:start+10<rows.length?start+10:null,previous_cursor:start?start+1:null});
  };
  window.addEventListener('DOMContentLoaded',()=>{
    const form=document.querySelector('.k-search form');
    form?.addEventListener('submit',e=>{e.preventDefault();location.href='diary.html?q='+encodeURIComponent(form.elements.q.value)});
    document.querySelectorAll('a').forEach(a=>{
      if(a.href.startsWith('https://exsudoporus-ruber.hatenablog.jp/')){
        a.target='_blank';a.rel='noopener noreferrer';
      }
    });
    if(!document.querySelector('#local-list'))return;
    const {articles,popular}=window.journal, params=new URLSearchParams(location.search);
    const q=params.get('q')||'',m=params.get('month'),cat=params.get('category'),pop=params.has('popular');
    const norm=s=>s.normalize('NFKC').toLowerCase().replace(/[ァ-ヶ]/g,c=>String.fromCharCode(c.charCodeAt(0)-96));
    const data=articles.filter(a=>(!m||a.date.startsWith(m))&&(!cat||a.tags.includes(cat))&&norm(a.title+a.text+a.tags.join(' ')).includes(norm(q)));
    if(pop)data.sort((a,b)=>popular.indexOf(a.id)-popular.indexOf(b.id));
    const offset=Math.max(0,(+params.get('page')-1)*10||0);
    function add(e,t,v,c,href){
      const node=document.createElement(t);
      if(c)node.className=c;if(v)node.textContent=v;if(href)node.href=href;
      e.append(node);return node;
    }
    const app=document.querySelector('#local-list');
    add(app,'h1',(q||m||cat||'キノコ探索日記')+'　'+data.length+'記事');
    const nav=add(app,'nav','','local-sort');
    function link(k,n){let p=new URLSearchParams(params);p.delete('page');n?p.set(k,n):p.delete(k);return '?'+p}
    for(const [name,n] of [['新着順',null],['人気順','1']])add(nav,'a',name,pop===!!n?'on':'',link('popular',n));
    for(const a of data.slice(offset,offset+10)){
      const row=add(app,'article','','local-row'),dest='post-'+a.id+'.html';
      const img=add(add(row,'a','','',dest),'img');img.src=a.img;img.alt='';img.loading='lazy';
      let body=add(row,'div');add(add(body,'h2'),'a',a.title,'',dest);add(body,'time',a.date);add(body,'p',a.excerpt);
      const tags=add(body,'div','','local-tags');
      for(const t of a.tags) add(tags,'a',t,'','?category='+encodeURIComponent(t));
      add(body,'a','元記事でスターを見る・追加する','local-star',a.url).target='_blank';
    }
    const pages=add(app,'nav','','local-sort');
    if(offset)add(pages,'a','前へ','',link('page',offset/10));
    if(offset+10<data.length)add(pages,'a','次へ','',link('page',offset/10+2));
    if(!data.length)add(app,'p','該当する記事がありません。');
    if(q||cat||m)add(app,'a','探索日記に戻る','','diary.html');
  });
})();

// Local files have no readable cross-file CSSOM in some browsers.
// Leave the production LightGallery checks intact and supply a file viewer.
if(location.protocol==='file:')document.addEventListener('click',event=>{
 const a=event.target.closest('.best-shot-photo,.research-photo');
 if(!a||event.ctrlKey||event.metaKey||event.shiftKey)return;
 event.preventDefault();event.stopImmediatePropagation();
 const dialog=document.createElement('dialog'),close=document.createElement('button'),img=new Image();
 close.textContent='閉じる';close.onclick=()=>dialog.close();
 dialog.setAttribute('aria-label','写真の拡大表示');
 img.alt=a.querySelector('img')?.alt||'';img.src=a.href;
 dialog.append(close,img);dialog.className='local-photo';document.body.append(dialog);
 dialog.onclose=()=>{dialog.remove();a.focus()};dialog.showModal();
},true);
