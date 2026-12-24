# Model API prices

[简体中文](README.md)

Keep one original price per model and tier. English displays USD and Chinese displays CNY. Switching languages preserves the model, billing region, tier and source. Lookups work offline.

## Look up a model

Run from the project root. Omit model IDs for the full list or pass a saved summary to see the models in that report.

```sh
python3 -B -m token_rewind --lang en --prices gpt-5.2 deepseek-flash
python3 -B -m token_rewind --lang zh --prices gpt-5.2 deepseek-flash
python3 -B -m token_rewind --lang en --prices --from-summary examples/report.json
```

## Update the exchange rate

Edit only [fx.json](fx.json). The `cny_per_usd` field gives the number of yuan per US dollar. Update `date` and `source` with the reference date and URL. Multiply USD by the rate to get CNY and divide CNY by the rate to get USD. Converted values carry a † and show up to six significant digits. A missing or invalid rate triggers a warning and leaves amounts in their original currency.

## Original prices and sources

Click a provider for its original CSV. Details include the check date, region, aliases and additional sources. Counts include versioned IDs and some historical models. Each model counts once across aliases and tiers.

| Original CSV | Model IDs | Original currency | Sources and conditions |
|---|---:|---|---|
| [OpenAI](openai/rates.csv) | 33 | USD | [Official pricing](https://developers.openai.com/api/docs/pricing.md) · [Details](openai/provider.json) |
| [Anthropic](anthropic/rates.csv) | 23 | USD | [Official pricing](https://platform.claude.com/docs/en/about-claude/pricing) · [Details](anthropic/provider.json) |
| [Google](google/rates.csv) | 12 | USD | [Official pricing](https://aistudio.google.com/docs/pricing) · [Details](google/provider.json) |
| [xAI](xai/rates.csv) | 4 | USD | [Official pricing](https://docs.grok.com/developers/pricing) · [Details](xai/provider.json) |
| [Mistral AI](mistral/rates.csv) | 15 | USD | [Official pricing](https://docs.mistral.ai/inference/pricing?currency=usd) · [Details](mistral/provider.json) |
| [Meta](meta/rates.csv) | 6 | USD | [Official pricing](https://dev.meta.ai/docs/pricing-rate-limits) · [Details](meta/provider.json) |
| [Amazon](amazon/rates.csv) | 8 | USD | [Official pricing](https://aws.amazon.com/bedrock/pricing/) · [Details](amazon/provider.json) |
| [Cohere](cohere/rates.csv) | 10 | USD | [Official pricing](https://cohere.com/pricing) · [Details](cohere/provider.json) |
| [AI21 Labs](ai21/rates.csv) | 2 | USD | [Official pricing](https://www.ai21.com/pricing/) · [Details](ai21/provider.json) |
| [Inception](inception/rates.csv) | 4 | USD | [Official pricing](https://docs.inceptionlabs.ai/get-started/models) · [Details](inception/provider.json) |
| [Perplexity](perplexity/rates.csv) | 1 | USD | [Official pricing](https://docs.perplexity.ai/docs/agent-api/models) · [Details](perplexity/provider.json) |
| [DeepSeek](deepseek/rates.csv) | 2 | CNY | [Official pricing](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/) · [Details](deepseek/provider.json) |
| [Qwen](qwen/rates.csv) | 66 | CNY | [Official pricing](https://help.aliyun.com/zh/model-studio/model-pricing) · [Details](qwen/provider.json) |
| [ByteDance Ark](bytedance/rates.csv) | 12 | CNY | [Official pricing](https://docs.volcengine.com/docs/ark/model-pricing?lang=zh) · [Details](bytedance/provider.json) |
| [Moonshot AI](moonshot/rates.csv) | 7 | CNY | [Official pricing](https://platform.kimi.com/docs/pricing/chat) · [Details](moonshot/provider.json) |
| [Zhipu AI](zhipu/rates.csv) | 33 | CNY | [Official pricing](https://docs.bigmodel.cn/cn/guide/start/pricing) · [Details](zhipu/provider.json) |
| [Z.ai](zai/rates.csv) | 6 | USD | [Official pricing](https://docs.z.ai/guides/overview/pricing) · [Details](zai/provider.json) |
| [MiniMax](minimax/rates.csv) | 5 | CNY | [Official pricing](https://platform.minimax.cn/docs/pricing/overview) · [Details](minimax/provider.json) |
| [Xiaomi MiMo](xiaomi/rates.csv) | 3 | CNY | [Official pricing](https://mimo.mi.com/docs/en-US/price/pay-as-you-go) · [Details](xiaomi/provider.json) |
| [Tencent Hunyuan](tencent/rates.csv) | 8 | CNY | [Official pricing](https://cloud.tencent.com/document/product/1823/130055) · [Details](tencent/provider.json) |
| [Baidu ERNIE](baidu/rates.csv) | 1 | CNY | [Official pricing](https://cloud.baidu.com/doc/qianfan-docs/s/Jm8r1826a) · [Details](baidu/provider.json) |

## Read the tiers

| Column | Meaning |
|---|---|
| `model` | Lowercase API model ID |
| `tier` | Conditions such as input length per request, time of day, caching or reasoning mode |
| `input` | Price per million uncached input tokens |
| `cached_input` | Price per million cached input tokens read. A blank means no separate rate was verified. Zero means explicitly free |
| `output` | Price per million output tokens. Providers differ in how they count reasoning tokens |

- Use the tier that applies to each request. A cache hit incurs the read rate for that portion of input. Explicit and implicit caches may have different rates. DeepSeek peak hours are 09:00–12:00 and 14:00–18:00 Beijing time, Monday through Friday, excluding Chinese public holidays. Other times use off-peak pricing. [DeepSeek pricing](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)
- Lookups match exact IDs and listed aliases. Arrows point to the underlying model. Unmatched IDs appear as “Not listed.” Older models may have changed prices or routing.
- These are reference rates. Annual totals lack the request-level breakdown needed to reconstruct a bill. Cache writes, storage, tools, media, batch rates, promotions and subscriptions can change actual charges.

## Contribute a price

1. Add one [rates.csv](openai/rates.csv) and one [provider.json](openai/provider.json) under `pricing/<provider>/`. Use the provider's public text API prices. Record `currency` (CNY or USD), `region`, `checked_on` and the official `source`. Use `notes` and `extra_sources` for special conditions.
2. Keep the column order above and use nonnegative decimal numbers. Each model and tier pair must be unique. Map aliases directly to a base model in the same table. Cross-provider ID collisions, chained aliases or duplicate tiers cause the affected table to be skipped. Include public model IDs only.
3. Update this index and its [Chinese version](README.md). Run `python3 -B -m unittest tests.test_pricing tests.test_i18n`. Add [English labels](../token_rewind/pricing.py) for any new Chinese tier names.
