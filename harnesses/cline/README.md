# Cline

[English](README.en.md)

在 VS Code 及兼容编辑器的 `User/globalStorage/saoudrizwan.claude-dev/tasks/<任务 ID>/` 下读取 `ui_messages.json`。仅在该文件不存在时尝试 `api_conversation_history.json`。

- **去重**　按任务 ID 合并不同编辑器中的副本。任务内以 `api_req_started` 的毫秒时间戳为键，保留最后一条有效记录。使用历史文件时按助手消息时间归档。
- **用量**　相加输入和输出。仅当 `modelInfo.providerId` 为 `anthropic` 时另计缓存读写，历史格式则使用 `metrics.tokens.cached`。
- **费用估算**　估算时需有模型名，缓存写入不计入估算，缓存读写无法区分时只接受明确标注缓存为零的记录。
- **范围**　跳过未写入计数的请求占位符。提供方不明时，单列的缓存可能遗漏。

[共享解析器](../_shared/cline_logs.py) · [官方任务实现](https://github.com/cline/cline/blob/main/apps/vscode/src/core/task/index.ts)

[实现](adapter.py) · [合成测试](test_adapter.py)
