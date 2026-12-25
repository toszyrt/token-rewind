# WorkBuddy

递归读取 `~/.workbuddy/projects/**/*.jsonl`。工作区目录下的主会话为 `<工作区>/<会话>.jsonl`，子会话为 `<工作区>/<会话>/subagents/agent-*.jsonl`。

- **去重**　按每次模型响应的 `providerData.messageId` 去重，缺失时使用记录的 `id`。先将 Unix 秒、毫秒和带时区的 ISO 时间统一为 Unix 秒，跳过无效时间。同一响应只保留用量最高的一条。用量相同时优先主会话，再取时间较晚的记录。
- **用量**　取 `message.usage` 的 `input_tokens` 与 `output_tokens` 相加作为总量。`input_tokens` 已包含 `cache_read_input_tokens`；缺少缓存字段时按 0 计。
- **费用估算**　每条响应分别记录未缓存输入、缓存读取和输出。`total_tokens` 与输入加输出不一致时保留用量，但不参与费用估算。
- **范围**　只读取 `function_call` 和 `message` 的 `message.usage`。兼容省略角色的记录，排除明确标为非助手的记录、工具结果和推理步骤。只有符合上述子会话路径的日志才记为子会话。缺少 `message.usage` 的请求不计用量。只覆盖本机日志，不含云端历史。

[实现](adapter.py) · [合成测试](test_adapter.py)
