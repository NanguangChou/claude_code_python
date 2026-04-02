"""项目记忆系统 - 读写 MEMORY.md，类似 Claude Code 的 CLAUDE.md"""

import os
from pathlib import Path


def get_memory_path() -> Path:
    """获取项目记忆文件路径"""
    return Path(os.getcwd()) / "MEMORY.md"


def load_memory() -> str:
    """加载项目记忆内容"""
    path = get_memory_path()
    if path.exists():
        try:
            return path.read_text(encoding="utf-8")
        except Exception:
            return ""
    return ""


def save_memory(content: str):
    """保存项目记忆"""
    path = get_memory_path()
    path.write_text(content, encoding="utf-8")
