"""任务管理工具 - 借鉴 Claude Code 的 TodoWrite"""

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
        todos = params.get("todos", [])
        if not isinstance(todos, list):
            return "错误: todos 参数必须是数组"

        updated = 0
        created = 0
        skipped = 0

        for item in todos:
            if not isinstance(item, dict):
                skipped += 1
                continue
            tid = item.get("id")
            if not tid:
                skipped += 1
                continue

            # 确保必要字段存在
            safe_item = {
                "id": tid,
                "content": item.get("content", "(无描述)"),
                "status": item.get("status", "pending"),
            }

            if tid in _todos:
                _todos[tid].update(safe_item)
                updated += 1
            else:
                _todos[tid] = safe_item
                created += 1

        status_icons = {"pending": "○", "in_progress": "◉", "completed": "✓", "cancelled": "✗"}
        lines = []
        for t in _todos.values():
            icon = status_icons.get(t.get("status", ""), "?")
            lines.append(f"  {icon} [{t.get('status', '?')}] {t.get('content', '')}")

        summary = f"任务更新: 新建 {created}, 更新 {updated}"
        if skipped:
            summary += f", 跳过 {skipped}"
        summary += f", 总计 {len(_todos)}"
        return summary + "\n" + "\n".join(lines)
