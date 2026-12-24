import {chromium} from 'playwright';
import {fileURLToPath} from 'node:url';
const browser=await chromium.launch();
try{
 const page=await browser.newPage({colorScheme:'light'});
 for(const [width,height,name,hash] of [
  [1440,1000,'preview','brief'],[390,844,'mobile','brief'],[1160,820,'sources','sources']
 ]){
  await page.setViewportSize({width,height});
  await page.goto(new URL('index.html#'+hash,import.meta.url).href);
  await page.waitForSelector('nav a[aria-current][href="#'+hash+'"]');
  await page.screenshot({path:fileURLToPath(new URL(name+'.png',import.meta.url))});
 }
}finally{await browser.close();}
