interface Article {id: string; issue: string; title: string; url: string; source: string; original: string; summary: string; topic: number}
interface Source {group: string; name: string; about: string; url: string; feed?: string}
interface Index {articles: Article[]; sources: Source[]}

const root = document.documentElement;
const base = root.dataset.root!;
const $ = <T extends HTMLElement>(s: string) => document.querySelector<T>(s)!;

let timer = 0;
function toast(text: string) {
  $('#toast').textContent = text;
  clearTimeout(timer);
  timer = window.setTimeout(() => ($('#toast').textContent = ''), 2400);
}

function store(key: string, value: unknown) {
  try { localStorage.setItem('stackread:' + key, JSON.stringify(value)); return true; }
  catch { toast('浏览器限制了存储，这次改动不会保留'); return false; }
}

// All text goes through textContent, never through innerHTML.
function h(tag: string, attrs: Record<string, string> = {}, ...children: (Node | string)[]) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  el.append(...children);
  return el;
}
function icon(name: string) {
  const ns = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('class', 'icon');
  svg.setAttribute('aria-hidden', 'true');
  const use = document.createElementNS(ns, 'use');
  use.setAttribute('href', '#i-' + name);
  svg.append(use);
  return svg;
}
const out = {target: '_blank', rel: 'noopener noreferrer'};
const articleLink = (a: Article) => `${base}issues/${a.issue}/#${a.id}`;

let index: Promise<Index> | undefined;
function load() {
  index ??= fetch(base + 'search.json').then(r => {
    if (!r.ok) throw new Error(String(r.status));
    return r.json();
  });
  index.catch(() => (index = undefined)); // Allow a retry.
  return index;
}

/* Theme */
$('#theme').onclick = () => {
  const dark = !(root.classList.contains('dark') ||
    (!root.classList.contains('light') && matchMedia('(prefers-color-scheme:dark)').matches));
  root.classList.toggle('dark', dark);
  root.classList.toggle('light', !dark);
  store('dark', dark);
};

/* Bookmarks: article ids and source URLs in one list, as before. */
let saved = new Set<string>();
function readSaved() {
  try { saved = new Set(JSON.parse(localStorage.getItem('stackread:saved') ?? '[]')); } catch {}
}
function paint() {
  $('#count').textContent = saved.size ? String(saved.size) : '';
  for (const b of document.querySelectorAll<HTMLElement>('[data-save]')) {
    b.setAttribute('aria-pressed', String(saved.has(b.dataset.save!)));
  }
}
function saveButton(key: string, name: string) {
  return h('button', {type: 'button', class: 'save', 'data-save': key, 'aria-pressed': String(saved.has(key)), 'aria-label': '收藏 ' + name}, icon('mark'));
}

function opml(items: Source[]) {
  const doc = document.implementation.createDocument(null, 'opml');
  const add = (parent: Element, tag: string, attrs: Record<string, string> = {}, text = '') => {
    const el = doc.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
    if (text) el.textContent = text;
    parent.append(el);
    return el;
  };
  doc.documentElement.setAttribute('version', '2.0');
  add(add(doc.documentElement, 'head'), 'title', {}, '栈读 · AI 工程信息源');
  const body = add(doc.documentElement, 'body');
  for (const d of items) add(body, 'outline', {type: 'rss', text: d.name, title: d.name, xmlUrl: d.feed!, htmlUrl: d.url});
  return '<?xml version="1.0" encoding="UTF-8"?>\n' + new XMLSerializer().serializeToString(doc);
}

async function showSaved(box: HTMLElement) {
  if (!saved.size) return box.replaceChildren($<HTMLTemplateElement>('#nothing').content.cloneNode(true));
  let data: Index;
  try { data = await load(); }
  catch {
    const retry = h('button', {type: 'button', class: 'copy'}, '重新读取');
    retry.onclick = () => showSaved(box);
    return box.replaceChildren(h('p', {class: 'empty'}, '收藏还在，但文章信息没能加载。请检查网络。', retry));
  }
  const articles = data.articles.filter(a => saved.has(a.id));
  const sources = data.sources.filter(s => saved.has(s.url));
  const parts: Node[] = [];
  if (articles.length) {
    parts.push(h('section', {class: 'group'}, h('h2', {}, '文章'), h('ul', {}, ...articles.map(a =>
      h('li', {class: `source t${a.topic}`},
        h('div', {}, h('h3', {}, h('a', {href: articleLink(a)}, a.title)), h('p', {}, `${a.source}，${a.issue} 简报`)),
        h('a', {class: 'feed', href: a.url, 'aria-label': '阅读原文 ' + a.title, title: '阅读原文', ...out}, icon('out')),
        saveButton(a.id, a.title))))));
  }
  if (sources.length) {
    const feeds = sources.filter(s => s.feed);
    const section = h('section', {class: 'group'}, h('h2', {}, '信息源'), h('ul', {}, ...sources.map(s =>
      h('li', {class: 'source'},
        h('div', {}, h('h3', {}, h('a', {href: s.url, ...out}, s.name)), h('p', {}, s.about)),
        saveButton(s.url, s.name)))));
    if (feeds.length) {
      const href = 'data:text/xml;charset=utf-8,' + encodeURIComponent(opml(feeds));
      section.append(h('p', {class: 'export'}, h('a', {href, download: 'stackread.opml'}, `导出其中 ${feeds.length} 个订阅源（OPML）`)));
    }
    parts.push(section);
  }
  box.replaceChildren(...(parts.length ? parts : [$<HTMLTemplateElement>('#nothing').content.cloneNode(true)]));
}

