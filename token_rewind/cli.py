"""Collect a local coding year or render a previously exported aggregate."""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import cast
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from . import sponsors
from .accounts import coverage_line, has_history
from .awards import award
from .catalog import Catalog
from .collect import collect
from .contracts import Report, SponsoredTemplate
from .cost import cost_label
from .diagnostics import localize_report
from .i18n import LANGUAGES, language, text
from .markdown import amount, markdown, source_label
from .pricing import price_table
from .terminal import render_terminal


def _parser(catalog: Catalog) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=text(
            "统计 AI 编程年报，默认用已配置的账号补录本机缺失的日期。",
            "Create a coding report. Configured accounts fill missing dates by default.",
        ),
        add_help=False,
        allow_abbrev=False,
    )
    parser.add_argument(
        "-h", "--help", action="help", help=text("显示本页帮助", "show this help and exit")
    )
    parser.add_argument(
        "--lang",
        choices=LANGUAGES,
        default="zh",
        help=text("输出语言，默认中文", "output language (default: zh)"),
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help=text("只列出扩展，不扫描", "list extensions without scanning"),
    )
    parser.add_argument(
        "--prices",
        nargs="*",
        metavar="MODEL",
        help=text(
            "查看全部、指定模型或 --from-summary 汇总中的 API 参考价",
            "show local API prices for all models, named models or --from-summary",
        ),
    )
    parser.add_argument(
        "--out",
        type=Path,
        help=text("输出目录", "output directory"),
    )
    scan = parser.add_argument_group(text("数据来源", "data sources"))
    scan.add_argument(
        "--year",
        type=int,
        help=text("统计年份，默认为今年", "local calendar year (default: current)"),
    )
    scan.add_argument(
        "--tz",
        help=text(
            "IANA 时区，如 Asia/Shanghai，默认使用本地时区",
            "IANA timezone, e.g. Asia/Shanghai (default: system local)",
        ),
    )
    scan.add_argument(
        "--home",
        type=Path,
        help=text("样例或离线用户目录", "profile root for fixtures or offline copies"),
    )
    scan.add_argument(
        "--only",
        nargs="+",
        choices=catalog.source_ids(),
        help=text("仅统计指定助手", "limit sources"),
    )
    scan.add_argument(
        "--summary-only",
        action="store_true",
        help=text("只导出 JSON 和 Markdown", "write JSON and Markdown only"),
    )
    access = scan.add_mutually_exclusive_group()
    access.add_argument(
        "--offline",
        action="store_true",
        help=text(
            "仅用本机记录和导入文件，跳过所有账号查询",
            "skip all account queries and use only local data and files",
        ),
    )
    access.add_argument(
        "--account",
        action="extend",
        nargs="+",
        default=[],
        choices=tuple(catalog.accounts()),
        help=text(
            "只查询指定助手的账号，替代自动选择",
            "query only the named accounts instead of automatic selection",
        ),
    )
    scan.add_argument(
        "--history",
        action="append",
        nargs=2,
        default=[],
        metavar=("HARNESS", "FILE"),
        help=text(
            "离线补录指定助手的旧年报 JSON 或 date,tokens CSV",
            "fill missing days offline from an earlier report or date,tokens CSV",
        ),
    )
    draw = parser.add_argument_group(text("海报", "poster"))
    draw.add_argument(
        "--from-summary",
        type=Path,
        help=text(
            "使用已有 JSON 重绘海报，无需重新扫描", "render a prior JSON locally without rescanning"
        ),
    )
    draw.add_argument(
        "--template",
        default="shell-pixel",
        choices=(*catalog.templates, "all"),
        help=text(
            "选择海报模板，传 all 一次生成全部风格",
            "select a poster template, or 'all' to render every style",
        ),
    )
    draw.add_argument(
        "--terminal",
        action="store_true",
        help=text(
            "在终端打印彩色像素年报卡片与热力图",
            "print a color terminal card with a compact yearly heatmap",
        ),
    )
    # Older scripts may still request the now-standard single poster.
    draw.add_argument("--single", action="store_true", help=argparse.SUPPRESS)
    group = draw.add_mutually_exclusive_group()
    group.add_argument(
        "--no-sponsor",
        action="store_true",
        help=text("隐藏赞助信息（默认已关闭）", "omit sponsor footer (off by default)"),
    )
    group.add_argument(
        "--sponsor",
        metavar="ID",
        help=text(
            "显示指定赞助商页脚（默认无赞助）",
            "show a specific sponsor footer (off by default)",
        ),
    )
    return parser


