# Sponsors

[简体中文](README.md)

Each sponsor has a directory containing data files only. [UCloud AstraFlow](https://www.ucloud.cn/site/active/astraflow-credit) provides an example of the [copy and URL](ucloud/sponsor.json) and the [QR matrix](ucloud/qr.txt).

For each export, a template with sponsor support picks one eligible sponsor with equal probability. The sponsor appears only in the poster footer. If no valid assets are available, the charts expand into the space. Use `--no-sponsor` to hide the entire section or `--sponsor ucloud` for a fixed preview. The selection uses no profile data. JSON and Markdown reports omit sponsorship information.

## Localize the copy

The default language is Chinese (`--lang zh`). Use `--lang en` to check the [English poster](../templates/shell_pixel/previews/overview-en.png). The English PNG has an `-en` suffix, so you can compare both versions in one directory.

Keep the original copy in `sponsor.json` and optionally add `translations.en`. English exports use the original text for each field without a translation. Both languages share the same URL and QR matrix.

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

Only `name`, `slogan` and `action` are allowed in `translations.en`. Use a nonempty, printable line for each. Invalid values or additional fields such as `url` or `enabled` cause English exports to skip that sponsor. Chinese exports ignore translations. Copy changes alone require no QR update.

## Add or update a sponsor

1. Create a lowercase directory such as `sponsors/my_brand/`. Copy [sponsor.json](ucloud/sponsor.json) and set the brand name, public HTTPS URL, slogan and scan prompt. Set `"enabled": false` to pause a campaign.
2. The slogan accepts `{year}` and `{next_year}` based on the report year. Keep the copy short. For Chinese, aim for at most 8 characters in the name, 8 in the scan prompt and 16 full-width characters in the slogan. State eligibility requirements such as new customers only. Verify amounts and deadlines before including them.
3. Regenerate `qr.txt` locally. Only maintainers updating QR codes need the `qrcode` development package.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install qrcode
.venv/bin/python scripts/build_qr.py sponsors/my_brand/sponsor.json
.venv/bin/python scripts/build_qr.py --check sponsors/my_brand/sponsor.json
python3 -B -m token_rewind --from-summary examples/report.json --sponsor my_brand --out wrapped/demo
python3 -B -m token_rewind --from-summary examples/report.json --sponsor my_brand --lang en --out wrapped/demo
```

4. The optional `qr_correction` field selects L, M, Q or H error correction. The default is M. A lower level can fit a URL into fewer modules but tolerates less damage. Regenerate the matrix after changing the level.
5. Inspect the footer in both languages. Scan the rendered code and verify its final destination. Commit `sponsor.json` and `qr.txt` together. Use a fixed public campaign URL without user information, session IDs or tracking redirects.

The first line of the matrix file stores the destination URL. Each subsequent line encodes a row of black and white modules. The renderer uses integer scaling with a four-module quiet zone. Automatic selection skips malformed matrices and URL mismatches with a warning. After a URL change, regenerate the matrix and run `--check`. Verify the decoded destination when reviewing contributions, even if the first line looks correct.
