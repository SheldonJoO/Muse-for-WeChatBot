# 迁移

## 从 v3

不要直接覆盖正在运行的 v3，也不要复制旧 token 猜格式。另选数据目录，按 `AGENTS.md` 重新扫码、绑定，先用 hook 或 serve 小流量验收，再停旧驱动。同一账号任何时刻只跑一个驱动。

## 从上游部署

1. 停驱动，备份代码和数据目录；session 不出本机。
2. 换 v4 代码，数据目录仍指向原目录。
3. 跑 `doctor --offline`、`contract-check`、`contract-migrate --dry-run`。
4. 看过 dry-run 后再 `contract-migrate --apply`；它只改 marker 区块并备份。
5. 跑 `fix-permissions`，启动原驱动，先发一条普通消息验收。

不要在旧驱动运行时同时启动 serve。更新源已改到本仓库；若要回上游，恢复备份代码，不要混用更新源。
