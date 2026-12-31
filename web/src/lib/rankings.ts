import {z} from 'astro/zod';
import data from '../../../rankings.json';

const row = z.object({
  rank: z.number().int(), model: z.string(), effort: z.string(), org: z.string(), open: z.boolean(),
  score: z.number(), low: z.number(), high: z.number(), sample: z.number(),
  cost: z.number().nullable(), previous: z.number().int().nullable(),
});
const text = {
  agent: {name: 'Agent', path: undefined, sample: '会话', href: 'https://arena.ai/leaderboard/agent',
    about: '真实任务里的 Agent 表现，综合任务是否完成、是否听从指挥、命令执行和工具调用是否可靠等信号。'},
  webdev: {name: '网页开发', path: 'webdev', sample: '投票', href: 'https://arena.ai/leaderboard/code',
    about: '两个模型按同一要求做网页，由用户投票选出更好的一个。'},
  text: {name: '综合对话', path: 'text', sample: '投票', href: 'https://arena.ai/leaderboard/text',
    about: '两个模型匿名回答同一个问题，由用户投票。反映的是偏好，不等于答案正确。'},
  chinese: {name: '中文', path: 'chinese', sample: '投票', href: 'https://arena.ai/leaderboard/text',
    about: '综合对话榜中只看中文提问的部分，同样由用户投票。'},
};
const boards = z.array(z.object({
  slug: z.enum(['agent', 'webdev', 'text', 'chinese']),
  date: z.iso.date(), compared: z.iso.date().nullable(), rows: z.array(row).min(1),
})).min(1).parse(data);

export const rankings = boards.map(b => ({...b, ...text[b.slug]}));
export type Ranking = (typeof rankings)[number];

const orgs: Record<string, string> = {
  openai: 'OpenAI', xai: 'xAI', deepseek: 'DeepSeek', zai: 'Z.ai', minimax: 'MiniMax', nvidia: 'NVIDIA', ibm: 'IBM',
  alibaba: '阿里巴巴', moonshot: '月之暗面', tencent: '腾讯', bytedance: '字节跳动', baidu: '百度', xiaomi: '小米', stepfun: '阶跃星辰', meituan: '美团',
};
export const orgName = (org: string) => orgs[org] ?? org.replace(/(^|-)\w/g, s => s.replace('-', ' ').toUpperCase()).replace(/ Ai$/, ' AI');
