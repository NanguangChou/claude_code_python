"""记忆写入工具 - 让 Agent 可以持久化更新 MEMORY.md"""

from tools.base import Tool
from memory.project import load_memory, save_memory


class MemoryWriteTool(Tool):
    name = "memory_write"
    description = (
        "更新项目记忆文件 (MEMORY.md)。用于保存项目的长期信息，如架构说明、"
        "用户偏好、技术栈、开发约定等。记忆内容会在每次对话时自动注入系统提示词。"
        "请保持记忆简洁，只记录重要的、跨会话有用的信息。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "content": {
                "type": "string",
                "description": "要写入 MEMORY.md 的完整内容（Markdown 格式）",
            },
            "append": {
                "type": "boolean",
                "description": "是否追加到现有内容末尾（默认 false，覆盖全部内容）",
            },
        },
        "required": ["content"],
    }
    is_read_only = False
    is_concurrent_safe = True

    async def execute(self, **params) -> str:
        content = params["content"]
        append = params.get("append", False)

        try:
            if append:
                existing = load_memory()
                if existing:
                    content = existing.rstrip() + "\n\n" + content
            save_memory(content)
            lines = content.count("\n") + 1
            action = "已追加" if append else "已更新"
            return f"记忆 {action}: MEMORY.md ({lines} 行)"
        except Exception as e:
            return f"错误: 写入记忆失败 - {e}"
