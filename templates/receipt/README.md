# Receipt · 赛博小票

[English](README.en.md)

`receipt` 将年度汇总绘制成一张 1080 × 1920 的复古热敏消费小票，自带锯齿撕纸边、模型明细清单、缓存命中率、Token 趣味换算、API 等值总计红章、迷你全年热力图与唯一像素条形码。纯 Python 标准库绘制，无需任何外部依赖。

<p>
  <img src="previews/overview.png" width="320" alt="Receipt 年度小票海报预览">
</p>

## 使用方式

```sh
python3 -B -m token_rewind --template receipt
python3 -B -m token_rewind --from-summary examples/report.json --template receipt --out wrapped/demo
python3 -B -m token_rewind --from-summary examples/report.json --template receipt --lang en --out wrapped/demo
```
