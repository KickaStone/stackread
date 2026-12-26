// Keep short Chinese clauses and product names together when they fit.
// Article strings have already been HTML-escaped by scripts/site.py.
function headline(title){
 const phrases=title.split(/(?<=[，：])/u);
 if(phrases.length===2 && phrases.every(p=>p.length<=16)){
  return phrases.map(p=>`<span class="phrase">${p}</span>`).join('');
 }
 return title.replace(/\b[A-Z][a-zA-Z0-9]{1,11} [A-Z][a-zA-Z0-9]{1,11}\b/gu,'<span class="phrase">$&</span>');
}

function article(a){
 const disclosure=`data-toggle="${a.id}" aria-expanded="false" aria-controls="note-${a.id}"`;
 const lang=/[\u4e00-\u9fff]/u.test(a.original)?'zh-CN':'en';
 const original=`<a href="${a.url}" ${ext} lang="${lang}">${a.original} ${icon('up')}</a>`;
 const repeatsTitle=a.note==='原文标题 · '+a.original;
 return `<article id="${a.id}">
  <h2><button class="headline" id="title-${a.id}" ${disclosure}>${headline(a.title)}</button></h2>
  ${a.summary?`<p>${a.summary}</p>`:''}
  <div class="story-foot">
   <div class="by">${tag(a)}<strong translate="no">${a.source}</strong><span class="published">${a.date}</span></div>
   ${a.mode?`<span class="mode">${a.backfill?'近期补读':a.mode}</span>`:''}
   <div class="actions">
    <button ${disclosure} aria-describedby="title-${a.id}"><span>展开笔记</span>${icon('down')}</button>
    <a href="${a.url}" ${ext} aria-label="阅读原文，${a.title}，在新标签页打开">阅读原文 ${icon('up')}</a>
    ${mark(a.id,a.title)}
   </div>
  </div>
  <div class="notes" id="note-${a.id}" hidden>
   <p>${repeatsTitle?'原文标题 · '+original:a.note}</p>
   <strong>在项目里试试</strong><p>${a.tryIt}</p>
   ${repeatsTitle?'':original}
  </div>
 </article>`;
}

function brief(list){
 if(!articles.length){
  const hint=editions.length>1?'可通过日期菜单查看其他简报。':'请下期再来看看。';
  return `<div class="stories" tabindex="-1">
    <section class="empty"><h2>本期没有符合条件的新文章</h2><p>${hint}</p></section>
   </div>${sidebar()}`;
 }
 const shortcut=`<a class="to-practice" href="#practice">${icon('code')}动手试试</a>`;
 const labels=['全部',...visibleTopics.map(i=>topics[i])].map((name,i)=>{
  const count=i?articles.filter(a=>a.topic===visibleTopics[i-1]).length:articles.length;
  return `${name}<span class="amount">${count}</span>`;
 });
 return `${filters(labels,shortcut)}
  <div class="stories" tabindex="-1">${list.map(article).join('')}</div>${sidebar()}`;
}
