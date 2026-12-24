# 贡献 Token Rewind

[English](CONTRIBUTING.en.md)

命令行默认使用中文（`--lang zh`），添加 `--lang en` 可导出英文版。英文版的文件名为 `wrapped-YYYY-en.json`、`wrapped-YYYY-en.md` 和 `wrapped-YYYY-shell-pixel-en.png`。同一年度的中英文文件可放在同一目录。每档价格只登记一次。中文显示人民币，英文显示美元，换算共用一个汇率。

从项目根目录运行下列命令。日常开发使用 Python 3.11+ 和合成数据，不需要真实会话。

```sh
python3 -B -m token_rewind --list
python3 -B -m token_rewind --from-summary examples/report.json --out wrapped/demo
python3 -B -m unittest discover
```

## 先选目录

```text
token-rewind/
├── harnesses/                  每个助手一个包
│   ├── codex/                  adapter.py、测试和计量说明
│   ├── _shared/                多个助手共用的格式解析
│   └── detection_only.json     只检测安装的工具
├── templates/                  每种风格一个包
│   └── shell_pixel/            renderer.py、海报布局、素材、预览和测试
├── pricing/                    每家 API 服务商一个目录
│   └── openai/                 provider.json、rates.csv
├── sponsors/                   每位赞助商一个数据目录
│   └── ucloud/                 sponsor.json、qr.txt
├── token_rewind/               命令行、扩展发现、汇总和字段定义
├── examples/                   合成报告、最小适配器和收据模板
├── tests/                      跨组件测试和公共测试工具
├── docs/                       跨来源的统计口径与补录指南
├── scripts/                    兼容入口和二维码开发工具
├── agents/                     技能展示信息
└── SKILL.md                    技能调用说明
```

[命令行](token_rewind/cli.py)从[目录索引](token_rewind/catalog.py)获取候选项。每个助手向 [EventSink](token_rewind/contracts.py) 提交增量，[采集器](token_rewind/collect.py)隔离各助手的异常，[统计层](token_rewind/metrics.py)生成一份 Report。Markdown 按汇总中的模型标识查询本地价格，模板只消费汇总。赞助信息在绘图时独立传入。

- `--list` 只查看项目目录及检测配置。
- `--only` 限定需要加载的助手。`--summary-only` 跳过模板与赞助选择。
- `--from-summary` 从已有 JSON 出发，不加载助手代码，也不读取本机日志。
- 目录 ID 由小写字母开头，之后可用小写字母、数字和下划线。自动发现只检查项目中约定的目录。示例、`_shared` 和符号链接不作为扩展加载。

## 接入一个助手

复制 [example_agent](examples/example_agent/README.md)，用两行虚构记录跑通本地验证。预期总量为 40 tokens，其中缓存读取 12，另有 1 个主会话和 1 个子会话。

```sh
cp -R examples/example_agent harnesses/example_agent
mkdir -p wrapped/fixture/.example/usage
cp examples/example_agent/sample.jsonl wrapped/fixture/.example/usage/
python3 -B -m token_rewind --only example_agent --year 2025 --home wrapped/fixture --out wrapped/example
python3 -B -m unittest harnesses.example_agent.test_adapter
```

把目录和 `adapter.py` 里的 `ID` 同步改为新助手 ID，更新展示名 `NAME`。实现 `scan(home, sink)`，仅在可信的本地位置读日志或用只读模式打开数据库。

- `home` 是用户目录的 Path。检测到数据源时调用 `sink.found()`。可省略 COMMANDS 和 MARKERS。它们只用来判断程序或配置是否存在，本机检测不会启动助手。仅希望检测存在时，在 [检测清单](harnesses/detection_only.json) 添加一项即可。若将来有同名适配器，优先用适配器。
- 每个已去重的事件调用 `sink.emit(session, timestamp, tokens=None, model=None, *, child=False, active=True, cached=None)`。时间使用带时区的 ISO 8601、aware datetime 或 Unix 秒数，毫秒先除以 1000。统一由统计层筛选时区和年度。使用明确角色与标志区分子代理、用户会话及后台作业。
- 可选的 `split=TokenSplit(uncached, cached, output, cache_write)` 提供单次请求的费用分项。四项之和必须等于 `tokens`，输入含缓存时先扣除重叠。仅有跨请求累计值或口径不清时省略 `split`。分档见 [tiers.py](token_rewind/tiers.py)，累计和换算见 [cost.py](token_rewind/cost.py)。
- `session` 是助手内稳定的字符串标识。只保留在进程内。一次调用的 `tokens` 是已经合并输入和输出的非负整数增量。缺少计量时传 `None`。缓存读取若已包含在总量里，用 `cached` 标记其子集。不要再加一次。先处理累计快照、回退、分叉与重复归档，之后再上报。不要拿上下文长度、配额、模型窗口或磁盘大小估算。
- `child=True` 会保留消耗但排除主会话排行和活跃时间。`active=False` 适用于只有用量的检查点。`model` 应来自实际请求或响应。只保留可核实的标识。
- `sink.note("静态口径说明")` 和 `sink.skip("静态原因", n=1)` 会进入报告。不要把日志正文、文件名、会话 ID、账号、原始异常或用户输入带进提示。数据库使用只读查询。不要访问验证令牌或远端服务。
- 适配器和模板是可执行的 Python 源码，只安装审核过的贡献。日志内容始终视作数据，不用它拼接命令、路径或模块名。

