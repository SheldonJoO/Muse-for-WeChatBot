# 故障排查

先跑：

```bash
python3 ilink.py doctor --offline
python3 ilink.py health --json
python3 ilink.py context-status --json
```

- **没回复**：看驱动心跳、队列和最后 poll 错误。队列有货是 worker/handler 问题；心跳旧是驱动没跑；token 过期才重扫。
- **TOKEN_STALE**：退避中，可能自愈，不要立刻重扫。
- **主动推送失败**：看 context 年龄。20h/24h 只是阈值；让主人先给机器人发一条消息刷新。
- **serve 反复重试**：handler 退出码非 0 或超时。按 job_id 幂等，修 handler 后看 dead-letter，不要删队列装没事。
- **队列损坏**：v4 fail-closed，不覆盖。保留现场，确认备份后再人工处理。
- **hook 被拦**：改用 serve + 显式 handler；serve 不能凭空唤醒 Muse。
- **契约旧**：`contract-migrate --dry-run` 后再 `--apply`。malformed/newer 会拒绝，先人工看 marker。
- **音频没变成语音条**：正常。腾讯通道丢弃出站语音，v4 只发普通文件。
- **诊断要分享**：只分享 JSON 计数和状态；永不分享 session、owner、contacts、聊天记录。
