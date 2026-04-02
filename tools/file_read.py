"""文件读取工具 - 带文件大小限制"""

from pathlib import Path
from tools.base import Tool

MAX_FILE_SIZE = 1 * 1024 * 1024  # 1MB


class FileReadTool(Tool):
    name = "file_read"
    description = (
        "读取文件内容。支持指定起始行号和行数限制。"
        "输出带行号方便定位。适用于查看代码、配置文件、日志等。"
        "文件大小限制 1MB，超过需指定行号范围。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "文件路径（绝对或相对路径）",
            },
            "offset": {
                "type": "integer",
                "description": "起始行号（从 1 开始，可选）",
            },
            "limit": {
                "type": "integer",
                "description": "读取行数（可选，默认读取全部）",
            },
        },
        "required": ["path"],
    }
    is_read_only = True
    is_concurrent_safe = True

    async def execute(self, **params) -> str:
        file_path = Path(params["path"]).expanduser().resolve()

        if not file_path.exists():
            return f"错误: 文件不存在 - {file_path}"
        if not file_path.is_file():
            return f"错误: 不是文件 - {file_path}"

        file_size = file_path.stat().st_size
        if file_size > MAX_FILE_SIZE and "offset" not in params:
            size_mb = file_size / (1024 * 1024)
            return (
                f"错误: 文件过大 ({size_mb:.1f}MB > 1MB 限制) - {file_path}\n"
                f"请使用 offset 和 limit 参数指定读取范围"
            )

        try:
            content = file_path.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            return f"错误: 读取文件失败 - {e}"

        if not content:
            return "(文件为空)"

        lines = content.splitlines()
        total = len(lines)

        offset = max(1, params.get("offset", 1))
        limit = params.get("limit", total)

        start = offset - 1
        end = min(start + limit, total)
        selected = lines[start:end]

        width = len(str(end))
        numbered = [f"{str(i).rjust(width)}| {line}" for i, line in enumerate(selected, start=offset)]

        header = f"文件: {file_path} ({total} 行)"
        if start > 0 or end < total:
            header += f"  [显示第 {offset}-{end} 行]"

        return header + "\n" + "\n".join(numbered)
