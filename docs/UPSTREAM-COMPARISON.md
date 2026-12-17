# 与上游逐项对照

上游：gfydfhcf/wechat-ilink-muse-bridge 当前 main，MIT。审计时其 `VERSION=1.3.2`、`CHANNEL_VERSION=2.4.10`，main 已含静默发送丢弃修复和异步回显；本版不把这些算新增。

| 项目 | 上游 | v4 |
|---|---|---|
| iLink 收发、媒体、引用、白名单 | 成熟实现 | 继承 |
| hook 耐久队列、告警、看门狗 | 有 | 继承 |
| 示例 daemon | handle-then-commit，明确非生产 | 保留示例，另加 `serve` |
| 非 hook 生产驱动 | 无 | 耐久队列、commit 账本、去重、锁、退避、dead-letter、恢复 |
| 安装诊断 | preflight、health、stats 文本 | doctor、权限修复、JSON、驱动/context/契约状态 |
| 契约升级 | AGENTS.md.new 手动同步 | marker 版本、check、dry-run/apply、备份、保留用户内容 |
| 长任务体验 | 正在输入 | 限流、去重、幂等进度气泡 |
| 主动推送临期 | 缓存 token，无年龄状态命令 | 匿名年龄与 20h/24h 运维阈值 |
| 音频 | 可当文件发，无专用校验命令 | 扩展名/大小校验，明确非语音条 |
| 发版 | main 修复未反映在 VERSION | 4.0.0、tag/版本/契约/更新源 CI 校验 |
| Secret scan | 无仓库内窄规则扫描 | CI 标准库扫描，只报位置不报值 |
| 语音条/工具进度/出站引用 | 通道不支持 | 同样不支持，不假装 |

证据边界：v4 新功能为离线 mock/注入测试；真机、真实 iLink 网络和 handler 实际唤醒链路尚未验收。
