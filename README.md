# 栈读 · StackRead

[每日简报](https://kickastone.github.io/stackread/) · [订阅 RSS](https://kickastone.github.io/stackread/feed.xml) · [运行记录](https://github.com/KickaStone/stackread/actions/workflows/daily.yml) · [离线样刊](DEMO.md)

每天日本时间 07:17（北京时间 06:17）首次触发，08:17、09:17、11:17（日本时间）补查。当天已归档且推送状态为 sent 时，定时补查会直接退出。GitHub 调度和部署可能延迟。发布后核对首页、latest.json 和 RSS，再向配置的 Telegram 会话推送前三篇与当期链接。没有新内容时更新首页，保留往期，不发空消息。

首页和日期链接 `?date=YYYY-MM-DD` 共用 Codex Feed 版式。每篇先显示标题和摘要，来源、日期、笔记、原文和收藏排在下方。用日期菜单回看往期，按 `/` 搜索本期和信息源。收藏可以跨期查看。

[站点构建脚本](scripts/site.py) 将[日报模板](daily.html)、[信息流样式](feed.css)、[条目布局](feed-ui.js)和归档数据合并为单个 HTML 文件。只调整版式时，运行 `python3 scripts/site.py` 即可用已有归档预览，无需重新采集。日报和固定样刊共用 [app.js](app.js) 中的交互。

## 内容与运行

采集 stackread.opml 中的 23 个订阅源、OpenAI News 和 4 个 GitHub Releases 源。采集时间以日本日期归档。首次取最近 72 小时，后续至少覆盖 36 小时，漏跑最多回看 7 天。按关键词、时效和来源多样性挑选最多 8 条，跨 30 期按链接与标题相似度去重。低于一半来源成功时中止，保留线上版本。

在 GitHub 托管的 Linux x64 运行器上，使用 [llama.cpp](https://github.com/ggml-org/llama.cpp) 和 [Qwen3 1.7B 的 GGUF 量化版](https://huggingface.co/unsloth/Qwen3-1.7B-GGUF) 处理公开标题与订阅摘要。下载文件用固定 SHA-256 核验。生成过程没有外部模型 API，也不需要模型密钥。模型可能误译专名或遗漏信息，请查看原文。仅有标题、模型不可用或校验失败时显示阅读线索。设置仓库变量 SKIP_MODEL=1 可禁用模型。首期导读经过人工校订。

## 部署与恢复

正式站点的样式、模板、脚本或订阅清单合入 `main` 后，[Daily 工作流](.github/workflows/daily.yml) 会用已有归档重新发布 Pages，随后比对线上首页与构建产物的 SHA-256。即使当天已推送，也会更新页面。这个流程跳过采集、模型、归档写入和 Telegram 通知。仅修改样刊、文档、日报归档或投递记录不会触发发布。新增网页构建输入时，请同步更新工作流的 `push.paths`。

仓库 Pages 的 Build and deployment 选择 GitHub Actions。默认分支为 main。工作流需允许写入简报归档和推送状态。公开仓库里的 issues/ 和 delivery/ 仅放公开内容和状态，切勿放入收件人或密钥。网页只发布 dist/ 中的静态文件。

在 Settings → Secrets and variables → Actions 添加 TELEGRAM_BOT_TOKEN 与 TELEGRAM_CHAT_ID。先在目标对话启动机器人，或为机器人配置目标频道的发消息权限。缺少任一项时仍发布网页和 RSS。配置后从 Actions → Daily → Run workflow 运行一次即可补发当期。取消勾选 notify 可只发布。手动重跑复用当期数据。

- sent 表示 Telegram API 已确认，同期跳过。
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

在 Actions → Daily 手动运行时，勾选 dry_run 会用最新订阅数据另做一次采集与生成检查，不改动已发布简报、不执行推送。

本地另有浏览器回归检查。安装 Playwright 和 Chromium 后，运行 `node tests/browser.mjs` 检查构建目录，或追加线上站点 URL 检查已部署的版本。测试在独立的临时浏览器中进行，不读取实际收藏或发送通知。
