const collection = typeof archive==='undefined'?articles:archive;
const $ = s => document.querySelector(s);
const icons = {
 search:'<circle cx="10.5" cy="10.5" r="7.5"/><path d="M16 16l5 5"/>',
 moon:'<path d="M20.8 14.2A9 9 0 019.8 3.1 9 9 0 1020.8 14.2Z"/>',
 sun:'<circle cx="12" cy="12" r="4"/><path d="M12 1v2m0 18v2M1 12h2m18 0h2M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2"/>',
 calendar:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M7 3v4M17 3v4"/>',
 book:'<path d="M12 6Q8 3 2 5v15q6-2 10 1 4-3 10-1V5q-6-2-10 1v15"/>',
 clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 mark:'<path d="M5 5q0-2 2-2h10q2 0 2 2v16l-7-5-7 5Z"/>',
 arrow:'<path d="M5 12h14m-6-6 6 6-6 6"/>',
 up:'<path d="M6 18L18 6M7 6h11v11"/>',
 down:'<path d="M6 9l6 6 6-6"/>',
 left:'<path d="M14 6l-6 6 6 6"/>',
 right:'<path d="M10 6l6 6-6 6"/>',
 code:'<path d="M7 7l-5 5 5 5m10-10 5 5-5 5m-3-13-4 16"/>',
 copy:'<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M15 5V4a1 1 0 00-1-1H4a1 1 0 00-1 1v10a1 1 0 001 1h1"/>',
 check:'<path d="M5 12l5 5L20 6"/>',
 rss:'<circle cx="5" cy="19" r="1.5" fill="currentColor"/><path d="M4 4a16 16 0 0116 16M4 11a9 9 0 019 9"/>',
};
const icon = name=>`<svg class="icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${icons[name]}</svg>`;
document.querySelectorAll('[data-icon]').forEach(el=>el.outerHTML=icon(el.dataset.icon));
$('#total').textContent=articles.length+' 篇选读';
const prompts = [
 ['给仓库画一张导航图','请以第一次接手项目的开发者视角，只读检查当前仓库。列出入口文件、主要模块和测试命令，注明依据的文件路径。最后给出一份精简的 AGENTS.md 目录草案，不要修改文件。'],
 ['检查一个测试是否有效','选一个最近修复的缺陷，阅读修复前后的差异和相关测试。指出哪条断言能捕捉旧行为，给出最小复现步骤和预期失败信息。区分推断与实际运行结果，不要改动仓库。'],
 ['为下次会话写交接笔记','请阅读当前分支的改动和最近三次提交，整理一份交接笔记。分列已完成、仍待验证、下一步最小任务。每项附文件路径或可复现的命令，不要将未执行的测试写为通过。']
];
let timer;
function toast(msg){
 $('#toast').textContent=msg;
 clearTimeout(timer);
 timer=setTimeout(()=>$('#toast').textContent='',2200);
}
function get(key,fallback){
 try{return JSON.parse(localStorage.getItem('stackread:'+key))??fallback;}catch{return fallback;}
}
function save(key,value){
 try{localStorage.setItem('stackread:'+key,JSON.stringify(value));}
 catch{toast('当前浏览器限制存储，改动仅本次打开有效');}
}
const saved=new Set(get('saved',[]));
let dark=get('dark',matchMedia('(prefers-color-scheme:dark)').matches);
function theme(){
 document.documentElement.classList.toggle('dark',dark);
 $('#theme').innerHTML=icon(dark?'sun':'moon');
 $('#theme').title=dark?'切换浅色':'切换深色';
}
theme();
$('#theme').onclick=()=>{dark=!dark;theme();save('dark',dark);};
const ext='target="_blank" rel="noopener noreferrer"';
const mark=(key,name)=>`<button class="mark" data-save="${key}" aria-pressed="${saved.has(key)}" aria-label="收藏 ${name}" title="${saved.has(key)?'取消收藏':'收藏'}">${icon('mark')}</button>`;
const tag=a=>`<span class="tag t${a.topic}">${topics[a.topic]}</span>`;
function article(a){
 return `<article id="${a.id}">
  <div class="by">${tag(a)}<strong>${a.source}</strong><em></em>${a.date}${a.mode?'<em></em>'+a.mode:''}${mark(a.id,a.title)}</div>
  <h2><button class="headline" data-toggle="${a.id}" aria-expanded="false" aria-controls="note-${a.id}">${a.title}</button></h2>
  <p>${a.summary}</p>
  <div class="notes" id="note-${a.id}" hidden><p>${a.note}</p><strong>在项目里试试</strong><p>${a.tryIt}</p>
   <a href="${a.url}" ${ext} lang="en">${a.original} ${icon('up')}</a></div>
  <div class="actions"><button data-toggle="${a.id}" aria-expanded="false" aria-controls="note-${a.id}"><span>展开笔记</span>${icon('down')}</button><a ${ext} href="${a.url}">阅读原文 ${icon('up')}</a></div>
 </article>`;
}
const favorites=['Simon Willison','Anthropic Engineering','OpenAI Cookbook','Hacker News','GitHub Trending','Hamel Husain'].map(n=>directory.find(d=>d.name===n));
const monogram=d=>{
 const pos=favorites.indexOf(d);
 return `<span aria-hidden="true" class="avatar a${pos}">${['S','A╲','◎','Y','GH','H'][pos]||d.name.charAt(0).toUpperCase()}</span>`;
};
function exportLink(items){
 const count=items.filter(d=>d.feed).length;
 if(!count)return '';
 return `<a class="export" href="data:text/xml;charset=utf-8,${encodeURIComponent(opml(items))}" download="stackread.opml" title="将当前列表中可订阅的来源导入 RSS 阅读器">${icon('rss')} 导出 ${count} 个订阅源（OPML）</a>`;
}
function source(d){
 return `<section class="source">
 <div><small>${d.group}</small>${d.feed?`<a class="rss" title="打开订阅源" href="${d.feed}" ${ext}>${icon('rss')} RSS</a>`:''}${mark(d.url,d.name)}</div>
 <h2><a href="${d.url}" ${ext}>${d.name} ${icon('up')}</a></h2>
 <p>${d.about}</p>
 </section>`;
}
let promptIndex=0;
function practice(){
 return `<div class="aside-title">${icon('code')}动手试试
 <div class="pager"><button data-step="-1" aria-label="上一条提示词">${icon('left')}</button>${promptIndex+1} / ${prompts.length}<button data-step="1" aria-label="下一条提示词">${icon('right')}</button></div></div>
 <h3>${prompts[promptIndex][0]}</h3>
 <p id="prompt">${prompts[promptIndex][1]}</p>
 <button id="copy">${icon('copy')}复制提示词</button>`;
}
function sidebar(){
 return `<aside><section id="practice" aria-live="polite">${practice()}</section>
 <section class="rec"><div class="aside-title">${icon('rss')}推荐信息源<a href="#sources">全部 ${icon('arrow')}</a></div>
 ${favorites.map(d=>`<a href="${d.url}" ${ext}>${monogram(d)}${d.name}${icon('up')}</a>`).join('')}
 </section></aside>`;
}
const routes=[
 ['追踪模型进展','OpenAI Research','Google DeepMind','Hugging Face Papers','Sebastian Raschka'],
 ['学 AI 编程','Simon Willison','Addy Osmani','Hamel Husain','OpenAI Cookbook'],
 ['找实用 Skills','anthropics/skills','openai/skills','obra/superpowers','Agent Skills'],
 ['看项目复盘','Anthropic Engineering','Mitchell Hashimoto','Peter Steinberger','Hacker News'],
];
const visibleTopics=topics.map((_,i)=>i).filter(i=>articles.some(a=>a.topic===i));
let view, filter=0, route=-1;
function filters(labels){
 return `<div class="filters" role="group" aria-label="分类筛选">${labels.map((name,i)=>`<button data-filter="${i}" aria-pressed="${filter===i}">${name}</button>`).join('')}</div>`;
}
function render(){
 $('#count').textContent=saved.size||'';
 $('#hero').hidden=view!=='brief';
 document.querySelectorAll('nav a').forEach(el=>{
  if(el.hash==='#'+view) el.setAttribute('aria-current','page');
  else el.removeAttribute('aria-current');
 });
 const page=$('#page');
 if(view==='brief'){
  page.innerHTML=`<div class="layout"><section>${articles.length?filters(['全部',...topics.filter((_,i)=>articles.some(a=>a.topic===i))]):'<p class="empty">本期没有符合条件的新文章。可以从上方日期查看往期简报。</p>'}${articles.filter(a=>!filter||a.topic===visibleTopics[filter-1]).map(article).join('')}</section>${sidebar()}</div>`;
 }else if(view==='sources'){
  const list=route<0?directory.filter(d=>!filter||d.group===groups[filter-1]):
    routes[route].slice(1).map(name=>directory.find(d=>d.name===name));
  const shortcuts=routes.map(([label],i)=>`<button data-route="${i}" aria-pressed="${route===i}">${label} ${icon(route===i?'check':'arrow')}</button>`).join('');
  page.innerHTML=`<div class="page-title"><h1>信息源<span>.</span></h1>${exportLink(list)}</div><p class="sub">收录 ${directory.length} 个来源。按兴趣先看 4 个推荐，或按分类浏览全部。</p><div class="routes">${shortcuts}</div>${filters(['全部',...groups])}<div class="grid${route>=0?' shortlist':''}">${list.map(source).join('')}</div>`;
 }else{
  const reads=collection.filter(a=>saved.has(a.id));
  const sites=directory.filter(d=>saved.has(d.url));
  page.innerHTML=`<div class="page-title"><h1>我的收藏<span>.</span></h1>${exportLink(sites)}</div><p class="sub">已收藏 ${reads.length} 篇选读和 ${sites.length} 个信息源，保存在当前浏览器。</p>
   ${reads.length?'<div class="saved-list">'+reads.map(article).join('')+'</div>':''}
   ${sites.length?'<div class="grid">'+sites.map(source).join('')+'</div>':''}
   ${!sites.length&&!reads.length?`<section class="empty">${icon('mark')}<h2>还没有收藏</h2><p>点文章或信息源右上角的书签，留到这里慢慢读。</p><a href="#brief">浏览本期简报 ${icon('arrow')}</a></section>`:''}`;
 }
}
function navigate(){
 const dest=location.hash.slice(1);
 view=['sources','saved'].includes(dest)?dest:'brief';
 filter=0;route=-1;
 render();
 document.title='栈读 · '+({brief:'AI 工程简报',sources:'信息源',saved:'我的收藏'})[view];
 window.scrollTo(0,0);
}
window.addEventListener('hashchange',navigate);
navigate();
async function copy(){
 const text=prompts[promptIndex][1];
 try{await navigator.clipboard.writeText(text);}
 catch{
  const range=document.createRange();
  range.selectNodeContents($('#prompt'));
  const sel=getSelection();
  sel.removeAllRanges();sel.addRange(range);
  try{if(!document.execCommand('copy')) throw Error();}catch{return toast('已选中提示词，请手动复制');}
  sel.removeAllRanges();
 }
 toast('提示词已复制');
}
document.addEventListener('click',e=>{
 const anchor=e.target.closest('a');
 if(anchor&&anchor.hash==='#top'){e.preventDefault();window.scrollTo(0,0);}
 if(anchor&&anchor.hash==='#'+view){e.preventDefault();navigate();}
 const b=e.target.closest('button');
 if(!b)return;
 const {filter:f,toggle,save:key,step,jump}=b.dataset;
 if(b.dataset.route!==undefined){
  const n=Number(b.dataset.route);
  route=n===route?-1:n;
  filter=route===-1?0:-1;
  render();
  $('[data-route="'+n+'"]').focus({preventScroll:true});
 }
 if(f!==undefined){
  route=-1;
  filter=Number(f);
  render();
  const selected=$('[data-filter="'+f+'"]');
  selected.focus({preventScroll:true});
  selected.scrollIntoView({block:'nearest',inline:'nearest'});
 }
 if(toggle){
  const note=$('#note-'+toggle);
  note.hidden=!note.hidden;
  const node=$('#'+toggle);
  node.querySelectorAll('[data-toggle]').forEach(btn=>btn.setAttribute('aria-expanded',!note.hidden));
  node.querySelector('.actions span').textContent=note.hidden?'展开笔记':'收起笔记';
  if(note.hidden&&node.getBoundingClientRect().top<0)node.scrollIntoView({block:'start'});
 }
 if(key){
  if(saved.has(key))saved.delete(key);else saved.add(key);
  toast(saved.has(key)?'已加入我的收藏':'已取消收藏');
  save('saved',[...saved]);
  $('#count').textContent=saved.size||'';
  if(view==='saved')render();
  else{b.setAttribute('aria-pressed',saved.has(key));b.title=saved.has(key)?'取消收藏':'收藏';}
 }
 if(step){
  promptIndex=(promptIndex+Number(step)+prompts.length)%prompts.length;
  $('#practice').innerHTML=practice();
  $('[data-step="'+step+'"]').focus({preventScroll:true});
 }
 if(b.id==='copy')copy();
 if(jump){
  $('dialog').close();
  if(location.hash!=='#brief')history.pushState(null,'','#brief');
  navigate();
  const target=$('#'+jump);
  target.querySelector('.headline').click();
  target.querySelector('.headline').focus({preventScroll:true});
  target.scrollIntoView({block:'start'});
 }
});
const search=$('dialog'),input=$('#query');
function matches(){
 const keys=input.value.toLowerCase().trim().split(/\s+/);
 const test=str=>keys.every(k=>str.toLowerCase().includes(k));
 const reads=articles.filter(a=>test([topics[a.topic],a.title,a.source,a.original,a.summary,a.note,a.tryIt].join(' ')));
 const sites=directory.filter(d=>test([d.group,d.name,d.about,d.url].join(' ')));
 $('#results').innerHTML=(reads.length?`<small>本期简报 · ${reads.length}</small>`:'')+
 reads.map(a=>`<button data-jump="${a.id}">${tag(a)}${a.title}${icon('arrow')}</button>`).join('')+
 (sites.length?`<small>信息源 · ${sites.length}</small>`:'')+
 sites.map(d=>`<a href="${d.url}" ${ext}>${d.name} <small>${d.group}</small>${icon('up')}</a>`).join('')||
 '<p>没有匹配项，试试 Codex、测试或 Skills。</p>';
 $('#results').scrollTop=0;
}
$('#search').onclick=()=>{input.value='';matches();search.showModal();input.focus();};
input.oninput=matches;
input.onkeydown=e=>{
 if(!e.isComposing&&e.key==='Enter'){
  e.preventDefault();$('#results :is(button,a)')?.click();
 }
};
search.onclick=e=>{if(e.target===search)search.close();};
search.addEventListener('keydown',e=>{
 if(!['ArrowDown','ArrowUp'].includes(e.key)||e.isComposing)return;
 const options=[input,...document.querySelectorAll('#results :is(button,a)')];
 const n=options.indexOf(document.activeElement);
 if(n===-1)return;
 e.preventDefault();
 options[(n+(e.key==='ArrowUp'?-1:1)+options.length)%options.length].focus();
});
document.addEventListener('keydown',e=>{
 if(!search.open&&!e.isComposing&&!e.ctrlKey&&!e.metaKey&&e.key==='/'){
  e.preventDefault();$('#search').click();
 }
});
