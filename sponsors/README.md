# 赞助商

[English](README.en.md)

海报默认使用中文（`--lang zh`），预览时加 `--lang en` 可检查[英文版](../templates/shell_pixel/previews/overview-en.png)。中英文海报分别使用独立文件名。

每个赞助商一个目录，只有数据文件。示例为 [UCloud 星图](https://www.ucloud.cn/site/active/astraflow-credit) 的[文案与链接](ucloud/sponsor.json)和[二维码矩阵](ucloud/qr.txt)。

支持赞助的模板每次导出从可用目录中等概率抽取一位，仅在海报页脚展示。没有可用素材时隐藏整个赞助区，图表自动延展。可用 `--no-sponsor` 关闭赞助，或用 `--sponsor ucloud` 固定预览。选取过程不使用用户画像，汇总 JSON 和 Markdown 不写入赞助信息。

## 英文文案

在 `sponsor.json` 中保留原文，按需添加 `translations.en`。英文海报会逐项使用翻译，未翻译的字段沿用原文。两个版本共用原链接和二维码。

```json
{
  "translations": {
    "en": {
      "name": "UCloud AstraFlow",
      "slogan": "{year} done. Power up for {next_year}.",
      "action": "New user offer"
    }
  }
}
```

`translations.en` 只接受 `name`、`slogan` 和 `action`，每项必须是非空的单行文字。添加 `url`、`enabled` 等额外字段或填写无效值会让英文导出跳过该赞助商。中文导出忽略翻译。只改文案时无需重新生成二维码。

## 新增或替换

1. 在 `sponsors/` 下建一个小写目录，如 `my_brand/`。复制 [sponsor.json](ucloud/sponsor.json)，填写名称、公开 HTTPS 链接、一句文案和扫码提示。活动暂停时可设 `"enabled": false`。
2. `slogan` 里的 `{year}` 和 `{next_year}` 会按报告年度替换。建议名称不超过 8 个汉字，提示 8 字以内，整句控制在 16 个全角字宽。说明新客等领取条件，避免承诺未经核实的金额和期限。
3. 在本地重新生成 `qr.txt`。只有维护二维码时需要安装开发工具 `qrcode`，年报使用者无需安装。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install qrcode
.venv/bin/python scripts/build_qr.py sponsors/my_brand/sponsor.json
.venv/bin/python scripts/build_qr.py --check sponsors/my_brand/sponsor.json
python3 -B -m token_rewind --from-summary examples/report.json --sponsor my_brand --out wrapped/demo
python3 -B -m token_rewind --from-summary examples/report.json --sponsor my_brand --lang en --out wrapped/demo
```

4. 检查两种语言的页脚，扫描成图并比对最终地址。把 `sponsor.json` 和 `qr.txt` 一起提交。素材使用活动方的固定公开链接，不添加用户信息、会话 ID 或重定向追踪。

可选字段 `qr_correction` 指定二维码纠错级别（L、M、Q 或 H），默认为 M。较低的级别可让短链接使用更少的模块，但抗污损能力下降。更改级别需重新生成矩阵。

矩阵首行存目标地址，其余每行对应一排黑白模块。渲染器按整数倍绘制并保留四格浅色边。链接与首行不一致或矩阵格式损坏时，自动选择会跳过这个目录并给出提示。更新链接后应重新生成，并用 `--check` 核对完整矩阵。审核贡献时检查二维码实际跳转目标，不能只看首行。
