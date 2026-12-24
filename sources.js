const catalog = {
  '开发者': [
    ["Simon Willison", "实测编程 Agent、工具调用与模型行为", "https://simonwillison.net/", "https://simonwillison.net/atom/everything/"],
    ["Addy Osmani", "大型代码库里的 AI 编程与代码质量", "https://addyosmani.com/blog/", "https://addyosmani.com/rss.xml"],
    ["Hamel Husain", "从失败样本出发设计 LLM 评估", "https://hamel.dev/", "https://hamel.dev/index.xml"],
    ["swyx", "AI 工程师的工具链和行业变化", "https://swyx.io/", "https://swyx.io/rss.xml"],
    ["Peter Steinberger", "个人 Agent 的开发与日常使用", "https://steipete.me/", "https://steipete.me/rss.xml"],
    ["Boris Cherny", "Claude Code 工作流与使用技巧 · X", "https://x.com/bcherny"],
    ["Geoffrey Huntley", "自主编程循环与长任务实践", "https://ghuntley.com/", "https://ghuntley.com/rss/"],
    ["Armin Ronacher", "编程工具、AI 协作与软件架构", "https://lucumr.pocoo.org/", "https://lucumr.pocoo.org/feed.atom"],
    ["Mitchell Hashimoto", "在真实软件项目中引入编程助手", "https://mitchellh.com/", "https://mitchellh.com/feed.xml"],
    ["Andrej Karpathy", "神经网络和语言模型原理", "https://karpathy.github.io/", "https://karpathy.github.io/feed.xml"],
    ["Sebastian Raschka", "模型架构与训练论文解读 · Ahead of AI", "https://magazine.sebastianraschka.com/", "https://magazine.sebastianraschka.com/feed"],
    ["Chip Huyen", "AI 系统设计、推理与生产部署", "https://huyenchip.com/", "https://huyenchip.com/feed.xml"],
    ["Lilian Weng", "Agent、强化学习与研究综述", "https://lilianweng.github.io/", "https://lilianweng.github.io/index.xml"],
    ["Eugene Yan", "推荐系统、LLM 应用与评估", "https://eugeneyan.com/", "https://eugeneyan.com/rss/"],
    ["Nathan Lambert", "开源模型、后训练与强化学习 · Interconnects", "https://www.interconnects.ai/", "https://www.interconnects.ai/feed"],
    ["Ethan Mollick", "人机协作与生产力实验 · One Useful Thing", "https://www.oneusefulthing.org/", "https://www.oneusefulthing.org/feed"],
  ],
  '技术社区': [
    ["Hacker News", "新项目讨论、实测反馈和反例", "https://news.ycombinator.com/", "https://news.ycombinator.com/rss"],
    ["r/ClaudeAI", "Claude Code 与 Skills 工作流", "https://www.reddit.com/r/ClaudeAI/"],
    ["r/codex", "Codex 使用经验与问题讨论", "https://www.reddit.com/r/codex/"],
    ["r/LocalLLaMA", "本地推理、开源权重和硬件选择", "https://www.reddit.com/r/LocalLLaMA/"],
    ["r/AI_Agents", "Agent 应用案例与项目分享", "https://www.reddit.com/r/AI_Agents/"],
    ["GitHub Trending", "发现近期受到关注的开源项目", "https://github.com/trending"],
    ["Hugging Face Papers", "翻阅新论文及关联代码", "https://huggingface.co/papers"],
    ["OpenAI Developer Community", "开发者 API 与 Agent 问答", "https://community.openai.com/"],
    ["V2EX", "中文开发者的项目经验与工具讨论", "https://www.v2ex.com/", "https://www.v2ex.com/index.xml"],
    ["Linux.do", "中文 AI 工具与模型体验", "https://linux.do/"],
  ],
  '开源与规范': [
    ["anthropics/skills", "学习如何组织技能、脚本和示例", "https://github.com/anthropics/skills"],
    ["openai/skills", "查找适用于 Codex 的技能", "https://github.com/openai/skills"],
    ["obra/superpowers", "需求澄清、测试驱动开发与审查", "https://github.com/obra/superpowers"],
    ["VoltAgent/claude-code-skills", "按任务查找社区维护的技能", "https://github.com/VoltAgent/claude-code-skills"],
    ["github/spec-kit", "规格驱动开发工具与模板", "https://github.com/github/spec-kit"],
    ["Agent Skills", "可移植技能的格式规范与示例", "https://agentskills.io/home"],
    ["modelcontextprotocol/servers", "MCP 工具和服务的参考实现", "https://github.com/modelcontextprotocol/servers"],
  ],
  '工程博客': [
    ["Anthropic Engineering", "上下文管理、长任务和 Agent 评估", "https://www.anthropic.com/engineering"],
    ["OpenAI Cookbook", "可运行的 API 示例与评估方法", "https://developers.openai.com/cookbook"],
    ["OpenAI Research", "模型能力与技术报告", "https://openai.com/research/"],
    ["Cursor Blog", "代码检索、编辑器与上下文工程", "https://cursor.com/blog"],
    ["Cognition Blog", "自主软件开发与工程实验", "https://cognition.com/blog"],
    ["LangChain Blog", "工作流编排、记忆与可观测性", "https://www.langchain.com/blog", "https://www.langchain.com/blog/rss.xml"],
    ["Hugging Face Blog", "开源模型、训练工具与推理优化", "https://huggingface.co/blog", "https://huggingface.co/blog/feed.xml"],
    ["METR", "通过实验衡量 AI 对开发效率的影响", "https://metr.org/blog/", "https://metr.org/feed.xml"],
    ["Google DeepMind", "前沿模型与科学研究", "https://deepmind.google/blog/", "https://deepmind.google/blog/rss.xml"],
  ],
  '资讯与访谈': [
    ["AI News", "汇总 AI 技术社区的热门讨论", "https://latent.space/news/"],
    ["Latent Space", "工程师访谈与技术趋势", "https://latent.space/", "https://www.latent.space/feeds/all.xml"],
    ["The Batch", "研究与行业要闻 · DeepLearning.AI", "https://www.deeplearning.ai/the-batch"],
    ["Import AI", "研究进展和长期影响", "https://importai.substack.com/", "https://importai.substack.com/feed"],
    ["TLDR AI", "快速浏览 AI 资讯", "https://tldr.tech/ai"],
    ["The Rundown AI", "产品更新与工具应用", "https://www.therundown.ai/"],
    ["AI Engineer", "工程团队的技术演讲和项目复盘", "https://ai.engineer/"],
  ],
};
const groups = Object.keys(catalog);
const directory = groups.flatMap(group => catalog[group].map(([name,about,url,feed]) => ({group,name,about,url,feed})));
function opml(items) {
 const escape = str => str.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
 const entries=items.filter(d=>d.feed).map(d=>
  `    <outline type="rss" text="${escape(d.name)}" title="${escape(d.name)}" xmlUrl="${escape(d.feed)}" htmlUrl="${escape(d.url)}"/>`
 );
 return `<?xml version="1.0" encoding="UTF-8"?>
<opml version="2.0">
  <head><title>栈读 · AI 工程信息源</title></head>
  <body>
${entries.join('\n')}
  </body>
</opml>
`;
}
