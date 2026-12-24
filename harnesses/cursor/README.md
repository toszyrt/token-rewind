# Cursor

[English](README.en.md)

Cursor 仅支持按团队成员补录每日 token 总量。本机只检测安装痕迹。配置以下两个变量后，普通年报会自动尝试查询 Cursor 账号。此功能需要团队 API 权限，个人订阅登录无法使用。

请通过本机的密钥管理工具设置两个环境变量，避免把密钥粘贴进提示词或命令行。

- `TOKEN_REWIND_CURSOR_KEY` 使用具有 `read:*` 权限的团队 API 密钥。
- `TOKEN_REWIND_CURSOR_USER_ID` 填写本人在该团队的 `user_…` 成员 ID。可向管理员索取，邮箱和数字 ID 无效。

若只希望查询 Cursor 账号，保留其他助手的本机记录，在项目根目录运行以下命令。

```sh
python3 -B -m token_rewind --account cursor
```

[官方账单接口](https://cursor.com/docs/account/teams/admin-api)会把 2026 年 7 月 19 日以前的 Grok Bot 用量也标为 Cursor。因此只统计从 2026-07-19 00:00 UTC 起完整落在所选年份内、已经结束的本地自然日。北京时间最早可从 7 月 20 日算起。

只读取指定用户的 `cursor` 产品中 `chargeCategory=usage` 的账单项。文档未说明缓存读写与输入是否重叠，每项取 **max(输入、缓存读取、缓存写入) + 输出** 作为保守下限。实际总量可能更高。请求次数、费用、赠款和调整项不计入 token。

每次最多请求 31 天，按每页 500 项翻页，每分钟最多 60 次请求。遇到限流、重复账单 ID、成员不符或超出 600 页时，放弃本次 Cursor 补录。只保留日期和总量，报表中不写入密钥、成员信息或账单详情。

[账号补录规则](../../docs/accounts.md) · [实现](account.py) · [离线测试](test_account.py)
