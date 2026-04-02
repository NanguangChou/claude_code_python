"""Agent 核心循环 - 借鉴 Claude Code 的 TAOR (Think → Act → Observe → Repeat) 模式"""

from __future__ import annotations

import json
from typing import Any, AsyncGenerator
from openai import AsyncOpenAI

from agent.config import config
from agent.context import (
    estimate_tokens,
    should_micro_compact,
    should_full_compact,
    micro_compact,
    full_compact,
    build_compact_prompt,
)
from agent.prompt import get_system_prompt
from agent.ui import (
    console,
    print_tool_call,
    print_tool_result,
    print_error,
    print_warning,
    print_token_usage,
    confirm_tool_execution,
    print_info,
    print_assistant_text,
)
from tools.base import registry
from memory.project import load_memory

import re

def _strip_think_tags(text: str) -> str:
    """移除深度思考模型的 <think>...</think> 标签及其内容"""
    return re.sub(r"<think>.*?</think>\s*", "", text, flags=re.DOTALL).strip()


def _create_client() -> AsyncOpenAI:
    """创建 OpenAI 兼容客户端，base_url 不拼接 /v1"""
    return AsyncOpenAI(
        base_url=config.base_url,
        api_key=config.api_key,
    )


class AgentSession:
    """Agent 会话 - 管理一次完整的对话生命周期"""

    def __init__(self):
        self.client = _create_client()
        self.messages: list[dict[str, Any]] = []
        self.total_input_tokens = 0
        self.total_output_tokens = 0

    def _get_system_prompt(self) -> str:
        memory_content = load_memory()
        return get_system_prompt(memory_content)

    async def _call_api_streaming(self) -> tuple[str, list[dict] | None]:
        """流式调用 LLM API，返回 (文本内容, 工具调用列表)"""
        system_prompt = self._get_system_prompt()
        tools = registry.to_openai_schemas()

        kwargs: dict[str, Any] = {
            "model": config.model,
            "messages": [{"role": "system", "content": system_prompt}] + self.messages,
            "temperature": config.temperature,
            "stream": True,
        }

        if tools:
            kwargs["tools"] = tools

        collected_text = ""
        collected_tool_calls: dict[int, dict] = {}
        in_think = False
        think_buffer = ""
        # 本次 API 调用的 token 用量（覆盖式记录，取最后一个 chunk 的值）
        call_input_tokens = 0
        call_output_tokens = 0

        stream = await self.client.chat.completions.create(**kwargs)

        async for chunk in stream:
            delta = chunk.choices[0].delta if chunk.choices else None
            if delta is None:
                continue

            # 收集文本，过滤 <think> 标签
            if delta.content:
                collected_text += delta.content
                token = delta.content
                think_buffer += token
                while think_buffer:
                    if in_think:
                        end_pos = think_buffer.find("</think>")
                        if end_pos != -1:
                            in_think = False
                            think_buffer = think_buffer[end_pos + 8:]
                        else:
                            think_buffer = ""
                            break
                    else:
                        start_pos = think_buffer.find("<think>")
                        if start_pos != -1:
                            before = think_buffer[:start_pos]
                            if before:
                                console.print(before, end="", highlight=False)
                            in_think = True
                            think_buffer = think_buffer[start_pos + 7:]
                        elif "<" in think_buffer and not think_buffer.endswith(">"):
                            tail_pos = think_buffer.rfind("<")
                            before = think_buffer[:tail_pos]
                            if before:
                                console.print(before, end="", highlight=False)
                            think_buffer = think_buffer[tail_pos:]
                            break
                        else:
                            console.print(think_buffer, end="", highlight=False)
                            think_buffer = ""

            # 收集工具调用
            if delta.tool_calls:
                for tc in delta.tool_calls:
                    idx = tc.index
                    if idx not in collected_tool_calls:
                        collected_tool_calls[idx] = {
                            "id": tc.id or "",
                            "type": "function",
                            "function": {"name": "", "arguments": ""},
                        }
                    if tc.id:
                        collected_tool_calls[idx]["id"] = tc.id
                    if tc.function:
                        if tc.function.name:
                            collected_tool_calls[idx]["function"]["name"] = tc.function.name
                        if tc.function.arguments:
                            collected_tool_calls[idx]["function"]["arguments"] += tc.function.arguments

            # 流式 usage 是累计值，用覆盖而非累加，取最终值
            if hasattr(chunk, "usage") and chunk.usage:
                call_input_tokens = getattr(chunk.usage, "prompt_tokens", 0) or 0
                call_output_tokens = getattr(chunk.usage, "completion_tokens", 0) or 0

        # 流结束后，将本次调用的 token 累加到会话总量
        self.total_input_tokens += call_input_tokens
        self.total_output_tokens += call_output_tokens

        # 输出残留的缓冲区内容
        if think_buffer and not in_think:
            console.print(think_buffer, end="", highlight=False)

        if collected_text:
            console.print()

        tool_calls_list = None
        if collected_tool_calls:
            tool_calls_list = [collected_tool_calls[i] for i in sorted(collected_tool_calls.keys())]

        return collected_text, tool_calls_list

    async def _execute_tool(self, tool_call: dict) -> str:
        """执行单个工具调用"""
        func_name = tool_call["function"]["name"]
        try:
            func_args = json.loads(tool_call["function"]["arguments"])
        except json.JSONDecodeError:
            return f"错误: 无法解析工具参数 - {tool_call['function']['arguments']}"

        tool = registry.get(func_name)
        if not tool:
            return f"错误: 未知工具 - {func_name}"

        print_tool_call(func_name, func_args)

        # 权限检查
        if not tool.is_read_only and not config.auto_approve:
            if not confirm_tool_execution(func_name, func_args):
                return "用户拒绝执行此操作"

        try:
            result = await tool.execute(**func_args)
            is_error = result.startswith("错误:")
            print_tool_result(func_name, result, success=not is_error)
            return result
        except Exception as e:
            error_msg = f"错误: 工具执行失败 - {e}"
            print_tool_result(func_name, error_msg, success=False)
            return error_msg

    async def _maybe_compact(self):
        """检查并执行上下文压缩"""
        if should_full_compact(self.messages):
            print_info("上下文接近上限，正在执行全量压缩...")
            summary_prompt = build_compact_prompt(self.messages)
            try:
                resp = await self.client.chat.completions.create(
                    model=config.model,
                    messages=[{"role": "user", "content": summary_prompt}],
                    temperature=0,
                    max_tokens=2000,
                )
                summary = resp.choices[0].message.content or "（压缩失败）"
                self.messages = full_compact(self.messages, summary)
                print_info(f"全量压缩完成，上下文已精简至 {len(self.messages)} 条消息")
            except Exception as e:
                print_warning(f"全量压缩失败: {e}，尝试微压缩...")
                self.messages = micro_compact(self.messages)
        elif should_micro_compact(self.messages):
            print_info("正在执行微压缩（清理旧工具结果）...")
            self.messages = micro_compact(self.messages)
            print_info("微压缩完成")

    async def chat(self, user_input: str):
        """处理一轮用户输入 - Agent 核心循环"""
        self.messages.append({"role": "user", "content": user_input})

        while True:
            # 压缩检查
            await self._maybe_compact()

            # 流式调用 API
            text, tool_calls = await self._call_api_streaming()

            # 构造 assistant 消息（清理 think 标签）
            clean_text = _strip_think_tags(text) if text else text
            assistant_msg: dict[str, Any] = {"role": "assistant"}
            if clean_text:
                assistant_msg["content"] = clean_text
            if tool_calls:
                assistant_msg["tool_calls"] = tool_calls
                if not text:
                    assistant_msg["content"] = None
            self.messages.append(assistant_msg)

            # 无工具调用 → 本轮结束
            if not tool_calls:
                break

            # 执行所有工具调用并回传结果
            for tc in tool_calls:
                result = await self._execute_tool(tc)
                self.messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": result,
                })

        # 显示 token 使用量
        ctx_tokens = estimate_tokens(self.messages)
        print_token_usage(
            self.total_input_tokens,
            self.total_output_tokens,
            ctx_tokens,
            config.max_tokens,
        )

    def clear_history(self):
        """清除对话历史"""
        self.messages.clear()
        self.total_input_tokens = 0
        self.total_output_tokens = 0
