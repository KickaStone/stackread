# 栈读 · StackRead

[每日简报](https://kickastone.github.io/stackread/) · [订阅 RSS](https://kickastone.github.io/stackread/feed.xml) · [运行记录](https://github.com/KickaStone/stackread/actions/workflows/daily.yml) · [离线样刊](DEMO.md)

每天以日本时间 07:00（北京时间 06:00）为首发目标。发布后核对首页、latest.json 和 RSS，再向配置的 Telegram 会话推送最多三篇合格导读与当期链接。没有新内容时更新首页，保留往期，不发空消息。

首页和日期链接 `?date=YYYY-MM-DD` 共用 Codex Feed 版式。每篇先显示标题和摘要，来源、日期、笔记、原文和收藏排在下方。用日期菜单回看往期，按 `/` 搜索本期和信息源。收藏可以跨期查看。

[站点构建脚本](scripts/site.py) 将[日报模板](daily.html)、[信息流样式](feed.css)、[条目布局](feed-ui.js)和归档数据合并为单个 HTML 文件。只调整版式时，运行 `python3 scripts/site.py` 即可用已有归档预览，无需重新采集。日报和固定样刊共用 [app.js](app.js) 中的交互。

## 内容与运行

采集 stackread.opml 中的 23 个订阅源、OpenAI News、[BAIR Blog](https://bair.berkeley.edu/blog/) 和 4 个 GitHub Releases 源。只读取固定订阅地址，不追踪帖子里的外链。成功来源不足一半时中止，保留线上版本。

- **网页和 RSS** 每期最多 8 条，按日本日期归档。首次覆盖 72 小时，日常至少 36 小时，漏跑最多回看 7 天。跨 30 期按链接和相似标题去重。明确推广在生成前排除。仅提到模型名的内容还需要工程或研究线索。
- **Telegram** 先从新稿选出有中文标题和具体导读的正分条目，每个来源最多一篇。少于三篇时，才尝试用 96 小时内未入选过的文章补充。补读保留订阅源的发布日期，标为「近期补读」。社区自述和仅标题链接只进入网页和 RSS。没有合格导读就不发消息。
- **生成与校验** 清除重复标题、末尾标签和 Comments 等占位内容。材料不足 55 字符时保留原始链接。分别检查标题和导读，只给未通过的字段一次重写机会。导读限制为 16 至 90 个字符，需提供能在订阅摘要中逐字找到的依据。数字、英文专名和标题重复检查只能过滤部分错误，请以原文为准。通用阅读问题只放在展开笔记里。

在 GitHub Actions 中配置仓库密钥 `DEEPSEEK_API_KEY` 后，生成步骤使用 [DeepSeek Flash](https://api-docs.deepseek.com/) 的 [JSON 输出](https://api-docs.deepseek.com/guides/json_mode/)，会产生 API 用量。每次只提供单条公开来源名、原题和最多 1200 字符的订阅摘要。接口不可用或未配置密钥时，工作流才下载并校验 [llama.cpp](https://github.com/ggml-org/llama.cpp) 和 [Qwen3 1.7B](https://huggingface.co/unsloth/Qwen3-1.7B-GGUF)，执行本地推理。仓库变量 `SKIP_MODEL=1` 同时关闭两种模型，新一期只发布链接。

## 部署与恢复

[GitHub 的定时事件](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)可能延迟或丢失。Daily 在日本时间 07:00 首次触发，每小时的第 17 分钟检查一次，并在日本时间 07:37、07:57、08:37、08:57 加查。即使早前的事件延迟了几小时，也可以在到达后补上当天日报。一天共 29 个计划检查点，实际启动时间由 GitHub 决定。

- 定时任务按启动时的东京日期判断。07:00 前退出，23:40 起留出生成任务所需的 20 分钟，避免跨日。07:17 至 09:17 每 20 分钟有一次机会。
- 当天已归档且状态是 `sent` 或 `skipped` 时直接退出。若为 `pending`，会提示人工核对。以上情况均不采集、不调用模型、不部署、不推送。
- 若所有定时事件都没有到达，可从 Actions → Daily 手动勾选 `only_if_due`，或运行下方命令。它与定时任务共用时间和投递检查，默认会发送尚未投递的合格简报。普通手动重跑保持原行为，`dry_run` 预览忽略此开关。

```sh
gh workflow run daily.yml --repo KickaStone/stackread --ref main -f only_if_due=true
```

正式站点的样式、模板、脚本或订阅清单合入 `main` 后，[Daily 工作流](.github/workflows/daily.yml) 会用已有归档重新发布 Pages，随后比对线上首页与构建产物的 SHA-256。即使当天已推送，也会更新页面。这个流程跳过采集、模型、归档写入和 Telegram 通知。仅修改样刊、文档、日报归档或投递记录不会触发发布。新增网页构建输入时，请同步更新工作流的 `push.paths`。

仓库 Pages 的 Build and deployment 选择 GitHub Actions。默认分支为 main。工作流需允许写入简报归档和推送状态。公开仓库里的 issues/ 和 delivery/ 仅放公开内容和状态，切勿放入收件人或密钥。网页只发布 dist/ 中的静态文件。

在 Settings → Secrets and variables → Actions 添加 TELEGRAM_BOT_TOKEN 与 TELEGRAM_CHAT_ID。先在目标对话启动机器人，或为机器人配置目标频道的发消息权限。缺少任一项时仍发布网页和 RSS。配置后从 Actions → Daily → Run workflow 运行一次即可补发当期。取消勾选 notify 可只发布，本次操作不会阻止后续定时任务补发。手动重跑复用当期数据。

新归档的 `push_ids` 记录本期推送名单，空数组表示无合格条目。旧归档沿用原格式，通知时仍检查来源、推广标记和导读。投递状态在核对已部署网页后单独写入 `delivery/YYYY-MM-DD.txt`。

- sent 表示 Telegram API 已确认，同期跳过。
- skipped 表示本期无需通知。定时补查会跳过，未向 Telegram 发出请求。
- rejected 表示明确拒绝。修正凭据或权限后重跑。
- pending 表示结果未确认。先查聊天记录，确实收到就把对应 delivery/YYYY-MM-DD.txt 改为 sent，确认未收到才改为 rejected 并重跑。这样能避免网络异常时自动重复发送。
- 若 GitHub 因仓库不活跃暂停定时工作流，请在 Actions 中重新启用。

## 本地检查

在仓库根目录使用 Python 3.12 或更新版本。标准库即可运行。可选模型下载约 1.1 GB。

```sh
python3 -m unittest discover -s tests
bash scripts/model.sh
python3 scripts/daily.py
python3 scripts/site.py https://kickastone.github.io/stackread/
python3 scripts/notify.py https://kickastone.github.io/stackread/ --preview
python3 -m http.server 8080 --bind 127.0.0.1 --directory dist
```

构建产物 dist/index.html 可以离线打开。根目录 index.html 是原始固定样刊。收藏按浏览器和站点分别保留。

若不知道会话 ID，可在本机终端运行 `python3 scripts/chat_id.py`。脚本使用隐藏输入获取 Bot Token，请在目标 Telegram 对话发送屏幕上的随机命令。脚本只显示匹配消息的会话 ID，不写文件、不发送消息、不更改 Webhook。已配置 Webhook 的机器人请从现有接收程序查看 chat.id。

在 Actions → Daily 勾选 `dry_run` 后可以试跑指定分支。可选的 `replay_date` 必须与 `dry_run` 一起使用。它按归档中的生成时刻截断重新采集的订阅，并用之前各期去重。预览只上传 `editions` 构件，保留两天，不部署、不写回仓库、不发送 Telegram。预览中的日期链接仍指向线上正式版。

本地可用同一份采集缓存反复比较。运行后查看 `.cache/preview/telegram.txt` 和 `.cache/preview/index.html`。本地若无 API 密钥，可先运行 `bash scripts/model.sh` 准备模型。

```sh
python3 scripts/collect.py
python3 scripts/site.py --cached --preview 2026-12-26
```

[12 月 26 日前后对照](docs/quality-2026-12-26.md)保留了两版消息。滚动订阅源可能已移除部分历史条目，重跑时可核对日志中的原链接命中数和模型输入的 SHA-256 前 16 位。`Quality` 汇总候选、拒绝原因、重写次数、有效导读、补读和推送篇数。投递日志单独记录确认、跳过和防重结果。

修改定时配置后，可用 `uv run tests/schedule_replay.py` 读取工作流中的实际排期，重放 12 月 27 日的两个缺失时段，并检查所有任务一起延迟时的覆盖情况。回放使用隔离的测试依赖，不访问订阅源或发送消息。

本地另有浏览器回归检查。安装 Playwright 和 Chromium 后，运行 `node tests/browser.mjs` 检查构建目录，或追加线上站点 URL 检查已部署的版本。测试在独立的临时浏览器中进行，不读取实际收藏或发送通知。
