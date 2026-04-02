"""工具基类与注册表 - 借鉴 Claude Code 的纯函数式工具定义"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Any


class Tool(ABC):
    """工具基类，每个工具需实现 name/description/parameters/execute"""

    name: str = ""
    description: str = ""
    # JSON Schema 格式的参数定义
    parameters: dict[str, Any] = {}
    # 只读工具无需用户确认
    is_read_only: bool = False
    # 可并行执行的工具
    is_concurrent_safe: bool = True

    @abstractmethod
    async def execute(self, **params) -> str:
        """执行工具，返回结果文本"""
        ...

    def to_openai_schema(self) -> dict:
        """转换为 OpenAI function calling 格式"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class ToolRegistry:
    """工具注册表 - 管理所有可用工具"""

    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool):
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def all_tools(self) -> list[Tool]:
        return list(self._tools.values())

    def to_openai_schemas(self) -> list[dict]:
        return [t.to_openai_schema() for t in self._tools.values()]


# 全局注册表
registry = ToolRegistry()


def register_all_tools():
    """注册所有内置工具"""
    from tools.bash import BashTool
    from tools.file_read import FileReadTool
    from tools.file_write import FileWriteTool
    from tools.file_edit import FileEditTool
    from tools.grep import GrepTool
    from tools.glob_tool import GlobTool
    from tools.todo import TodoWriteTool

    for tool_cls in [BashTool, FileReadTool, FileWriteTool, FileEditTool, GrepTool, GlobTool, TodoWriteTool]:
        registry.register(tool_cls())