/* Search */
const finder = $<HTMLDialogElement>('#finder');
const query = $<HTMLInputElement>('#query');
const results = $('#results');
async function find() {
  const value = query.value.toLowerCase().trim();
  if (!value) return results.replaceChildren(h('p', {}, '输入关键词，比如 Codex、评估或 MCP。'));
  let data: Index;
  try { data = await load(); }
  catch { return results.replaceChildren(h('p', {}, '搜索数据没能加载。请检查网络后再输入一次。')); }
  if (value !== query.value.toLowerCase().trim()) return; // A newer query is on its way.
  const keys = value.split(/\s+/);
  const has = (...text: string[]) => { const all = text.join(' ').toLowerCase(); return keys.every(k => all.includes(k)); };
  const articles = data.articles.filter(a => has(a.title, a.original, a.source, a.summary));
  const sources = data.sources.filter(s => has(s.name, s.about, s.group, s.url));
  const shown = articles.slice(0, 40);
  const rows: Node[] = [];
  if (shown.length) {
    rows.push(h('h3', {}, articles.length > 40 ? `文章，最近 40 篇，共 ${articles.length} 篇` : `文章 ${articles.length}`));
    rows.push(...shown.map(a => h('a', {href: articleLink(a), class: `t${a.topic}`}, h('span', {}, a.title), h('small', {}, a.issue))));
  }
  if (sources.length) {
    rows.push(h('h3', {}, `信息源 ${sources.length}`));
    rows.push(...sources.map(s => h('a', {href: s.url, ...out}, h('span', {}, s.name), h('small', {}, s.group))));
  }
  results.replaceChildren(...(rows.length ? rows : [h('p', {}, '没有找到。换个更短的词试试。')]));
  results.scrollTop = 0;
}
function openFinder() { query.value = ''; find(); finder.showModal(); query.focus(); load().catch(() => {}); }
$('#search').onclick = openFinder;
query.oninput = find;
finder.onclick = e => {
  // A result on this same page only changes the hash, so close by hand.
  if (e.target === finder || (e.target as HTMLElement).closest('#results a')) finder.close();
};
finder.onkeydown = e => {
  if (e.isComposing) return;
  const links = [...results.querySelectorAll<HTMLElement>('a')];
  if (e.key === 'Enter' && e.target === query) { e.preventDefault(); links[0]?.click(); }
  if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
  const stops = [query, ...links];
  const at = stops.indexOf(document.activeElement as HTMLElement);
  if (at < 0) return;
  e.preventDefault();
  stops[(at + (e.key === 'ArrowUp' ? -1 : 1) + stops.length) % stops.length].focus();
};
document.addEventListener('keydown', e => {
  if (e.key !== '/' || finder.open || e.isComposing || e.ctrlKey || e.metaKey || e.altKey) return;
  e.preventDefault();
  openFinder();
});

/* Copy and save */
document.addEventListener('click', async e => {
  const button = (e.target as HTMLElement).closest<HTMLElement>('button');
  const key = button?.dataset.save, text = button?.dataset.copy;
  if (key) {
    readSaved(); // Another tab may have changed it.
    if (!saved.delete(key)) saved.add(key);
    const kept = store('saved', [...saved]);
    paint();
    if (kept) toast(saved.has(key) ? '已收藏' : '已取消收藏');
  }
  if (text) {
    try { await navigator.clipboard.writeText(text); toast('已复制提示词'); }
    catch { toast('没能复制，请手动选中文字'); }
  }
});

const box = document.querySelector<HTMLElement>('#saved');
function refresh() { readSaved(); paint(); if (box) showSaved(box); }
refresh();
window.addEventListener('storage', e => { if (e.key === 'stackread:saved') refresh(); });
window.addEventListener('pageshow', e => { if (e.persisted) refresh(); });

// On a phone the piles scroll sideways. Start at the edition being read.
const now = document.querySelector<HTMLElement>('.skyline [aria-current]');
if (now) {
  const list = now.closest('ol')!;
  list.scrollLeft = now.offsetLeft - list.clientWidth + now.offsetWidth * 2;
}
