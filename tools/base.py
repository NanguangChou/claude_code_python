"""工具基类与注册表 - 借鉴 Claude Code 的纯函数式工具定义"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class Tool(ABC):
    """工具基类，每个工具需实现 name/description/parameters/execute"""

    name: str = ""
    description: str = ""
    parameters: dict[str, Any] = {}
    is_read_only: bool = False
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


def check_workspace_boundary(file_path: str | Path, write: bool = False) -> str | None:
    """检查路径是否在工作区边界内。写操作必须在 workspace_root 内，读操作放行。
    返回错误信息或 None（通过）。"""
    if not write:
        return None

    from agent.config import config

    resolved = Path(file_path).expanduser().resolve()
    workspace = Path(config.workspace_root).resolve()
    try:
        resolved.relative_to(workspace)
        return None
    except ValueError:
        return f"安全限制: 不允许在工作区外写入文件\n  路径: {resolved}\n  工作区: {workspace}"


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
    from tools.memory_write import MemoryWriteTool

    for tool_cls in [
        BashTool, FileReadTool, FileWriteTool, FileEditTool,
        GrepTool, GlobTool, TodoWriteTool, MemoryWriteTool,
    ]:
        registry.register(tool_cls())
