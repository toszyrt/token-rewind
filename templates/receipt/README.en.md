# Receipt

[简体中文](README.md)

`receipt` turns an annual report into a 1080 × 1920 retro thermal receipt complete with serrated paper edges, an itemized model list, prompt cache hit rate, reading-scale equivalence, a bold API total stamp, a compact yearly heatmap, and a deterministic pixel barcode — rendered with pure Python stdlib and zero external dependencies.

<p>
  <img src="previews/overview-en.png" width="320" alt="Receipt annual poster preview">
</p>

## Usage

```sh
python3 -B -m token_rewind --lang en --template receipt
python3 -B -m token_rewind --lang en --from-summary examples/report.json --template receipt --out wrapped/demo
```
