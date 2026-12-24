# OpenCode

[English](README.en.md)

只读查询 `~/.local/share/opencode/opencode.db`。本机可用 `XDG_DATA_HOME` 替换 `~/.local/share`，或用 `OPENCODE_DB` 直接指定数据库。

- **去重**　先查 v2 的 `session_message`，再查 v1 的 `message`，按消息 ID 合并。早于分支创建的消息若发送时间、完成时间、模型和用量都与旧记录相同，视为副本。
- **用量**　优先采用正数 `tokens.total`，否则相加输入、输出和缓存读写。v2 另计推理。v1 缺少有效总量且有推理用量时，因各提供方口径不同而略过该条用量。
- **费用估算**　按助手消息核对推理是否已计入输出，分项与总量不符或缺少模型名时跳过该条，缓存写入不计入估算。
- **范围**　旧版 JSON 目录只检测存在。若有 WAL 但缺少共享内存文件，未合并到主库的记录可能遗漏。

[官方消息表](https://github.com/anomalyco/opencode/blob/dev/packages/core/src/session/sql.ts) · [用量字段](https://github.com/anomalyco/opencode/blob/dev/packages/schema/src/token-usage.ts)

[实现](adapter.py) · [合成测试](test_adapter.py)
