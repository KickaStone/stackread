import {getCollection, type CollectionEntry} from 'astro:content';

export type Issue = CollectionEntry<'issues'>['data'];
export type Article = Issue['articles'][number];

// Same order as TOPICS in scripts/daily.py.
export const topics = [
  {slug: 'methods', name: '工程方法'},
  {slug: 'projects', name: '项目实战'},
  {slug: 'tools', name: 'Skills 与工具'},
  {slug: 'research', name: '研究观察'},
];

const root = import.meta.env.BASE_URL.replace(/\/?$/, '/');
export const link = (path = '') => root + path;
export const issueLink = (date: string) => link(`issues/${date}/`);

/** Newest first. */
export async function getIssues(): Promise<Issue[]> {
  const entries = await getCollection('issues');
  return entries.map(e => e.data).sort((a, b) => b.date.localeCompare(a.date));
}

export const monthDay = (date: string) => date.slice(5).split('-').map(Number).join('/');

export function longDate(date: string) {
  const [, month, day] = date.split('-').map(Number);
  const weekday = '日一二三四五六'[new Date(date + 'T00:00:00Z').getUTCDay()];
  return {day: `${month}月${day}日`, weekday: `星期${weekday}`};
}

export const minutes = (issue: Issue) => Math.ceil(issue.articles.length * 0.8);
