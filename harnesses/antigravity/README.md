# Antigravity

[English](README.en.md)

在 `~/.gemini/antigravity` 和 `~/.gemini/antigravity-cli` 下查找 `brain/*/.system_generated/logs/`。每个目录依次尝试 `transcript.jsonl`、`transcript_full.jsonl` 和 `chunks/` 下的分片，选取一份。

- **去重**　桌面端与 CLI 镜像按会话 ID 和 `step_index` 合并，重复步骤保留总量最大的一条。
- **用量**　相加 `input_tokens`、`cache_read_tokens` 和 `output_tokens`。有计数的 `CHECKPOINT` 也贡献用量，只有 `USER_INPUT` 和 `PLANNER_RESPONSE` 贡献日志中的活跃时间。
- **费用估算**　普通输入、缓存读取和输出是三个独立计数。只按去重后保留的步骤计算。若另有 `total_tokens` 且与三项之和不符，保留用量，跳过这条费用估算。
- **范围**　只读查询 `conversation_summaries.db` 识别子会话。只有摘要的会话记录最后输入时间，缺失的用量留空。

[实现](adapter.py) · [合成测试](test_adapter.py)
