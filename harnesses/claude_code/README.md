# Claude Code

[English](README.en.md)

递归读取 `~/.claude/projects/**/*.jsonl`。本机可用 `CLAUDE_CONFIG_DIR` 替换 `~/.claude`。

- **去重**　助手消息依次尝试 `message.id`、`requestId` 和 `uuid`。同一消息多次写入时保留用量最高的快照，等量时优先主会话，再取较晚的记录。
- **用量**　输入、输出、`cache_creation_input_tokens` 和 `cache_read_input_tokens` 分别相加。缓存创建的嵌套明细已包含在总数中。
- **费用估算**　每条保留的助手消息分别记录普通输入、缓存读取、输出和缓存写入。写入单列，避免按普通输入价计费。若另有 `total_tokens` 且与四项之和不符，保留用量，跳过这条费用估算。
- **范围**　按文件名、子代理目录及消息标记识别子会话。跳过合成响应和工具返回的用户记录。部分版本只保存输出占位值，实际用量可能更高。

[官方计量说明](https://code.claude.com/docs/en/agent-sdk/cost-tracking) · [缓存字段定义](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)

[实现](adapter.py) · [合成测试](test_adapter.py)
