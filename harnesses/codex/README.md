# Codex

[English](README.en.md)

在 `~/.codex` 的 `sessions/` 和 `archived_sessions/` 下递归读取 `.jsonl` 和 `.jsonl.zst`。本机可用 `CODEX_HOME` 指定根目录。

- **逐响应计量**　同一文件优先使用 `token_usage_record`，按 `response_id` 去重。缺少响应 ID 时用会话、时间、轮次和总量匹配。优先取 `usage.total_tokens`，缺失时相加输入与输出。缓存读取和推理已包含在内。
- **旧日志**　整个文件都没有有效逐响应计数时才使用 `token_count`。第一条或累计值重置时优先取 `last_token_usage`，其余取相邻累计值之差，跳过重复快照。
- **费用估算**　输入扣除缓存读取后按未命中量计价，推理包含在输出中。存在写缓存时，用明确的总量判断写入是否包含在输入中，并将写入单列。旧快照仅在 `last_token_usage` 与本次增量及已知缓存差额一致时提供分项。
- **范围**　只认文件里第一条会话元数据。代理创建的线程和子代理计入子会话，自动审批排除在外。压缩文件需要 Python 3.14+ 的 `compression.zstd`、`zstandard` 包或 `zstd` 命令。

[实现](adapter.py) · [合成测试](test_adapter.py) · [跨年与镜像测试](test_usage.py)
