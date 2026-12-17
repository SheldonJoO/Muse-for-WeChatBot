---
name: "muse_for_wechat_bot"
description: "把 Muse 接到微信：官方 iLink、耐久队列、hook 或 serve 驱动、doctor 诊断。用于微信直连 Muse 与微信消息桥接。"
---

# Muse for WeChat-Bot v4

先读仓库根目录 `AGENTS.md`，那是唯一部署契约。来源与 MIT 署名见 README；不要按 v3 的官方 CLI / supervisor 旧流程新部署。

顺序：`doctor --offline` → 扫码登录 → 10 分钟窗口绑定主人 → hook 首选，hook 不可用时 serve + 显式 handler → 真机逐项验收。session 永不外传；诊断只报计数、年龄和状态。语音条、工具实时进度、出站引用是通道限制，不得承诺。
