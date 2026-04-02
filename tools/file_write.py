"""文件写入工具 - 带工作区沙箱边界检查"""

from pathlib import Path
from tools.base import Tool, check_workspace_boundary


class FileWriteTool(Tool):
    name = "file_write"
    description = (
        "写入或创建文件。会覆盖已有文件的全部内容。"
        "如果目标目录不存在会自动创建。优先编辑已有文件而非创建新文件。"
        "写入操作限制在工作区目录内。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "文件路径",
            },
            "contents": {
                "type": "string",
                "description": "要写入的完整文件内容",
            },
        },
        "required": ["path", "contents"],
    }
    is_read_only = False
    is_concurrent_safe = False

    async def execute(self, **params) -> str:
        file_path = Path(params["path"]).expanduser().resolve()
        contents = params["contents"]

        boundary_error = check_workspace_boundary(file_path, write=True)
        if boundary_error:
            return f"错误: {boundary_error}"

        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            existed = file_path.exists()
            file_path.write_text(contents, encoding="utf-8")
            lines = contents.count("\n") + (1 if contents and not contents.endswith("\n") else 0)
            action = "已更新" if existed else "已创建"
            return f"{action}: {file_path} ({lines} 行)"
        except Exception as e:
            return f"错误: 写入文件失败 - {e}"
