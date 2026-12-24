# 模型 API 参考单价

[English](README.en.md)

每个模型的每个计费档只维护一份官网原价。中文按人民币显示，英文按美元显示。切换语言时，型号、地区、计费档和来源保持一致。所有查询都在本地完成。

## 查价格

从项目根目录运行。省略模型 ID 可查全表，传入已有汇总文件可只查年报中出现的型号。

```sh
python3 -B -m token_rewind --prices gpt-5.2 deepseek-flash
python3 -B -m token_rewind --lang en --prices gpt-5.2 deepseek-flash
python3 -B -m token_rewind --prices --from-summary examples/report.json
```

## 更新汇率

只需改 [fx.json](fx.json)。`cny_per_usd` 表示 1 美元可兑换的人民币元数，`date` 和 `source` 记录汇率日期及出处。美元转人民币使用乘法，人民币转美元使用除法。显示时用 † 标注换算值，最多保留六位有效数字。若汇率文件缺失或无效，程序保留原币并提示读者核对币种。

## 原价和来源

点击厂商名称查看 CSV 原价。详情中有核对日期、地区、别名及补充来源。下表统计基础型号 ID，含版本和部分历史型号，不重复计入别名和不同档位。

| 原价 CSV | 型号 ID 数 | 原币 | 来源和条件 |
|---|---:|---|---|
| [OpenAI](openai/rates.csv) | 33 | USD | [官网](https://developers.openai.com/api/docs/pricing.md) · [详情](openai/provider.json) |
| [Anthropic](anthropic/rates.csv) | 23 | USD | [官网](https://platform.claude.com/docs/en/about-claude/pricing) · [详情](anthropic/provider.json) |
| [Google](google/rates.csv) | 12 | USD | [官网](https://aistudio.google.com/docs/pricing) · [详情](google/provider.json) |
| [xAI](xai/rates.csv) | 4 | USD | [官网](https://docs.grok.com/developers/pricing) · [详情](xai/provider.json) |
| [Mistral AI](mistral/rates.csv) | 15 | USD | [官网](https://docs.mistral.ai/inference/pricing?currency=usd) · [详情](mistral/provider.json) |
| [Meta](meta/rates.csv) | 6 | USD | [官网](https://dev.meta.ai/docs/pricing-rate-limits) · [详情](meta/provider.json) |
| [Amazon](amazon/rates.csv) | 8 | USD | [官网](https://aws.amazon.com/bedrock/pricing/) · [详情](amazon/provider.json) |
| [Cohere](cohere/rates.csv) | 10 | USD | [官网](https://cohere.com/pricing) · [详情](cohere/provider.json) |
| [AI21 Labs](ai21/rates.csv) | 2 | USD | [官网](https://www.ai21.com/pricing/) · [详情](ai21/provider.json) |
| [Inception](inception/rates.csv) | 4 | USD | [官网](https://docs.inceptionlabs.ai/get-started/models) · [详情](inception/provider.json) |
| [Perplexity](perplexity/rates.csv) | 1 | USD | [官网](https://docs.perplexity.ai/docs/agent-api/models) · [详情](perplexity/provider.json) |
| [DeepSeek](deepseek/rates.csv) | 2 | CNY | [官网](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/) · [详情](deepseek/provider.json) |
| [阿里云百炼 · Qwen](qwen/rates.csv) | 66 | CNY | [官网](https://help.aliyun.com/zh/model-studio/model-pricing) · [详情](qwen/provider.json) |
| [火山方舟 · 豆包](bytedance/rates.csv) | 12 | CNY | [官网](https://docs.volcengine.com/docs/ark/model-pricing?lang=zh) · [详情](bytedance/provider.json) |
| [月之暗面 · Kimi](moonshot/rates.csv) | 7 | CNY | [官网](https://platform.kimi.com/docs/pricing/chat) · [详情](moonshot/provider.json) |
| [智谱 AI](zhipu/rates.csv) | 33 | CNY | [官网](https://docs.bigmodel.cn/cn/guide/start/pricing) · [详情](zhipu/provider.json) |
| [Z.ai 国际站](zai/rates.csv) | 6 | USD | [官网](https://docs.z.ai/guides/overview/pricing) · [详情](zai/provider.json) |
| [MiniMax](minimax/rates.csv) | 5 | CNY | [官网](https://platform.minimax.cn/docs/pricing/overview) · [详情](minimax/provider.json) |
| [小米 MiMo](xiaomi/rates.csv) | 3 | CNY | [官网](https://mimo.mi.com/docs/en-US/price/pay-as-you-go) · [详情](xiaomi/provider.json) |
| [腾讯混元](tencent/rates.csv) | 8 | CNY | [官网](https://cloud.tencent.com/document/product/1823/130055) · [详情](tencent/provider.json) |
| [百度文心](baidu/rates.csv) | 1 | CNY | [官网](https://cloud.baidu.com/doc/qianfan-docs/s/Jm8r1826a) · [详情](baidu/provider.json) |

## 读懂每一档

| 列 | 含义 |
|---|---|
| `model` | API 模型 ID，统一为小写 |
| `tier` | 单次请求的输入长度、时段、缓存方式或推理模式等适用条件 |
| `input` | 每百万未命中缓存的输入 token 单价 |
| `cached_input` | 每百万缓存命中输入 token 的读取价。空白表示没有核实到独立报价，0 表示明确免费 |
| `output` | 每百万输出 token 单价，思考 token 的归属按厂商规则 |

- 同一次请求按适用档位读表。缓存命中的部分只算读取价。显式缓存与隐式缓存各有适用条件。DeepSeek 的高峰为北京时间周一至周五 09:00–12:00 和 14:00–18:00，中国法定节假日除外。其余时间适用低峰价。[DeepSeek 时段说明](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)
- 只匹配型号和登记的别名。箭头指向查价所用的基础型号。无法匹配的 ID 显示“未收录”。旧型号的路由和报价可能已变更。
- 价格用于参考。年度总量缺少逐次请求的输入、输出与档位明细，无法还原真实账单。缓存写入、存储、工具、多媒体、批处理、优惠与订阅权益等另计。

## 贡献价格

1. 在 `pricing/<provider>/` 下放一份 [rates.csv](openai/rates.csv) 和一份 [provider.json](openai/provider.json)。以厂商公开的文本 API 价格为准，注明 `currency`（CNY 或 USD）、`region`、`checked_on` 与官网 `source`。有特殊条件时补充 `notes` 和 `extra_sources`。
2. 按上面的列顺序使用非负十进制数。每个型号和档位组合只登记一次。别名直接指向本表基础型号。跨厂商 ID 冲突、链式别名或重复档位会导致整张表被跳过。只提交公开型号。
3. 更新本页和[英文索引](README.en.md)，运行 `python3 -B -m unittest tests.test_pricing tests.test_i18n`。若新增中文档位词，请同步补充 [英文标签](../token_rewind/pricing.py)。
