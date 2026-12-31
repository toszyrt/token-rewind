"""Translate known diagnostics in exported aggregates without opening any log files."""

import re
from collections import Counter
from copy import deepcopy

from .contracts import Report
from .i18n import english

_TASK_ZH = "按扩展任务和事件时间去重，使用请求开始时间。"
_TASK_EN = "Each task and event time counts once, using the start of the request. "

# Match whole collector messages. Third-party notes, model IDs and names stay intact.
_MESSAGES = {
    "发现程序或配置，未发现支持格式的本地会话目录。": "Found the app or its settings, but no supported local session directory.",
    "仅发现程序或目录，暂无计量适配器。": "Found the app or its directory. No usage adapter is available yet.",
    "缺少会话标识": "Missing session ID",
    "无效时间或缺少时区": "Invalid timestamp or missing time zone",
    "用量必须是非负整数": "Token count must be a nonnegative integer",
    "无法解析的 JSONL 行": "Invalid JSONL record",
    "缺少消息 ID 或时间": "Missing message ID or timestamp",
    "无法读取的会话文件": "Could not read the session file",
    "缺少共享内存文件，未计入尚未合并的 WAL 数据。": "The shared memory file was missing. Totals exclude pending changes in the SQLite write-ahead log.",
    # Antigravity
    "Antigravity 摘要库不可用，继续读取活动记录": "Antigravity summary database unavailable. Used the activity logs",
    "Antigravity 记录格式错误": "Invalid Antigravity record",
    "Antigravity 缺少步骤编号或时间": "Missing Antigravity step number or timestamp",
    "Antigravity 用量字段异常": "Invalid Antigravity usage fields",
    "Antigravity 活动记录不可读": "Could not read the Antigravity activity log",
    "桌面版和 CLI 按会话与步骤去重，Token 包括输入、缓存读取和输出。有用量的 CHECKPOINT 也计入。": "Each step counts once per session across the desktop app and CLI. Totals include "
    "input, cache reads and output, including usage from CHECKPOINT records.",
    "仅有摘要的会话按最后输入时间记录，未推算用量。": "Sessions with only a summary use the last input time. Their token counts are unknown.",
    # Claude Code
    "按助手消息 ID 去重，含缓存读写。部分版本只保存输出占位值，实际用量可能更高。": "Each assistant message ID counts once. Totals include cache reads and writes. "
    "Some versions save placeholder output counts, so actual usage may be higher.",
    # Cline and Roo Code
    "无法读取任务日志": "Could not read the task log",
    "请求时间或用量字段无效": "Invalid request time or usage fields",
    _TASK_ZH
    + "原生 Anthropic 另计缓存，其余提供方只加输入与输出。缺失 UI 日志时用助手消息时间。": _TASK_EN
    + "Native Anthropic requests include separate cache counts. Other providers "
    "contribute input and output only. Assistant message times fill gaps in the UI logs.",
    _TASK_ZH + "输入已包含缓存，日志没有模型名称。": _TASK_EN
    + "Input includes cached tokens. The logs omit model names.",
    # Codex
    "未完成或损坏的 Codex 行": "Incomplete or invalid Codex record",
    "无法识别的 Codex 用量": "Unrecognized Codex usage format",
    "含归档、子代理和代理创建的线程，排除自动审批。逐响应去重，旧版日志用累计差额，缓存和推理不重复加。": "Includes archived, subagent and agent-created threads. Excludes automatic approvals. "
    "Each response counts once. Older logs use changes in cumulative totals. "
    "Cache and reasoning tokens count only once.",
    "缺少 zstd 解压支持，请使用 Python 3.14+、zstandard 或 zstd 命令": "No zstd support. Use Python 3.14+, the zstandard package or the zstd command",
    "无法完整读取的 Codex 日志": "Could not read the full Codex log",
    "损坏的压缩日志": "Corrupt compressed log",
    # Copilot
    "无法解析的 Copilot 日志行": "Invalid Copilot record",
    "Copilot CLI 跨日或日期不明的累计差额无法分摊，未计入。": "Totals exclude changes in Copilot CLI counters that span days or lack a date.",
    "Copilot CLI 当日累计快照仅补计超出逐次用量的差额。": "Daily Copilot CLI snapshots add only the amount above the sum of individual requests.",
    "部分 Copilot CLI 会话仅有消息记录，缺少完整的输入和输出计数。": "Some Copilot CLI sessions have messages but lack complete input and output counts.",
    "部分 VS Code Copilot 请求缺少整轮计数，仅纳入完整的末次调用计数。": "When a VS Code Copilot turn lacks a total, only the last call counts, "
    "and only if its usage is complete.",
    "无法读取 Copilot CLI 文件": "Could not read the Copilot CLI file",
    "无法读取 VS Code 聊天记录": "Could not read the VS Code chat history",
    # Docker Agent
    "未发现 Docker Agent 逐条消息表，未使用会话累计数。": "No Docker Agent message table was found. Session totals were excluded.",
    "消息缺少带时区的时间": "Message lacks a timestamp with a time zone",
    "部分助手消息缺少完整用量，仅记录活动。": "Assistant messages with incomplete usage count only as activity.",
    "发现 Docker Agent 插件或目录，未发现会话数据库。": "Found the Docker Agent plugin or directory, but no session database.",
    "只计带日期的消息，含分列的缓存读写，未计会话累计量及辅助操作。": "Only dated messages count. Totals include separate cache reads and writes "
    "and exclude session totals and helper operations.",
    "Docker Agent 数据库无法只读打开或表结构不兼容": "Could not open the Docker Agent database in read-only mode or read its schema",
    # Gemini CLI
    "不支持的会话格式": "Unsupported session format",
    "按消息 ID 合并 JSON 与 JSONL，只计 tokens.total。回退对话前已产生的用量仍计入。": "Messages with the same ID across JSON and JSONL count once, using tokens.total. "
    "Rolling back a conversation keeps any usage already recorded.",
    # OpenCode
    "检测到旧版 JSON 存储，当前适配器仅支持 SQLite。": "Found legacy JSON storage. This adapter currently supports SQLite only.",
    "优先使用消息总量。旧版缺少总量且推理用量非零时，不推算该条。": "Message totals take precedence. Older messages with reasoning tokens but no total "
    "do not contribute to the token count.",
    "无法识别的 SQLite 表结构": "Unrecognized SQLite schema",
    "缺少消息时间或会话 ID": "Missing message timestamp or session ID",
    "消息表格式不兼容或读取中断": "Incompatible message table or interrupted read",
    "无法只读打开数据库或查询表结构": "Could not open the database in read-only mode or inspect its schema",
    # Pi
    "Pi 按条目 ID 与时间合并分叉副本。含明确记录的工具、摘要与额外用量。": "Pi entries with the same ID and timestamp count once across branches. Totals include "
    "recorded usage for tools, summaries and other operations.",
    "无法解析的 Pi 会话行": "Invalid Pi session record",
    "Pi 条目缺少时间": "Missing timestamp in a Pi entry",
    "无法读取 Pi 会话文件": "Could not read the Pi session file",
    # WorkBuddy
    "按模型响应的消息 ID 去重，input_tokens 含缓存读取。": "Each model response counts once per message ID. "
    "input_tokens includes cache reads.",
    # Sample adapter
    "示例记录格式无效": "Invalid example record",
    "示例文件不可读": "Could not read the example file",
}

_REVERSE = {en: zh for zh, en in _MESSAGES.items()}


def _diagnostic(message: str, to_english: bool) -> str:
    # An adapter failure contains just the exception type, never the exception text.
    if to_english:
        if match := re.fullmatch(r"适配器失败（(\w+)），该来源未计入", message):
            return f"Adapter failed ({match[1]}). Source excluded"
        return _MESSAGES.get(message, message)
    if match := re.fullmatch(r"Adapter failed \((\w+)\)\. Source excluded", message):
        return f"适配器失败（{match[1]}），该来源未计入"
    return _REVERSE.get(message, message)


def localize_report(report: Report) -> Report:
    """Return a localized copy, including when re-exporting a saved summary."""
    result = deepcopy(report)
    to_english = english()
    old, new = "系统当地时间 ", "System local time "
    if not to_english:
        old, new = new, old
    zone = result["timezone"]
    if zone.startswith(old):
        result["timezone"] = new + zone.removeprefix(old)
    for source in result["sources"]:
        source["notes"] = [_diagnostic(note, to_english) for note in source["notes"]]
        skipped = Counter()
        for reason, count in source["skipped"].items():
            skipped[_diagnostic(reason, to_english)] += count
        source["skipped"] = dict(skipped)
    return result
