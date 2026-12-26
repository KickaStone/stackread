import {chromium,firefox,webkit} from 'playwright';
import assert from 'node:assert/strict';

const engine=process.env.BROWSER||'chromium';
const browser=await ({chromium,firefox,webkit})[engine].launch();
const url=new URL(process.argv[2]||'../dist/index.html',import.meta.url);
try{
 const page=await browser.newPage({colorScheme:'light',reducedMotion:'reduce',locale:'zh-CN'});
 page.setDefaultTimeout(8000);
 const errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 const count=async(selector,n)=>assert.equal(await page.locator(selector).count(),n,selector);
 const click=selector=>page.locator(selector).first().click();
 const visit=async name=>{
  await click('nav [href="#'+name+'"]');
  await page.waitForSelector('nav [href="#'+name+'"][aria-current]');
 };
 await page.goto(url.href);
 await page.waitForSelector('#edition');
 const day=await page.locator('#edition').inputValue();
 const total=await page.locator('article').count();
 const ids=await page.locator('article').evaluateAll(nodes=>nodes.map(a=>a.id));
 await count('link[rel=alternate][href="feed.xml"],.intro a[href="feed.xml"]',2);
 await count('.cover',0);
 await count('.stories article > h2:first-child ~ .story-foot + .notes[hidden]',total);
 const linksOnly=await page.locator('.stories article .mode').filter({hasText:'仅标题'}).count();
 await count('.stories article > h2:first-child + p + .story-foot',total-linksOnly);
 await count('.story-foot .actions .mark',total);
 await count('.story-foot .actions a[target="_blank"]',total);
 if(!total)await count('.stories .empty',1);

 for(const width of [320,360,390,440,480,481,660,661,768,939,940,1024,1280,1440]){
  await page.setViewportSize({width,height:width<660?844:900});
  for(const dark of [false,true]){
   if(await page.evaluate(()=>document.documentElement.classList.contains('dark'))!==dark)await click('#theme');
   const problems=await page.evaluate(()=>{
    const errors=[];
    const badge=document.querySelector('#count');
    const previous=badge.textContent;
    badge.textContent='123';
    const count=badge.getBoundingClientRect();
    const search=document.querySelector('#search').getBoundingClientRect();
    if(count.right>search.left&&count.bottom>search.top&&count.top<search.bottom)errors.push('bookmark count overlaps search');
    badge.textContent=previous;
    if(document.documentElement.scrollWidth>innerWidth)errors.push('horizontal overflow');
    const title=document.querySelector('.headline');
    if(title&&title.getBoundingClientRect().top>innerHeight/3)errors.push('late first headline');
    for(const el of document.querySelectorAll('.headline,article>p,.actions a,.actions button,#edition,.filters button')){
     const r=el.getBoundingClientRect();
     if(r.width<=0||r.left<-.5||r.right>innerWidth+.5)errors.push(el.outerHTML.slice(0,80));
     if(el.matches('article>p')&&el.scrollHeight>el.clientHeight+1)errors.push('clipped summary');
     if(innerWidth<=660&&el.matches('.actions>*')&&r.height<44)errors.push('small tap target');
    }
    return errors;
   });
   assert.deepEqual(problems,[],engine+' '+width+' '+dark+' '+problems.join(', '));
  }
 }
 await click('#theme');
 if(total){
  const button=page.locator('.actions [data-toggle]').first();
  await button.focus();
  const y=(await button.boundingBox()).y;
  await page.keyboard.press('Enter');
  await count('.notes:visible',1);
  assert.equal((await button.boundingBox()).y,y);
  await click('.headline');
  await count('.notes:visible',0);
  await click('.mark');
  await page.reload();
  await count('.mark[aria-pressed=true]',1);
  await visit('saved');
  await count('.saved-list article',1);
  assert.equal(await page.locator('article').getAttribute('id'),ids[0]);
  await page.keyboard.press('/');
  await page.waitForSelector('dialog[open]');
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Enter');
  await count('#note-'+ids[0]+':visible',1);
  const dated=new URL(url);
  dated.searchParams.set('date',day);
  dated.hash='';
  await page.goto(dated.href);
  assert.equal(await page.locator('#edition').inputValue(),day);
  assert.deepEqual(await page.locator('article').evaluateAll(nodes=>nodes.map(a=>a.id)),ids);
  for(const b of await page.locator('.filters button').all()){
   const expected=Number(await b.locator('.amount').textContent());
   await b.click();
   assert.ok(expected>0);
   await count('article',expected);
  }
  await click('.to-practice');
  assert.ok(await page.locator('#practice').evaluate(el=>el.contains(document.activeElement)));
 }
 // Leave the bookmarked article in place when selecting a different date.
 const days=await page.locator('#edition option').evaluateAll(options=>options.map(o=>o.value));
 if(days.length>1){
  for(const date of [days.find(d=>d!==day),day]){
   await Promise.all([
    page.waitForURL(next=>next.searchParams.get('date')===date),
    page.selectOption('#edition',date)
   ]);
   assert.equal(await page.locator('#edition').inputValue(),date);
   await visit('saved');
   await count('.saved-list article',total?1:0);
   if(total)await count('#'+ids[0],1);
   await visit('brief');
  }
 }
 const prompt=await page.locator('#prompt').textContent();
 await click('[data-step="1"]');
 assert.notEqual(await page.locator('#prompt').textContent(),prompt);
 await visit('sources');
 await count('.source',49);
 await count('.source .rss',23);
 const feeds=await page.locator('.export').evaluate(link=>{
  const xml=decodeURIComponent(link.href.split(',')[1]);
  return new DOMParser().parseFromString(xml,'text/xml').querySelectorAll('outline[xmlUrl]').length;
 });
 assert.equal(feeds,23);
 await click('.source .mark');
 await visit('saved');
 await count('.source',1);
 await count('article',total?1:0);
 await click('.source .mark');
 if(total)await click('article .mark');
 await count('.empty',1);
 assert.deepEqual(errors,[]);
 console.log(engine,'daily UI OK',day,total);
}finally{await browser.close()}
