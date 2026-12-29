# Token Rewind · Token 倒带

[English](README.en.md) · [在线工坊 Playground](https://toszyrt.github.io/token-rewind/)

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-5df8cd?style=flat-square&labelColor=161d3e)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero%20(pure%20stdlib)-ffcf68?style=flat-square&labelColor=161d3e)](templates/shell_pixel/canvas.py)
[![License: MIT](https://img.shields.io/badge/license-MIT-b8a0ff?style=flat-square&labelColor=161d3e)](LICENSE)

把 **Codex、Claude Code、Antigravity、Gemini CLI、Copilot、Cline、Roo Code、OpenCode、Cursor** 等编程助手的年度用量，一键变成**夜景像素海报、赛博热敏小票、16:9 横版分享卡**与**终端彩色热力图**。

- **纯 Python 标准库，零第三方依赖**：连 1080×1920 像素图、点阵字体渲染与 PNG 编码都用原生标准库完成，无需装 Pillow / Node / 浏览器。
- **100% 本地隐私优先 & 默认纯净无广告**：日志留在你本机，不序列化会话 ID 与路径，陌生私有模型别名自动脱敏，输出 PNG 剥离元数据，默认导出无任何推广水印。
- **21 家国内外大模型精准 API 估价**：逐请求区分未缓存输入、缓存命中、输出与长度/峰谷分档，中英文共用汇率自动换算（CNY / USD）。
- **三种海报风格 + 终端卡片 + 浏览器工坊**：竖屏发朋友圈/小红书，横屏发 X/GitHub Profile，终端直接截图，网页支持拖入脱敏 JSON 开关隐私与算**订阅回本率**。

---

## 三套内置海报风格（零依赖原生输出）

<p align="center">
  <a href="templates/shell_pixel/previews/overview.png"><img src="templates/shell_pixel/previews/overview.png" width="320" alt="Shell Pixel 夜景像素海报，含称号、等级、API 估价、模型排行与全年热力图"></a>
  &nbsp;&nbsp;
  <a href="templates/receipt/previews/overview.png"><img src="templates/receipt/previews/overview.png" width="320" alt="Receipt 赛博热敏小票海报，含模型明细、缓存命中率、Token 趣味换算与条形码"></a>
</p>
<p align="center">
  <a href="templates/pixel_card/previews/overview.png"><img src="templates/pixel_card/previews/overview.png" width="656" alt="Pixel Card 16:9 横版分享卡，带动态像素猫徽章与全年热力图"></a>
</p>

> 以上示例均由[合成数据](examples/report.json)离线渲染。称号反映使用习惯，Lv.1–Lv.10 按本机可计价请求的 API 等值估价划分，实际账单以各平台为准。`pixel-card` 中的像素猫徽章会在 Lv.8 及以上自动戴上金色皇冠，并根据使用习惯附带月亮、朝阳、分身等像素彩蛋。

---

## 快速开始

### 方式一：复制一句话给你的编程助手

直接发给 Codex、Claude Code 或 Antigravity：

```text
用 https://github.com/toszyrt/token-rewind 汇总本机和已授权账号的用量，生成我今年的 AI 编程海报。
```

默认扫描本机，并用已有授权尝试联网补齐缺失日期；同一助手同一天优先本机记录，查询失败仍保留本机结果，**绝不上传本机日志**。只想纯离线统计时，在末尾加上「仅用本机记录」。

### 方式二：在终端一键运行

支持 Python 3.11+（无需安装任何第三方依赖），结果输出到 `wrapped/`（PNG 海报 + Markdown 明细 + JSON 汇总）：

```sh
# 从源码目录运行（或打包发布后用 uvx token-rewind）
python3 -B -m token_rewind                       # 生成默认夜景像素海报
python3 -B -m token_rewind --template all        # 一次生成全部 3 套风格海报
python3 -B -m token_rewind --template receipt    # 赛博热敏小票风格
python3 -B -m token_rewind --template pixel-card # 16:9 横版分享卡（适配 X / GitHub）
python3 -B -m token_rewind --terminal            # 在终端打印彩色像素年报与半块热力图
python3 -B -m token_rewind --offline             # 仅用本机记录，完全离线
```

常用组合：
- 指定年份与英文美元版：`--year 2026 --lang en`
- 仅统计特定助手：`--only codex claude_code antigravity`
- **Cursor 个人用户导入**：在 Cursor 官网 Usage 页面导出 CSV 后，直接离线合并：
  ```sh
  python3 -B -m token_rewind --history cursor /path/to/usage-events.csv
  ```
- 零日志本地试玩示例：`python3 -B -m token_rewind --from-summary examples/report.json --template all --terminal --out wrapped/demo`

### 方式三：浏览器互动工坊（零后端）

打开 [在线工坊](https://toszyrt.github.io/token-rewind/)（或直接本地双击打开 [docs/index.html](docs/index.html)）：
- 拖入本机生成的 `wrapped-2026.json`，**纯浏览器本地渲染，文件绝不上传**；
- 实时切换 3 套风格与中英文、开启**社恐隐私开关**（隐藏金额 / 匿名模型 / 隐藏收工时间）；
- 内置**订阅回本计算器**，输入年度订阅支出立即算出 API 回本倍数，一键下载高清 PNG 或复制晒图文案。

---

## 文档与扩展

[支持的 25 款助手](harnesses/README.md) · [海报模板](templates/README.md) · [账号补录与 Cursor CSV](docs/accounts.md) · [统计口径与等级](docs/metrics.md) · [21 家模型 API 单价](pricing/README.md) · [Agent Skill](SKILL.md) · [贡献指南](CONTRIBUTING.md)

[MIT 许可证](LICENSE) · [字体与素材说明](templates/shell_pixel/assets/credits.md)
