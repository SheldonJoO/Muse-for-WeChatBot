# Changelog

## 4.0.0 — 未发布

基于上游当前 main（MIT；其 VERSION 仍为 1.3.2；来源与署名见 README），继承静默丢弃检测、发送回显、耐久 hook 队列、媒体、引用、告警与运维能力。

新增：doctor 与 JSON 诊断、生产级非 hook `serve`、契约版本化迁移、限流进度气泡、context 年龄、音频文件兜底、权限修复、CI 发版一致性与 secret scan、21 项 v4 离线测试。

发布前必须：真机验收通过；tag 为 `v4.0.0`；Release notes 写 `ilink.py sha256: <sha256>`；确认更新源指向本仓库。

## v3

自研 supervisor + channel agent，保留在 `v3/` 作为历史版本，不再推荐新部署。
