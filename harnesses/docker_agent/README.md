# Docker Agent

[English](README.en.md)

只读查询 `~/.cagent/session.db` 的 `sessions` 和 `session_items` 表。本机可用 `DOCKER_AGENT_DATA_DIR` 指定数据目录。

- **去重**　优先按 `message_id` 去重。没有 ID 时，若助手消息早于分支创建且时间、模型、总量和缓存读数与旧记录相同，视为副本。
- **用量**　相加输入、输出、`cached_input_tokens` 和 `cached_write_tokens`。推理属于输出明细。会话累计值不再叠加。
- **费用估算**　对带模型名的助手消息分别按普通输入、缓存读取和输出单价估算，不计缓存写入。
- **范围**　只计 `message_json.created_at` 带时区的消息。输入或输出未上报时只记录活动。缺少逐条消息表时用量留空。

[官方会话说明](https://docs.docker.com/ai/docker-agent/features/sessions/) · [计量字段](https://github.com/docker/docker-agent/blob/main/pkg/chat/chat.go)

[实现](adapter.py) · [合成测试](test_adapter.py)
