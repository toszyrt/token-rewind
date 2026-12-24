# 示例适配器

[English](README.en.md)

这个虚构的助手把每次响应写入 `~/.example/usage/*.jsonl`。[两行样例](sample.jsonl) 中，主会话消耗 27 tokens，子会话消耗 13 tokens，合计 40 tokens，其中缓存读取 12 tokens。

## 先验证样例

从项目根目录运行。测试只在临时目录里放入合成日志。

```sh
python3 -m unittest examples.example_agent.test_adapter -v
```

[测试](test_adapter.py) 还会重复第一行并追加损坏的记录，确认用量只计一次、坏行被跳过，提示词和会话 ID 不进入汇总。

## 接入新助手

1. 把整个目录复制到 `harnesses/<新助手 ID>/`。目录名和 [adapter.py](adapter.py) 里的 `ID` 应当一致，使用小写字母开头，其余字符可用小写字母、数字或下划线。更新 `NAME`、`COMMANDS` 和 `MARKERS`。
2. 按实际存储位置和字段调整 `scan(home, sink)`。示例用会话和响应 ID 去重。遇到累计用量时先算增量，再调用 [sink.emit](../../token_rewind/contracts.py)。缓存读数是总量的一部分，缺失计数用 `None`。
3. 替换样例和断言，保留虚构数据。测试使用相对导入，复制后可直接从项目根目录运行 `python3 -m unittest harnesses.<新助手 ID>.test_adapter -v`。

程序只在 `harnesses/` 中发现正式适配器。保留在 `examples/` 的示例不会进入年度汇总。
