# WorkBuddy

递归读取 `~/.workbuddy/projects/**/*.jsonl`。主会话为 `<空间>/<会话>.jsonl`，子会话为 `<会话>/subagents/agent-*.jsonl`。

- **去重**　按每次模型响应的 `providerData.messageId` 去重。同一响应写入多条记录时只保留用量最高的一条；用量相同时优先主会话，再取较晚的时间。
- **用量**　取 `message.usage` 的 `input_tokens` 与 `output_tokens` 相加作为总量。`input_tokens` 已包含 `cache_read_input_tokens`；缺少缓存字段时按 0 计。
- **费用估算**　每条响应分别记录未缓存输入、缓存读取和输出。`total_tokens` 与输入加输出不一致时保留用量，但不参与费用估算。
- **范围**　用量挂在 `function_call` 或助手 `message` 记录上，同一步的其他记录和工具结果不重复计数。`subagents` 目录下的日志记为子会话。

[实现](adapter.py) · [合成测试](test_adapter.py)