def _load(path: Path) -> Report:
    try:
        report = json.loads(path.expanduser().read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        raise ValueError(text("无法读取 JSON 汇总文件", "Could not read summary JSON")) from exc
    if (
        not isinstance(report, dict)
        or report.get("schema") != 1
        or type(report.get("year")) is not int
        or not Report.__required_keys__ <= report.keys()
    ):
        raise ValueError(
            text(
                "需要 Token Rewind 格式版本 1 的汇总文件",
                "Expected a Token Rewind schema 1 summary",
            )
        )
    return report


def _account_selection(args: argparse.Namespace) -> tuple[str, ...] | None:
    if args.account:
        return tuple(dict.fromkeys(args.account))
    if args.offline or args.home is not None or args.history:
        return ()
    return None


def _report(args: argparse.Namespace, catalog: Catalog) -> Report:
    if args.from_summary:
        if args.only or args.year is not None or args.tz or args.home or args.summary_only:
            raise ValueError(
                text(
                    "--from-summary 可搭配海报选项、--lang 和 --out",
                    "--from-summary accepts poster options, --lang and --out",
                )
            )
        return _load(args.from_summary)
    try:
        tz = ZoneInfo(args.tz) if args.tz else None
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(
            text(
                "无效时区，请使用 IANA 时区或省略 --tz。",
                "Unknown timezone. Use an IANA zone or omit --tz for local time.",
            )
        ) from exc
    now = datetime.now().astimezone(tz)
    home = (args.home or Path.home()).expanduser().resolve()
    if not home.is_dir():
        raise ValueError(text("找不到用户目录", "Profile directory not found"))
    if args.year is not None and not 1000 <= args.year <= 9999:
        raise ValueError(text("请使用四位数年份", "Expected a four-digit year"))
    return collect(
        home,
        args.year or now.year,
        tz,
        now,
        args.only,
        catalog=catalog,
        accounts=_account_selection(args),
        histories=dict(args.history),
    )


def _summary(report: Report, out: Path) -> None:
    stem = out / f"wrapped-{report['year']}{text('', '-en')}"
    stem.with_suffix(".json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    stem.with_suffix(".md").write_text(markdown(report), encoding="utf-8")


def _status(report: Report, *, saved: bool = False) -> None:
    print(
        f"{report['year']} · {amount(report['tokens'])} tokens · "
        + text(
            f"{report['sessions']} 主会话 · {report['model_count']} 个模型",
            f"Main sessions {report['sessions']} · Models {report['model_count']}",
        )
    )
    badge = award(report)
    if report["first_date"]:
        print(badge.label)
    if cost := cost_label(report):
        value, _ = cost
        label = (
            text("本机 API 开销估算", "Estimated local API cost")
            if has_history(report)
            else text("API 总开销估算", "Estimated API cost")
        )
        print(f"{label} {value}")
    elif report["tokens"]:
        print(
            text(
                "API 开销无法估算，请核对日志分项、模型单价与汇率。旧版汇总需要重新扫描。",
                "API cost unavailable. Check usage, rates and currency conversion. Rescan older summaries.",
            )
        )
    for source in report["sources"]:
        if "account" in source:
            if source["account"]["basis"] == "file":
                origin = text("导入文件", "File import")
            elif saved:
                origin = text("已保存的账号记录", "Saved account data")
            else:
                origin = text("账号查询", "Account lookup")
            print(f"{source['name']}  {origin} · {coverage_line(source)}")
        if source["status"] != "absent":
            print(f"{source['name']}  {source_label(source)}  {amount(source['tokens'])} tokens")
        for reason, n in source["skipped"].items():
            print(f"  {reason} (×{n})", file=sys.stderr)


def _poster(report: Report, out: Path, args: argparse.Namespace, catalog: Catalog) -> None:
    if not report["first_date"]:
        print(
            text(
                "未发现该年度可统计的活动，未生成海报。",
                "No activity found for this year. No poster was created.",
            ),
            file=sys.stderr,
        )
        return
    selected = tuple(catalog.templates) if args.template == "all" else (args.template,)
    for key in selected:
        if key not in catalog.templates:
            raise ValueError(
                text(
                    "找不到指定模板，请用 --list 查看可用模板。",
                    "Template missing. Use --list to see available templates.",
                )
            )
    loaded = [(key, catalog.template(key)) for key in selected]
    if args.sponsor and not any(getattr(t, "SUPPORTS_SPONSOR", False) for _, t in loaded):
        raise ValueError(text("此模板没有赞助位", "This template has no sponsor placement"))

    chosen = None
    if args.sponsor:
        chosen = sponsors.choose(report["year"], args.sponsor)
    for key, template in loaded:
        target = out / f"wrapped-{report['year']}-{key}{text('', '-en')}.png"
        if chosen is not None and getattr(template, "SUPPORTS_SPONSOR", False):
            cast(SponsoredTemplate, template).render(report, target, sponsor=chosen)
        else:
            template.render(report, target)
        print(target)


def main(argv=None):
    # Select the language before formatting help, even for --help --lang en.
    selector = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    selector.add_argument("--lang", choices=LANGUAGES, default="zh")
    options, _ = selector.parse_known_args(argv)
    with language(options.lang):
        return _run(argv)


def _run(argv):
    catalog = Catalog.discover()
    parser = _parser(catalog)
    args = parser.parse_args(argv)
    if args.account or args.history:
        names = [key for key, _ in args.history]
        if args.list or args.from_summary or args.prices is not None:
            parser.error(text("补录仅可用于扫描。", "History options require a scan."))
        if len(names) != len(set(names)) or set(names) & set(args.account):
            parser.error(
                text("每个助手只选一个补录来源。", "Choose one history source per harness.")
            )
        if not set(names + args.account).issubset(args.only or catalog.source_ids()):
            parser.error(
                text("请检查助手 ID 与 --only 范围。", "Check the harness ID and --only selection.")
            )
        if any(not Path(path).expanduser().is_file() for _, path in args.history):
            parser.error(text("找不到补录文件。", "Missing history file."))
    if args.prices is not None:
        if (
            args.list
            or args.year is not None
            or args.tz
            or args.home
            or args.only
            or args.summary_only
            or args.sponsor
            or args.no_sponsor
        ):
            parser.error(
                text(
                    "--prices 可搭配 --lang、模型 ID 或 --from-summary",
                    "--prices accepts --lang, model IDs or --from-summary",
                )
            )
        if args.from_summary and args.prices:
            parser.error(
                text(
                    "--prices 仅能选择汇总文件或模型 ID 其中一项",
                    "Choose either a summary or model IDs for --prices",
                )
            )
        try:
            names = _load(args.from_summary)["models"] if args.from_summary else args.prices or None
            if args.from_summary and not isinstance(names, dict):
                raise ValueError(text("汇总文件缺少有效的模型用量表", "Expected a model usage map"))
            print(price_table(names))
        except ValueError as exc:
            parser.error(str(exc))
        return
    if args.list:
        print(text("计量适配器  ", "Adapters  ") + "  ".join(catalog.harnesses))
        print(text("账号补录  ", "Account providers  ") + "  ".join(catalog.accounts()))
        print(text("本机仅检测  ", "Local detection only  ") + "  ".join(catalog.detection_only()))
        print(text("模板  ", "Templates  ") + "  ".join(catalog.templates))
        print(text("赞助商  ", "Sponsors  ") + "  ".join(sponsors.discover()))
        return
    try:
        report = localize_report(_report(args, catalog))
        out = (args.out or Path.cwd() / "wrapped").expanduser().resolve()
        if (args.account or args.history) and args.out is None:
            out /= "combined"
        out.mkdir(parents=True, exist_ok=True)
        if not args.from_summary:
            _summary(report, out)
        if (
            not args.from_summary
            and _account_selection(args) is None
            and not any("account" in s for s in report["sources"])
        ):
            print(
                text(
                    "账号查询 · 未发现可自动查询的来源，仅使用本机数据",
                    "Account lookup · no eligible sources, using local records only",
                )
            )
        _status(report, saved=bool(args.from_summary))
        if args.terminal and report["first_date"]:
            print()
            print(render_terminal(report))
        if not args.summary_only:
            _poster(report, out, args, catalog)
    except ValueError as exc:
        parser.error(str(exc))
