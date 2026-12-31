import {defineCollection} from 'astro:content';
import {glob} from 'astro/loaders';
import {z} from 'astro/zod';

const preview = process.env.STACKREAD_PREVIEW;

const article = z.object({
  id: z.string().regex(/^r[0-9a-f]{20}$/),
  // collect.py validates links. Only enforce the scheme here: a stricter parser
  // would let one odd link stop the whole edition from being published.
  url: z.string().regex(/^https?:\/\//),
  source: z.string(),
  original: z.string(),
  topic: z.number().int().min(0).max(3),
  date: z.string(),
  title: z.string(),
  summary: z.string(),
  mode: z.string().optional(),
  // Only hand-edited articles have notes.
  note: z.string().optional(),
  tryIt: z.string().optional(),
  backfill: z.boolean().optional(),
});

export const collections = {
  issues: defineCollection({
    loader: glob({
      pattern: '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].json',
      base: preview ? `${preview}/issues` : '../issues',
    }),
    schema: z.object({
      date: z.iso.date(),
      active: z.number(),
      articles: z.array(article),
    }),
  }),
};
