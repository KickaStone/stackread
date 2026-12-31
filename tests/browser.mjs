// node tests/browser.mjs [site URL]. Start `npm --prefix web run preview` first for the default.
import {chromium,firefox,webkit} from 'playwright';
import assert from 'node:assert/strict';

const engine=process.env.BROWSER||'chromium';
const site=new URL(process.argv[2]||'http://localhost:4321/stackread/');
const browser=await ({chromium,firefox,webkit})[engine].launch();
const errors=[];
try{
 const context=await browser.newContext({colorScheme:'light',reducedMotion:'reduce',locale:'zh-CN'});
 const page=await context.newPage();
 page.setDefaultTimeout(8000);
 page.on('pageerror',e=>errors.push(e.message));
 page.on('request',r=>{if(/^http/.test(r.url())&&new URL(r.url()).origin!==site.origin)errors.push('External request '+r.url());});
 const go=(path='')=>page.goto(new URL(path,site).href);
 const count=async(selector,n)=>assert.equal(await page.locator(selector).count(),n,selector);
 const attr=(selector,name)=>page.locator(selector).first().getAttribute(name);

 const latest=await (await context.request.get(new URL('latest.json',site).href)).json();
 const index=await (await context.request.get(new URL('search.json',site).href)).json();
 await go();
 assert.equal(await attr('h1 time','datetime'),latest.date);
 assert.deepEqual(await page.locator('.story').evaluateAll(n=>n.map(a=>a.id)),latest.articles.map(a=>a.id));
 await count('.skyline [aria-current=page]',1);
 for(const file of ['feed.xml','stackread.opml'])assert.ok((await context.request.get(new URL(file,site).href)).ok(),file);

 // Every page type, at every layout width, in both themes.
 const days=[...new Set(index.articles.map(a=>a.issue))];
 const paths=['','archive/','ranking/','ranking/chinese/','sources/','saved/','topics/tools/','issues/'+days.at(-1)+'/'];
 for(const scheme of ['light','dark']){
  await page.emulateMedia({colorScheme:scheme});
  for(const path of paths){
   await go(path);
   for(const width of [320,390,480,720,721,960,961,1280]){
    await page.setViewportSize({width,height:900});
    const problems=await page.evaluate(()=>{
     const found=[];
     if(document.documentElement.scrollWidth>innerWidth)found.push('horizontal overflow');
     for(const el of document.querySelectorAll('main :is(button,h1,h2,h3,p),.bar a,.bar button')){
      const r=el.getBoundingClientRect();
      if(r.width&&(r.left<-.5||r.right>innerWidth+.5))found.push(el.outerHTML.slice(0,80));
     }
     return found;
    });
    assert.deepEqual(problems,[],[engine,scheme,path,width].join(' '));
   }
  }
 }
 await page.emulateMedia({colorScheme:'light'});

 // Links that are already in Telegram, RSS readers and bookmarks.
 const oldest=days.at(-1);
 await go('?date='+oldest);
 await page.waitForURL(new URL('issues/'+oldest+'/',site).href);
 await go('#sources');
 await page.waitForURL(new URL('sources/',site).href);

 // The theme and bookmarks written by the previous site carry over.
 const story=index.articles.find(a=>a.issue===oldest);
 await go();
 await page.evaluate(id=>{
  localStorage.setItem('stackread:dark','true');
  localStorage.setItem('stackread:saved',JSON.stringify([id,'https://simonwillison.net/']));
 },story.id);
 await go('saved/');
 await page.waitForSelector('#saved .source');
 await count('html.dark',1);
 await count('#saved .source',2);
 assert.equal(await page.locator('#count').textContent(),'2');
 assert.ok(decodeURIComponent(await attr('.export a','href')).includes('xmlUrl="https://simonwillison.net/atom/everything/"'));
 await page.click('#theme');
 await count('html.light',1);
 await page.reload();
 await count('html.light',1);
 for(const b of await page.locator('#saved .save').all())await b.click();
 await page.reload();
 await page.waitForSelector('#saved .empty a');

 // Reading and saving.
 await go('issues/'+oldest+'/');
 await page.click('.story summary');
 assert.ok(await page.locator('.story dl').first().isVisible());
 await page.click('.story .save');
 assert.equal(await attr('.story .save','aria-pressed'),'true');
 await page.reload();
 assert.equal(await attr('.story .save','aria-pressed'),'true');
 await page.click('.story .save');
 await page.evaluate(()=>{Storage.prototype.setItem=()=>{throw new Error('blocked');};});
 await page.click('.story .save');
 assert.match(await page.locator('#toast').textContent(),/不会保留/);

 // Search reaches back issues by keyboard, and treats input as text.
 await go();
 await page.keyboard.press('/');
 await page.fill('#query','<img src=x>');
 await page.waitForSelector('#results p');
 await count('#results img',0);
 await page.fill('#query',story.title);
 await page.waitForSelector('#results a');
 await page.keyboard.press('ArrowDown');
 await page.keyboard.press('Enter');
 await page.waitForURL(new URL('issues/'+oldest+'/#'+story.id,site).href);

 await go('ranking/');
 await count('.boards a',4);
 assert.ok(await page.locator('.ranking tbody tr').count()>=10);
 await page.click('.boards a:nth-child(2)');
 await page.waitForURL(new URL('ranking/webdev/',site).href);

 await go('sources/');
 await count('.group .source',index.sources.length);
 await count('.group .feed',index.sources.filter(s=>s.feed).length);

 const plain=await (await browser.newContext({javaScriptEnabled:false})).newPage();
 await plain.goto(site.href);
 assert.equal(await plain.locator('.story').count(),latest.articles.length);
 assert.equal(await plain.locator('.save:visible').count(),0);
 assert.deepEqual(errors,[]);
 console.log(engine,'site OK',latest.date,latest.articles.length);
}finally{await browser.close();}
