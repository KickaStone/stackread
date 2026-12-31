// Fetched on demand by search and the saved page. Never part of a page load.
import {getIssues} from '../lib/site';
import {directory} from '../lib/sources';

export async function GET() {
  const articles = new Map();
  for (const issue of await getIssues()) {
    for (const {id, title, url, source, original, summary, topic} of issue.articles) {
      if (!articles.has(id)) articles.set(id, {id, issue: issue.date, title, url, source, original, summary, topic});
    }
  }
  return Response.json({articles: [...articles.values()], sources: directory});
}
