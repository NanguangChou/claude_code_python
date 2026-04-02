"""任务管理工具 - 借鉴 Claude Code 的 TodoWrite"""

import json
from tools.base import Tool

# 全局任务列表（会话级别）
_todos: dict[str, dict] = {}


def get_todos() -> dict[str, dict]:
    return _todos.copy()


class TodoWriteTool(Tool):
    name = "todo_write"
    description = (
        "管理当前会话的任务列表。可以创建、更新和追踪任务状态。"
        "每个任务有 id、content（描述）和 status（pending/in_progress/completed/cancelled）。"
        "用于复杂多步骤任务的规划和进度追踪。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "todos": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string", "description": "任务唯一标识"},
                        "content": {"type": "string", "description": "任务描述"},
                        "status": {
                            "type": "string",
                            "enum": ["pending", "in_progress", "completed", "cancelled"],
                            "description": "任务状态",
                        },
                    },
                    "required": ["id", "content", "status"],
                },
                "description": "任务列表",
            },
        },
        "required": ["todos"],
    }
    is_read_only = False
    is_concurrent_safe = True

    async def execute(self, **params) -> str:
        todos = params["todos"]
        updated = 0
        created = 0

        for item in todos:
            tid = item["id"]
            if tid in _todos:
                _todos[tid].update(item)
                updated += 1
            else:
                _todos[tid] = item
                created += 1

        status_icons = {"pending": "○", "in_progress": "◉", "completed": "✓", "cancelled": "✗"}
        lines = []
        for t in _todos.values():
            icon = status_icons.get(t["status"], "?")
            lines.append(f"  {icon} [{t['status']}] {t['content']}")

        summary = f"任务更新: 新建 {created}, 更新 {updated}, 总计 {len(_todos)}"
        return summary + "\n" + "\n".join(lines)
