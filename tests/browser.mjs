import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const browser=await chromium.launch();
const url=process.argv[2]||new URL('../dist/index.html',import.meta.url).href;
try{
 const page=await browser.newPage();
 const errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto(url);
 await page.waitForSelector('#edition');
 const day=await page.locator('#edition').inputValue();
 const count=await page.locator('article').count();
 for(const width of [320,360,390,440,640,768,872,1024,1280,1440]){
  await page.setViewportSize({width,height:800});
  for(const mode of ['light','dark']){
   await page.click('#theme');
   assert.equal(await page.evaluate(()=>document.body.scrollWidth-innerWidth),0);
  }
 }
 if(count){
  await page.locator('.headline').first().click();
  assert.equal(await page.locator('.notes:visible').count(),1);
  await page.locator('.mark').first().click();
  await page.reload();
  await page.locator('nav [href="#saved"]').click();
  await page.waitForSelector('.saved-list');
  assert.equal(await page.locator('article').count(),1);
  await page.goto(url+'?date='+day);
  assert.equal(await page.locator('article').count(),count);
  for(const button of await page.locator('.filters button').all()){
   await button.click();
   assert.ok(await page.locator('article').count());
  }
 }
 assert.deepEqual(errors,[]);
 console.log('UI OK',day,count);
}finally{await browser.close()}
