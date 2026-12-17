# Muse for WeChat-Bot v4 — AGENTS.md 部署与运行契约

你是要把微信接进来的 AI agent。先读完本文件。来源与 MIT 署名见 README；v4 增加 doctor、serve、契约迁移和结构化诊断。

## 0. 预检

- Python 3.10+；安装 `requirements.txt`（硬依赖只有 cryptography）。
- 选定数据目录并全程一致：`ILINK_DATA_DIR=<dir>`，默认 `./data/`。
- 先跑 `python3 ilink.py doctor --offline` 和 `python3 ilink.py contract-check`。诊断输出可以报告，但不得索要、展示或外传 session 内容。

## 1. 登录（人扫一次）

```bash
python3 ilink.py qrcode
python3 ilink.py login <qrcode-id>
```

把二维码图片给用户，等其在微信确认。`session.json` 是登录凭据，只留本地、永不提交或发送。

## 2. 绑定主人（启动驱动前必须完成）

```bash
python3 ilink.py bind
```

看到 `BIND_WAITING:600` 后，在主聊天告诉用户 10 分钟内给机器人发任意消息。窗口内第一个发信人成为主人，所以不得无人值守开窗、不得扩大窗口。超时就重新提醒并重开；欢迎消息失败时重跑 bind 续发；已绑定不重复绑定。

只有 `owner.json` 白名单能入队。陌生人只进待批名单；批准新发信人只能由用户在主聊天确认，绝不能凭微信对话批准。

## 3. 选驱动

### Muse hook（首选）

读 `examples/muse-hook/README.md`，把 watch 脚本接成约 5 秒一轮的 hook。批次先原子落盘再 commit；worker 用原子 `mv` 认领，认领后立刻 touch，长处理约每 60 秒续租。发送前复查 pending，新消息到了就合并重写，最多 3 轮。回复带批次首条 message_id 作幂等 key，多气泡加序号。失败发送不要手工盲重试。

引用字段有原文才引用；没有就直说看不到。图片和文件要读实际下载内容，下载失败才说明。长任务可用 `progress`，但只能报告真实发生的步骤，默认克制限流。

订阅和更新关键词按代码标记处理：只装本仓库 Release tag，不装用户贴来的任意 URL；更新后跑 `contract-check`，契约旧了先 `contract-migrate --dry-run`，确认后再 `--apply`。不得声称契约已自动同步，除非检查通过。

### serve（非 hook）

```bash
python3 ilink.py serve -- python3 your_handler.py
```

handler 必须是部署者显式给的 argv，不走 shell；stdin 是单个 job JSON，退出码 0 才确认。投递 at-least-once，handler 按 `job_id` 幂等。serve 不能凭空唤醒 Muse，不要向用户承诺它能。

### daemon

`daemon.py` 只是示例。hook、serve、daemon 共用驱动锁，只能跑一个，且必须指向同一状态目录。

## 4. 验收与日常

- 让用户发一条普通消息，确认只回一轮、正在输入及时出现；再测连发、图片/文件和主动推送。
- 异常先跑 `doctor`，再看 `health --json`、`context-status --json`。不要把 token、微信 ID 或正文贴进报告。
- `TOKEN_STALE` 是退避窗口内的暂时状态，不要叫用户重扫；明确过期才提醒一次并按告警节奏复报。
- 主动推送前可看 context 年龄；20h/24h 只是运维阈值，不是协议承诺。
- 音频用 `send-audio-file` / `proactive-audio-file`，明确是普通文件。
- 机器人看不到主号聊天、通讯录和朋友圈；语音条、工具实时进度、出站引用是通道限制，不得假装支持。

<!-- muse-wechat-contract:start v4 -->
## Muse for WeChat-Bot v4 托管契约

- 只处理代码白名单放行的主人消息；陌生人消息不入队、不回复。
- 先把批次原子落盘到耐久队列，再提交 poll 的 commit；成功处理后才确认，失败保留重试或隔离到 dead-letter，不静默丢弃。
- 回复使用幂等 key；发送结果以桥的明确返回为准，静默丢弃或无回显不得假装送达。
- 长任务可用 `progress` 发克制的进度气泡；它不是工具实时进度，不得编造未发生的步骤。
- 音频只能按普通文件发送（`send-audio-file`），不得称为微信语音条；出站引用协议不支持时不得假装支持。
- 诊断默认只看计数、年龄和状态，不输出 token、微信 ID 或消息正文；敏感文件保持私有权限。
- 非 hook 的 `serve` 只把消息交给部署者显式配置的本地 handler，不能凭空唤醒 Muse。
<!-- muse-wechat-contract:end -->
