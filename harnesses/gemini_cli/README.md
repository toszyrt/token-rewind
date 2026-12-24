# Gemini CLI

[English](README.en.md)

递归读取 `~/.gemini/tmp/*/chats/` 下的 JSON 和 JSONL。Antigravity 也可能创建 `~/.gemini`，因此会话扫描以 `chats/` 为准。

- **去重**　按消息 ID 合并格式迁移的副本和追加写入的更新，保留最后读到的有效用量。回退对话前已消耗的 token 仍计入。
- **用量**　仅采用正整数 `tokens.total`。缓存读取 `tokens.cached` 是其中的明细，推理和缓存均无需另加。
- **费用估算**　从 `input` 扣除 `cached` 得到未缓存输入。若 `input + output + thoughts` 与总量一致，将推理计入输出。若 `input + output` 已与总量一致，且推理量未超过输出，直接使用输出。分项不全或矛盾时保留用量，跳过这条费用估算。
- **范围**　零值和缺失总量只保留活动。子目录或带 `kind=subagent` 的会话头用于识别子会话。

[官方会话记录实现](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/services/chatRecordingService.ts)

[实现](adapter.py) · [合成测试](test_adapter.py)
