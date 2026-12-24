# Pi

[English](README.en.md)

递归读取 `~/.pi/agent/sessions/**/*.jsonl`。本机可用 `PI_CODING_AGENT_DIR` 替换 `~/.pi/agent`。

- **去重**　按条目 ID、时间和类型合并分叉副本，优先归给原会话，其次归给最早的分支。缺少 ID 时尝试响应 ID，再用模型和总量匹配。
- **用量**　优先采用正数 `usage.totalTokens`，否则相加输入、输出、`cacheRead` 和 `cacheWrite`。推理、图片输出及一小时缓存写入属于明细。
- **费用估算**　只估算有模型名、分项合计与总量一致且不含图片输出的助手消息，不计缓存写入。
- **范围**　工具结果、压缩、分支摘要和额外用量条目需要有明确计数。只用 `parentSession` 判断分叉，不跟随日志中的文件路径。

[官方会话实现](https://github.com/badlogic/pi-mono/blob/main/packages/coding-agent/src/core/session-manager.ts)

[实现](adapter.py) · [合成测试](test_adapter.py)
