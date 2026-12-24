// Fixed offline issue. The daily build supplies its own article and brief views.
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
function brief(list){
 const controls=articles.length?filters(['全部',...visibleTopics.map(i=>topics[i])]):
  '<p class="empty">本期没有符合条件的新文章。可以从上方日期查看往期简报。</p>';
 return `<div class="layout"><section>${controls}${list.map(article).join('')}</section>${sidebar()}</div>`;
}
