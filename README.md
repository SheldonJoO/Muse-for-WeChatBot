# Muse for WeChat-Bot v4

在微信里直接跟 Muse 聊天。走腾讯官方 iLink / ClawBot 协议，不挂个人号、不走逆向协议、不开公网端口。

> 状态：v4.0.0。离线测试通过；真机已验扫码登录、绑定、doctor/health、serve 首轮处理、进度气泡、主动推送、音频普通文件和驱动锁。图片、文件、引用、hook 连发合并、故障恢复和连续 24 小时运行尚未全验，见 [`docs/ACCEPTANCE.md`](docs/ACCEPTANCE.md)。

## 来源，先说清楚

这个仓库 2026-10-08 就做过自研微信桥，v3 保留在 [`v3/`](v3/)。后来我们误判了长轮询的延迟，以为是平台天花板，项目停了。

[gfydfhcf/wechat-ilink-muse-bridge](https://github.com/gfydfhcf/wechat-ilink-muse-bridge) 把同一条路做成了成熟工程：落盘队列、两段式 commit、去重、连发合并、媒体、引用、告警和运维闭环。v4 明确基于它的 MIT 开源代码继续优化，保留原许可证与 gfydfhcf 署名；上游已有能力不冒充本版原创。本版新增项见下表和 [`docs/UPSTREAM-COMPARISON.md`](docs/UPSTREAM-COMPARISON.md)。

## 一句话部署

把这句话发给你的 Muse：

```text
帮我用 https://github.com/SheldonJoO/Muse-for-WeChatBot 把微信接进来：先读 AGENTS.md，跑 doctor --offline，扫码和绑定时再叫我。
```

手动部署见 [`AGENTS.md`](AGENTS.md)。只有扫码、10 分钟内给机器人发第一条消息这两步需要人。

## v4 新增

| 层 | 新增 |
|---|---|
| 发版 | 上游 main 的静默丢弃/回显等可靠性修复进入 4.0.0；版本、契约、tag、更新源由 CI 校验 |
| 安装 | `doctor` 一次看环境、权限、队列、驱动、契约和 context 年龄；`fix-permissions` 修私有权限 |
| 非 hook 驱动 | `serve` 耐久队列驱动：先落盘再 commit、补交账本、去重、共享锁、退避、dead-letter、崩溃恢复 |
| 契约 | `contract-check` / `contract-migrate`，只管理 marker 区块，备份并保留用户内容 |
| 体验 | `progress` 限流进度气泡；`context-status` 主动推送临期；音频按普通文件兜底 |
| 可观测性 | `doctor/health/stats/context-status --json`，只给计数、年龄和状态 |
| 安全 | 诊断不输出 token、微信 ID、正文；CI secret scan；敏感文件权限检查 |

上游已有、本版继承：官方 iLink 长轮询、扫码登录、主人白名单、hook 落盘队列、连发合并、图片/文件/视频、正在输入、主动推送、引用还原、发送账本、静默丢弃检测、回显核对、告警、看门狗、回滚和媒体断点续传。

## 驱动怎么选

1. **Muse hook（首选）**：`examples/muse-hook/`，消息落盘后唤醒 Muse。
2. **serve（hook 被拦或自托管）**：生产级耐久队列，把单个 job 以 JSON 交给部署者显式配置的本地 handler。它不能凭空唤醒 Muse；handler 才是接入口。
3. **daemon.py（示例）**：演示 echo / LLM handler，不应当生产驱动。

hook、serve、daemon 共用驱动锁，只能跑一个。

```bash
python3 ilink.py serve --once -- python3 your_handler.py
```

handler 从 stdin 收到 `{"job_id": "...", "msgs": [...], "attempt": 1}`，退出码 0 才确认。投递是 at-least-once，handler 必须按 `job_id` 幂等。

## 常用诊断

```bash
python3 ilink.py doctor --offline
python3 ilink.py doctor --json --offline
python3 ilink.py health --json
python3 ilink.py stats --json
python3 ilink.py context-status --json
python3 ilink.py contract-check
```

`context_token` 的 20 小时临期、24 小时陈旧只是运维阈值；腾讯没有公布真实有效期。

## 进度与音频

```bash
python3 ilink.py progress <to> --task <id> --text "还在处理，已经拿到文件"
python3 ilink.py send-audio-file <to> <ctx> reply.mp3
python3 ilink.py proactive-audio-file <to> reply.mp3
```

进度气泡默认至少间隔 30 秒，相同文本抑制；它不是工具实时进度。音频是普通文件，不是微信语音条。

## 已知限制

- 机器人能收语音和转写，但腾讯通道会静默丢弃机器人发出的语音条。
- 工具调用进度消息协议里有定义，通道侧不建消息；v4 只能发克制的普通进度气泡。
- 入站引用可还原，出站引用发不出去。
- 只能收到发给机器人的消息；看不到主号聊天、通讯录和朋友圈。
- 登录态和主动推送 token 寿命不确定；过期需要人重扫或重新互动。
- serve 按单条消息处理，暂未复制 hook/daemon 的连发合并；handler 必须幂等。
- POSIX 才有完整 flock；无 `fcntl` 时锁降级。
- 音频只校验扩展名、存在性和大小，不解码验证。

详见 [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md)、[`docs/MIGRATION.md`](docs/MIGRATION.md)、[`docs/ACCEPTANCE.md`](docs/ACCEPTANCE.md)。

## 安全

`data/session.json` 等同登录密码。不要提交、分享或贴进聊天。诊断默认匿名；CI 的 secret scan 只是窄规则兜底，不替代专业扫描。见 [`SECURITY.md`](SECURITY.md)。

## License

MIT。上游代码 Copyright (c) 2026 gfydfhcf，见 [`LICENSE`](LICENSE)；v4 修改在同一许可证下发布。
