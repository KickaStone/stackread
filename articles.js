const topics = ['工程方法', '项目实战', 'Skills 与工具', '研究观察'];
const articles = [
  {
    id:'map', topic:0, source:'OpenAI', date:'2026.02.11',
    title:'如何让 Codex 在大型代码库里找到路？',
    original:'Harness engineering: leveraging Codex in an agent-first world',
    url:'https://openai.com/index/harness-engineering/',
    summary:'OpenAI 团队把 AGENTS.md 缩成一份目录，将架构决策、开发计划和质量标准分别放进 docs/。Agent 接到任务后，只需沿着相关链接补齐上下文。',
    note:'把所有规则塞进入口文件，容易让关键约束淹没在细节里。这个团队还用自动检查来发现失效链接和缺少维护者的文档。入口能保持简短，靠的是后面的资料有人维护。',
    tryIt:'让 Codex 只读仓库，找出修改一个模块前要看的设计文档和要跑的测试。它走错的第一步，就是目录里最值得补的链接。'
  },
  {
    id:'compiler',topic:1,source:'Anthropic',date:'2026.02.05',
    title:'16 个 Agent 一起用 Rust 写 C 编译器',
    original:'Building a C compiler with a team of parallel Claudes',
    url:'https://www.anthropic.com/research/building-c-compiler',
    summary:'当 Linux 内核构建失败时，多个 Agent 会同时追查同一个错误。团队引入 GCC 作对照，把问题缩小到不同的源文件，才让并行调试真正分得开。',
    note:'测试框架随机让 GCC 编译大部分文件，其余交给新编译器。如果构建失败，就继续缩小可疑文件的范围。这个实验用了近 2,000 次会话，API 成本约两万美元，适合借鉴的是拆分故障的方法。',
    tryIt:'重写解析器时，保留旧实现，先用相同输入比较两边的结果。把有差异的最小样本分别交给不同 Agent 复现。'
  },
  {
    id:'skills',topic:2,source:'Agent Skills',date:'开放规范',
    title:'一个好用的 Skill，入口文件要写多长？',
    original:'Agent Skills Specification',url:'https://agentskills.io/specification',
    summary:'发现技能时先读名称与描述，选中后再读 SKILL.md 正文。把长篇参考材料和辅助脚本分开放，能让 Agent 按任务取用细节。',
    note:'规范建议正文少于 500 行。比行数更值得检查的是 description 能否区分相近任务。例如同样处理 PR，生成变更摘要和根据审查意见补测试，触发条件就应不同。',
    tryIt:'给自己的技能准备两个应该触发的请求，再加一个措辞相近但不应触发的请求。只看名称与描述，检查能否分清这三种情况。'
  },
  {
    id:'benchmark',topic:3,source:'OpenAI',date:'2026.02.05',
    title:'读模型发布说明时，先看哪一行分数？',
    original:'Introducing GPT-5.3-Codex',url:'https://openai.com/index/introducing-gpt-5-3-codex/',
    summary:'在 OpenAI 公布的同档推理设置下，从 GPT-5.2-Codex 到 GPT-5.3-Codex，终端任务的得分提高了 13.3 个百分点，软件工程任务只提高了 0.4 个百分点。',
    note:'具体看附表，两款模型都使用 xhigh。Terminal-Bench 2.0 从 64.0% 升至 77.3%，SWE-Bench Pro 公开集从 56.4% 升至 56.8%。这两组题考查的操作不同，单凭其中一项很难预测日常开发能省下多少时间。',
    tryIt:'选一个环境配置问题和一个跨文件修复任务，固定仓库版本与测试命令，分别对比成功率、人工介入次数和总耗时。'
  },
  {
    id:'tdd',topic:0,source:'Simon Willison',date:'工程指南',
    title:'先看测试失败，再允许 Agent 修复',
    original:'Red/green TDD',url:'https://simonwillison.net/guides/agentic-engineering-patterns/red-green-tdd/',
    summary:'让编程助手先写一个能复现问题的测试，确认它在旧代码上因预期的原因失败，再修改实现。这样就能发现那些从一开始就会通过的无效测试。',
    note:'测试变红也可能是因为依赖没装好。先看失败断言与实际值，确认它们指向用户报告的现象。实现通过后，再跑相邻模块的回归测试。',
    tryIt:'在一条 Go 缺陷任务里要求 Agent 附上同一条 go test 命令修改前后的输出，并解释第一次失败的原因。'
  },
  {
    id:'handoff',topic:1,source:'Anthropic',date:'2025.11.26',
    title:'换了上下文，下一轮 Agent 怎么接手？',
    original:'Effective harnesses for long-running agents',url:'https://www.anthropic.com/research/effective-harnesses-for-long-running-agents',
    summary:'Anthropic 把跨会话工作拆成初始化和逐项实现。每轮只推进一个功能，结束时留下提交记录和进度说明，让下一轮能先确认环境，再接着做。',
    note:'长任务里容易出现两种偏差。一轮改太多，来不及收尾，或者刚做出界面就宣布全部完成。用可执行的验收步骤记录每个功能的状态，可以让新会话独立核实进度。',
    tryIt:'在临时分支完成一个小功能后，另开空白会话。只给仓库路径，让它说出上次验证过什么、如何复跑、还有哪些未知项。'
  },
  {
    id:'superpowers',topic:2,source:'GitHub',date:'开源项目',
    title:'Superpowers 如何把需求讨论接到代码审查',
    original:'obra/superpowers',url:'https://github.com/obra/superpowers',
    summary:'这个开源项目把需求澄清、计划、测试驱动开发和代码审查组织成一组技能。值得细读的是每一步结束时，要把哪些结果交给下一步。',
    note:'挑一个经常返工的环节，查看对应技能的输入、停止条件和验证要求。引入整套流程前，先检查每个脚本会执行哪些命令、访问哪些资源。',
    tryIt:'选一条刚合并的 PR，试着按项目里的审查步骤复盘。记录它能否发现真实遗漏，以及新增了多少无关建议。'
  },
  {
    id:'metr',topic:3,source:'METR',date:'2025.07.10',
    title:'感觉写得更快，任务真的更早完成了吗？',
    original:'Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity',
    url:'https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/',
    summary:'METR 在 2025 年初的随机对照实验中发现，熟悉自己仓库的开发者获准使用当时的 AI 工具后，平均耗时增加了 19%。这个数字只描述当时的样本和工具。',
    note:'从接到任务到达到提交标准，阅读建议、修正实现和补齐测试都要花时间。团队、任务类型或模型换了，结果也可能变化。原文开头另有后续研究入口。',
    tryIt:'在下一组规模接近的任务中，分别记录编码、等待、审查和返工耗时。先写下自己预估节省的时间，再和实际记录对照。'
  }
];
