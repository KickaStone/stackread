import {defineConfig} from 'astro/config';

// CI passes the Pages URL. scripts/site.py writes the feed files to publicDir.
const url = new URL(process.env.SITE_URL || 'https://kickastone.github.io/stackread/');
const preview = process.env.STACKREAD_PREVIEW;

export default defineConfig({
  site: url.origin,
  base: url.pathname.replace(/\/$/, '') || '/',
  trailingSlash: 'always',
  publicDir: preview ? `${preview}/public` : './public',
  outDir: preview ? `${preview}/site` : '../dist',
  // sources.js and issues/ live one level up, shared with the Python pipeline.
  vite: {server: {fs: {allow: ['..']}}},
});
