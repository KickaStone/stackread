// sources.js is a plain script shared with the offline sample (build.mjs).
// Evaluate it at build time so that the directory has one source of truth.
import raw from '../../../sources.js?raw';

export interface Source {group: string; name: string; about: string; url: string; feed?: string}

const {groups, directory} = new Function(raw + '\nreturn {groups, directory};')() as
  {groups: string[]; directory: Source[]};
export {groups, directory};

const named = (name: string) => {
  const found = directory.find(d => d.name === name);
  if (!found) throw new Error('Unknown source ' + name);
  return found;
};

export const routes = [
  {name: '追踪模型进展', sources: ['OpenAI Research', 'Google DeepMind', 'Hugging Face Papers', 'Sebastian Raschka'].map(named)},
  {name: '学 AI 编程', sources: ['Simon Willison', 'Addy Osmani', 'Hamel Husain', 'OpenAI Cookbook'].map(named)},
  {name: '找实用 Skills', sources: ['anthropics/skills', 'openai/skills', 'obra/superpowers', 'Agent Skills'].map(named)},
  {name: '看项目复盘', sources: ['Anthropic Engineering', 'Mitchell Hashimoto', 'Peter Steinberger', 'Hacker News'].map(named)},
];
