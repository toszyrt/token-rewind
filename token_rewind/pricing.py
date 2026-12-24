"""Offline standard text API prices per million tokens, independent of usage totals."""

import csv
import json
import re
import sys
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlparse

from .catalog import ROOT
from .i18n import english, text

DIRECTORY = ROOT / "pricing"
COLUMNS = ["model", "tier", "input", "cached_input", "output"]
FOLDER = re.compile(r"[a-z0-9][a-z0-9_.+-]*")
ID = re.compile(r"[a-z0-9][a-z0-9_.:+-]*(?:/[a-z0-9][a-z0-9_.:+-]*)?")


@dataclass(frozen=True)
class Rate:
    model: str
    tier: str
    input: Decimal
    cached_input: Decimal | None
    output: Decimal
    provider: str
    checked_on: str
    source: str
    currency: str
    region: str


def _price(value: str) -> Decimal:
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError("Expected an unsigned decimal price")
    return Decimal(value)


def _provider(folder: Path) -> dict[str, list[Rate]]:
    """Load a provider completely before publishing any model or alias."""
    meta = folder / "provider.json"
    table = folder / "rates.csv"
    if meta.is_symlink() or table.is_symlink():
        raise ValueError("Unexpected price data link")
    data = json.loads(meta.read_text(encoding="utf-8"))
    name, checked, source = data["name"], data["checked_on"], data["source"]
    currency, region = data.get("currency", "USD"), data.get("region", "Global")
    if currency not in ("USD", "CNY") or not isinstance(region, str) or not region.strip():
        raise ValueError("Check currency and region")
    date.fromisoformat(checked)
    url = urlparse(source)
    if url.scheme != "https" or not url.hostname or not name.strip():
        raise ValueError("Expected a provider name and an official HTTPS source")
    models: dict[str, list[Rate]] = {}
    with table.open(encoding="utf-8-sig", newline="") as file:
        rows = csv.reader(file, strict=True)
        if next(rows, None) != COLUMNS:
            raise ValueError("Incorrect price columns")
        for model, tier, uncached, cached, output in rows:
            if not ID.fullmatch(model) or not tier.strip() or "|" in tier:
                raise ValueError("Invalid model or tier")
            rates = models.setdefault(model, [])
            if any(rate.tier == tier for rate in rates):
                raise ValueError("Duplicate model and tier")
            rates.append(
                Rate(
                    model,
                    tier,
                    _price(uncached),
                    _price(cached) if cached else None,
                    _price(output),
                    name,
                    checked,
                    source,
                    currency,
                    region,
                )
            )
    if not models:
        raise ValueError("Empty price table")
    canonical = set(models)
    for alias, model in data.get("aliases", {}).items():
        if not ID.fullmatch(alias) or alias in models or model not in canonical:
            raise ValueError("Aliases must point directly to one model in the table")
        models[alias] = models[model]
    return models


def load_prices(directory: Path | None = None, *, strict: bool = False) -> dict[str, list[Rate]]:
    """Avoid blocking report export if a community-contributed table is malformed."""
    root = directory if directory is not None else DIRECTORY
    prices: dict[str, list[Rate]] = {}
    if not root.is_dir() or root.is_symlink():
        return prices
    for folder in sorted(root.iterdir()):
        if folder.is_symlink() or not folder.is_dir() or not FOLDER.fullmatch(folder.name):
            continue
        try:
            incoming = _provider(folder)
            if prices.keys() & incoming.keys():
                raise ValueError("Model or alias listed by multiple providers")
            prices.update(incoming)
        except (
            OSError,
            ValueError,
            KeyError,
            TypeError,
            AttributeError,
            csv.Error,
            InvalidOperation,
            RecursionError,
        ) as exc:
            if strict:
                raise ValueError(f"Invalid prices in {folder.name}") from exc
            print(
                text(
                    f"跳过无效价目表 pricing/{folder.name}，请检查配置和费率。",
                    f"Skipped invalid pricing/{folder.name}. Check the metadata and rates.",
                ),
                file=sys.stderr,
            )
    return prices


# Translate the bounded labels used by the checked-in CSVs. Keep the numeric bounds intact.
_EN = {
    "中国内地（北京）": "Beijing",
    "中国内地": "Mainland China",
    "国际站": "International",
    "美国东部 us-east-1": "us-east-1",
    "智谱 AI": "Zhipu AI",
    "仅老用户": "Existing customers",
    "需联系销售": "Contact sales",
    "美国": "US",
    "全球": "Global",
    "标准": "Standard",
    "历史": "Historical",
    "非思考": "Non-thinking",
    "思考": "Thinking",
    "显式缓存": "Explicit cache",
    "隐式缓存": "Implicit cache",
    "输入": "Input",
    "输出": "Output",
    "且": "and ",
    "高峰": "Peak",
    "低峰": "Off-peak",
    "截至": "Through ",
    "·": " / ",
}
_ZH = {"Mainland China": "中国内地", "Global": "全球", "Guangzhou": "广州"}


