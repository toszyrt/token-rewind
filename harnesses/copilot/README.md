# GitHub Copilot

[English](README.en.md)

CLI 读取 `~/.copilot/session-state/` 下的 `*/events.jsonl` 和 `*.jsonl`。VS Code 与 Insiders 读取 `User/workspaceStorage/*/chatSessions/` 和 `User/globalStorage/emptyWindowChatSessions/`。

- **CLI**　每个会话内依次用 `usageId`、`apiCallId`、事件 ID 去重。检查点或退出快照只补同日累计差额，跨日或日期不明时保留逐次计数。
- **编辑器**　仅接收明确归属 Copilot 的请求，排除已由 CLI 记录的会话，再按会话和请求 ID 或序号去重。优先读 `modelTotals`，缺失时只采用末次调用中成对的输入和输出。
- **费用估算**　仅估算有模型名和缓存明细的 CLI `assistant.usage` 单次调用，不计缓存写入、累计差额或编辑器记录。
- **范围**　用量为 `inputTokens + outputTokens`，已包含缓存和推理。自动补全及缺少完整计数的请求可能遗漏。

[实现](adapter.py) · [合成测试](test_adapter.py)
