"""上下文管理与自动压缩 - 借鉴 Claude Code 的四层压缩策略（简化为两级）"""

from __future__ import annotations

import json
from typing import Any

from agent.config import config


def estimate_tokens(messages: list[dict]) -> int:
    """估算消息列表的 token 数量。中文字符约 0.5 token/字，英文约 0.25 token/字"""
    total = 0
    for msg in messages:
        content = msg.get("content", "")
        if isinstance(content, str):
            text = content
        elif isinstance(content, list):
            text = json.dumps(content, ensure_ascii=False)
        else:
            text = str(content)

        chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        other_chars = len(text) - chinese_chars
        total += int(chinese_chars * 0.5 + other_chars * 0.25)

        # tool_calls 额外开销
        if "tool_calls" in msg:
            tc_text = json.dumps(msg["tool_calls"], ensure_ascii=False)
            total += int(len(tc_text) * 0.25)

    return total


def should_micro_compact(messages: list[dict]) -> bool:
    """是否需要微压缩（清除旧工具结果）"""
    tokens = estimate_tokens(messages)
    return tokens > config.max_tokens * config.micro_compact_ratio


def should_full_compact(messages: list[dict]) -> bool:
    """是否需要全压缩（摘要替换）"""
    tokens = estimate_tokens(messages)
    return tokens > config.max_tokens * config.full_compact_ratio


def micro_compact(messages: list[dict]) -> list[dict]:
    """微压缩：清除较早的工具调用结果，保留最近 N 轮"""
    if len(messages) <= 10:
        return messages

    keep_recent = 6
    compacted = []
    cutoff = len(messages) - keep_recent

    for i, msg in enumerate(messages):
        if i < cutoff and msg.get("role") == "tool":
            content = msg.get("content", "")
            if isinstance(content, str) and len(content) > 200:
                compacted.append({
                    **msg,
                    "content": "[旧工具结果已压缩]",
                })
                continue
        compacted.append(msg)

    return compacted


def build_compact_prompt(messages: list[dict]) -> str:
    """构建用于全压缩的摘要请求"""
    text_parts = []
    for msg in messages:
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        if isinstance(content, list):
            content = json.dumps(content, ensure_ascii=False)
        if role == "tool":
            tool_id = msg.get("tool_call_id", "")
            text_parts.append(f"[工具结果 {tool_id}]: {content[:500]}")
        elif role == "assistant":
            tc = msg.get("tool_calls")
            if tc:
                names = [t.get("function", {}).get("name", "?") for t in tc]
                text_parts.append(f"[助手调用工具: {', '.join(names)}]")
            if content:
                text_parts.append(f"[助手]: {content[:500]}")
        elif role == "user":
            text_parts.append(f"[用户]: {content[:500]}")

    return (
        "请简洁地总结以下对话历史的要点，保留关键决策、文件变更和未完成的任务信息。"
        "只输出摘要内容，不需要额外解释：\n\n" + "\n".join(text_parts)
    )


def full_compact(messages: list[dict], summary: str) -> list[dict]:
    """全压缩：用摘要替换旧消息，保留最近几轮"""
    keep_recent = 4
    recent = messages[-keep_recent:] if len(messages) > keep_recent else messages

    # 确保 recent 的第一条是 user 消息（维护 API 不变式）
    while recent and recent[0].get("role") not in ("user", "system"):
        recent.pop(0)

    compacted = [
        {"role": "user", "content": f"[对话历史摘要]\n{summary}"},
        {"role": "assistant", "content": "好的，我已了解之前的对话内容。请继续。"},
    ]
    compacted.extend(recent)
    return compacted
