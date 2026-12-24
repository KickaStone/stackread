import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {chromium} from 'playwright';
import './build.mjs';
const browser=await chromium.launch();
const file=new URL('index.html',import.meta.url).href;
const errors=[];
try{
 const page=await browser.newPage({colorScheme:'light'});
 page.setDefaultTimeout(3000);
 page.on('pageerror',error=>errors.push(error.message));
 page.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('Unexpected external request '+req.url());});
 const count=async (selector,n)=>assert.equal(await page.locator(selector).count(),n,selector);
 const click=async sel=>{await page.locator(sel).first().click();if(sel.startsWith('nav '))await page.waitForSelector(sel+'[aria-current]');};
 const checkOverflow=async()=>assert.equal(await page.evaluate(()=>document.body.scrollWidth-innerWidth),0,page.url());
 const readOpml=()=>page.locator('.export').evaluate(a=>{
   const xml=decodeURIComponent(a.href.split(',')[1]);
   const doc=new DOMParser().parseFromString(xml,'text/xml');
   return {xml,count:doc.querySelectorAll('outline[xmlUrl^="https"]').length};
 });
 for(const width of [320,360,390,430,500,650,661,768,870,871,1024,1160,1440]){
  await page.setViewportSize({width,height:840});
  await page.goto(file);
  for(const theme of ['light','dark']){
   if(theme==='dark')await click('#theme');
   assert.equal(await page.evaluate(()=>document.documentElement.classList.contains('dark')),theme==='dark');
   await checkOverflow();
   await count('article',8);
   for(const b of await page.locator('.headline').all()) await b.evaluate(btn=>btn.click());
   await count('.notes:visible',8);
   await checkOverflow();
   await click('nav a[href="#sources"]');
   await count('.source',49);
   await checkOverflow();
   await click('nav a[href="#saved"]');
   await count('.empty',1);
   await checkOverflow();
   await click('nav a[href="#brief"]');
  }
  await click('#theme');
 }
 console.log('13 widths × 2 themes, all pages and expanded notes passed');
 for(const width of [390,1440]){
  await page.setViewportSize({width,height:880});
  await page.goto(file);
  for(const i of [1,2,3,4,0]){
   await click('[data-filter="'+i+'"]');
   await count('article',i?2:8);
  }
  await click('#map .headline');
  await count('#note-map:visible',1);
  await click('#map .actions button');
  await count('#note-map:visible',0);
  await click('#map .mark');
  await click('[data-step="-1"]');
  assert.match(await page.locator('#practice h3').innerText(),/交接/);
  await click('[data-step="1"]');
  await click('#copy');
  await page.getByText('提示词已复制').waitFor();
  await click('nav a[href="#sources"]');
  const {count:n,xml}=await readOpml();
  assert.equal(n,23);
  assert.equal(xml,readFileSync(new URL('stackread.opml',import.meta.url),'utf8'));
  const [download]=await Promise.all([page.waitForEvent('download'),click('.export')]);
  assert.equal(readFileSync(await download.path(),'utf8'),xml);
  await count('.rss',23);
  for(let i=0;i<4;i++){
   await click('[data-route="'+i+'"]');
   await count('.source',4);
   await checkOverflow();
  }
  for(const [i,n] of [49,16,10,7,9,7].entries()){
   await click('[data-filter="'+i+'"]');
   await count('.source',n);
  }
  await click('[data-filter="0"]');
  await click('.source .mark');
  await click('#theme');
  await page.reload();
  assert.equal(await page.locator('#count').textContent(),'2');
  await count('html.dark',1);
  await click('nav a[href="#saved"]');
  await count('.source',1);await count('article',1);
  assert.equal((await readOpml()).count,1);
  await click('.mark');await click('.mark');
  await count('.empty',1);
  await page.keyboard.press('/');
  await page.fill('#query','<img src=x>');
  await count('#results img',0);
  await count('#results p',1);
  await page.fill('#query','Hamel');
  await count('#results a',1);
  await page.fill('#query','Rust GCC');
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Enter');
  await count('#note-compiler:visible',1);
  await page.goBack();
  await count('.empty',1);
  await click('#theme');
  await click('#search');
  await page.keyboard.press('Escape');
  await count('dialog:visible',0);
  console.log(width,'interactions and OPML passed');
 }
 assert.deepEqual(errors,[]);
}finally{
 await browser.close();
}
