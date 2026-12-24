# Roo Code

[English](README.en.md)

在 VS Code 及兼容编辑器的 `User/globalStorage/rooveterinaryinc.roo-cline/tasks/<任务 ID>/` 下读取 `ui_messages.json`。

- **去重**　按任务 ID 合并不同编辑器中的副本。任务内以 `api_req_started` 的毫秒时间戳为键，保留最后一条有效记录。
- **用量**　相加 `tokensIn` 和 `tokensOut`。Roo Code 的输入已经包含缓存，再加缓存读写会重复计数。
- **费用估算**　缓存写入从输入中单列，当前记录缺少模型名，无法匹配单价，全部用量均不计入费用估算。
- **范围**　只处理有完整计数的 UI 记录。当前解析器保留用量和请求时间，模型名称留空。

[共享解析器](../_shared/cline_logs.py) · [官方用量实现](https://github.com/RooCodeInc/Roo-Code/blob/main/src/shared/cost.ts)

[实现](adapter.py) · [合成测试](test_adapter.py)