将测试放在新助手自己的 `test_adapter.py` 中。共享测试工具 [Recorder](tests/helpers.py) 可直接检查事件。为去重、损坏记录、时间边界、缺失用量写断言。用 README 解释路径、版本、用量字段、去重依据、已知局限和上游资料，补上[索引](harnesses/README.md)。

## 为助手添加账号补录

本机 `adapter.py` 始终离线。账号补录放在可选的 `harnesses/<id>/account.py` 中。参照 [OpenCode](harnesses/opencode/account.py) 和[合并逻辑](token_rewind/accounts.py)。

- 如需自动补录，实现 `auto_available(*, detected: bool) -> bool`。`detected` 表示本机是否检测到该助手。模块加载和此函数只做本机检查，禁止联网。未实现该函数时，只有用户通过 `--account` 指定该助手才查询。
- 实现 `fetch(year, now, tz) -> dict[str, int]`，返回个人每日用量，键为 `YYYY-MM-DD`，值为非负整数。用 `DAY_BASIS` 声明日期口径，`local` 为报告时区，`utc` 为 UTC，`service` 为服务原始日期。由核心去重，不伪造会话事件。
- 仅用已有的只读访问权限，限定单个用户和助手，设置超时。禁止自动登录、变更权限、上传本机记录或输出凭据。失败用 `AccountError` 返回 `auth`、`unsupported`、`invalid` 或 `unavailable`。
- 在 `test_account.py` 中模拟请求，覆盖身份过滤、日期边界和异常响应。在[补录指南](docs/accounts.md)中提供官方链接、所需权限和限制。

## 添加海报或赞助商

- 从[收据模板](examples/example_poster/README.md)起步，复制到 `templates/my_style/`。入口 `renderer.py` 中的 `render` 生成一张 1080 × 1920 的 PNG。用 `--template my-style` 检查效果。完整约定和预览见[模板目录](templates/README.md)。
- [赞助商目录](sponsors/README.md)只放文案、链接和预生成的二维码。新增赞助商无需修改模板。用 `--sponsor ucloud` 指定要预览的品牌，换成自己的 ID 检查新素材，再用 `--no-sponsor` 检查无赞助排版。

## 维护模型单价

按[价格目录说明](pricing/README.md)新增或更新供应商。每家独立维护 CSV 和官方来源，核对分档边界与缓存读取单位。用 `python3 -B -m unittest tests.test_pricing` 验证后运行一次 `--prices`。

## 提交前

涉及用户可见的文案时，从 [token_rewind.i18n](token_rewind/i18n.py) 导入 `text`，用 `text(中文, 英文)` 选择文案后再插入变量。测试可在 `with language("en"):` 中检查英文输出，退出后自动恢复。JSON 字段名、模型 ID 和目录 ID 保持稳定。检查[英文海报](templates/shell_pixel/previews/overview-en.png)时也要确认长标签没有溢出。

运行 `make test`。若没有 Make，直接运行 `python3 -B -m unittest discover`。[目录检查](tests/test_extensions.py)核对入口、说明、测试及赞助素材，[集成测试](tests/test_catalog.py)将示例复制到临时项目并运行完整命令。贡献内容仅使用可公开的合成数据。检查新增资源的许可及链接，切勿提交真实日志或私人报告。

## 参考实现

- [ccusage 的适配器](https://github.com/ccusage/ccusage/blob/main/rust/adapters/README.md)展示了如何按来源组织独立实现与共享解析器。这里把各自的路径、口径和测试也放到同一目录。
- [Tokscale 的注册检查](https://github.com/junhoyeo/tokscale/blob/main/CONTRIBUTING.md#registry-enforcement)启发了自动化检查。这里由目录发现扩展，再验证实现是否符合接口约定。
- [MkDocs 的主题开发指南](https://www.mkdocs.org/dev-guide/themes/)使用固定入口和主题自有素材。这里每个模板通过 `renderer.py` 读取相同的汇总结构。