def _label(value: str) -> str:
    if not english():
        return _ZH.get(value, value)
    for key, translated in _EN.items():
        value = value.replace(key, translated)
    return re.sub(r"([≤≥<>])", r" \1 ", value)


def exchange_rate() -> tuple[Decimal, str, str] | None:
    """One offline quote for both directions. Keep source prices if it is missing."""
    try:
        path = DIRECTORY / "fx.json"
        if path.is_symlink():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        date.fromisoformat(data["date"])
        quote = _price(str(data["cny_per_usd"]))
        source = urlparse(data["source"])
        if quote and source.scheme == "https" and source.hostname:
            return quote, data["date"], data["source"]
    except (
        OSError,
        ValueError,
        KeyError,
        AttributeError,
        TypeError,
        InvalidOperation,
        RecursionError,
    ):
        pass
    return None


def _amount(value: Decimal | None, multiplier: Decimal | None) -> str:
    if value is None:
        return "—"
    if multiplier is None or not value:
        return str(value)
    amount = value * multiplier
    # Use six significant digits to avoid rounding a small cache hit price to zero.
    return format(round(amount, 5 - amount.adjusted()).normalize(), "f")


def price_table(models=None) -> str:
    """Localize the same price rows, converting only the displayed amounts."""
    prices = load_prices()
    if models is None:
        models = [key for key, rows in prices.items() if rows[0].model == key]
    lines = [
        text(
            "## API 参考单价（人民币 / 百万文本 tokens）",
            "## API prices in USD per million text tokens",
        ),
        "",
        text(
            "| 模型 | 区域 | 档位 | 币种 | 未缓存输入 | 输入缓存命中 | 输出 | 来源与核对日期 |",
            "| Model | Region | Tier | Currency | Uncached input | Cached input | Output | Source and check date |",
        ),
        "|---|---|---|---|---:|---:|---:|---|",
    ]
    target = text("CNY", "USD")
    fx = exchange_rate()
    needs_fx = False
    for key in dict.fromkeys(model.strip().lower() for model in models):
        label = f"`{key}`" if ID.fullmatch(key) else text("未识别型号", "Unknown model")
        rates = prices.get(key)
        if not rates:
            lines.append(f"| {label} | — | {text('未收录', 'Not listed')} | — | — | — | — | — |")
            continue
        if key != rates[0].model:
            label += f" → `{rates[0].model}`"
        for rate in rates:
            currency = target
            multiplier = None
            if rate.currency != target:
                needs_fx = True
                if fx:
                    currency += "†"
                    multiplier = fx[0] if target == "CNY" else 1 / fx[0]
                else:
                    currency = rate.currency
            amounts = " | ".join(
                _amount(v, multiplier) for v in (rate.input, rate.cached_input, rate.output)
            )
            source = f"[{_label(rate.provider)}]({rate.source}) {rate.checked_on}"
            lines.append(
                f"| {label} | {_label(rate.region)} | {_label(rate.tier)} | {currency} | {amounts} | {source} |"
            )
    if needs_fx and fx:
        quote, checked, url = fx
        lines += [
            "",
            text(
                f"† 按[中国外汇交易中心 {checked} 中间价]({url})换算，1 美元 ≈ {quote} 元人民币。",
                f"† Converted at 1 USD ≈ {quote} CNY using the [CFETS reference rate for {checked}]({url}).",
            ),
        ]
    elif needs_fx:
        lines += [
            "",
            text(
                "汇率不可用，已保留原币，请按币种列读表。",
                "Exchange rate unavailable. Check the currency column for original prices.",
            ),
        ]
        lines[0] = text(
            "## API 参考单价（每百万文本 tokens）", "## API prices per million text tokens"
        )
    lines.extend(
        [
            "",
            text(
                "输入按单次请求分档。箭头指向查价所用基础型号。破折号表示无报价或未匹配。",
                "Input tiers apply per request. Arrows identify lookup aliases. A dash means the rate is unavailable.",
            ),
            text(
                "按表中区域和日期列示，缓存写入、存储和工具费用另计。年度用量无法直接换算为账单。",
                "Rates depend on region and date. Cache writes, storage and tools may cost extra. Annual token totals alone cannot determine your bill.",
            ),
        ]
    )
    if not prices:
        lines += ["", text("未找到可用的本地价目表。", "No local pricing data available.")]
    return "\n".join(lines)
