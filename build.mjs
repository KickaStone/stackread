import { readFileSync, writeFileSync } from 'node:fs';
const read = name => readFileSync(new URL(name,import.meta.url),'utf8');
const html = read('template.html')
  .replace('/*STYLE*/',()=>read('style.css'))
  .replace('<!--COVER-->',()=>read('cover.svg'))
  .replace('/*SCRIPT*/',()=>['sources.js','articles.js','sample-ui.js','app.js'].map(read).join('\n'));
writeFileSync(new URL('index.html',import.meta.url),html);
import {runInNewContext} from 'node:vm';
const subscriptions = runInNewContext(read('sources.js')+'\nopml(directory)');
writeFileSync(new URL('stackread.opml',import.meta.url),subscriptions);
