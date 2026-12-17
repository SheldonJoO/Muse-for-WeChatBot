# 真机验收清单（尚未执行）

- [ ] 全新数据目录 doctor --offline，扫码登录，10 分钟内绑定主人
- [ ] hook：单条、连发合并、图片、文件、引用、正在输入、主动推送
- [ ] serve：真实 handler 收到 job，成功 ack；handler 失败退避；杀进程后恢复；dead-letter 不丢
- [ ] hook 与 serve 同时启动时后到者被锁拒绝
- [ ] progress：首条、30 秒内抑制、相同文本抑制、失败不假成功
- [ ] 音频文件能收到且界面确认为普通文件
- [ ] context-status 年龄与真实互动时间一致
- [ ] token 过期/断网告警与恢复
- [ ] 契约旧版 dry-run/apply/备份，用户内容保留
- [ ] Release tag、VERSION、sha256、update-to、rollback 全链路
- [ ] 连续运行至少 24 小时，记录延迟、失败、no_echo 和队列积压

离线测试通过不能替代以上任何一项。
