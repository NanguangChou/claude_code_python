"""文件编辑工具 - 字符串替换方式，带工作区沙箱边界检查"""

from pathlib import Path
from tools.base import Tool, check_workspace_boundary


class FileEditTool(Tool):
    name = "file_edit"
    description = (
        "通过精确字符串替换来编辑文件。需要提供要替换的原始文本和新文本。"
        "原始文本必须在文件中唯一匹配。保留原始缩进格式。"
        "如果需要替换所有匹配项，设置 replace_all 为 true。"
        "编辑操作限制在工作区目录内。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "文件路径",
            },
            "old_string": {
                "type": "string",
                "description": "要替换的原始文本（必须精确匹配）",
            },
            "new_string": {
                "type": "string",
                "description": "替换后的新文本",
            },
            "replace_all": {
                "type": "boolean",
                "description": "是否替换所有匹配项（默认 false，仅替换第一个）",
            },
        },
        "required": ["path", "old_string", "new_string"],
    }
    is_read_only = False
    is_concurrent_safe = False

    async def execute(self, **params) -> str:
        file_path = Path(params["path"]).expanduser().resolve()
        old_string = params["old_string"]
        new_string = params["new_string"]
        replace_all = params.get("replace_all", False)

        boundary_error = check_workspace_boundary(file_path, write=True)
        if boundary_error:
            return f"错误: {boundary_error}"

        if not file_path.exists():
            return f"错误: 文件不存在 - {file_path}"
        if not file_path.is_file():
            return f"错误: 不是文件 - {file_path}"

        try:
            content = file_path.read_text(encoding="utf-8")
        except Exception as e:
            return f"错误: 读取文件失败 - {e}"

        if old_string == new_string:
            return "错误: old_string 与 new_string 相同"

        count = content.count(old_string)
        if count == 0:
            snippet = old_string[:100] + ("..." if len(old_string) > 100 else "")
            return f"错误: 未找到匹配的文本 - \"{snippet}\""

        if count > 1 and not replace_all:
            return f"错误: 找到 {count} 处匹配，请提供更多上下文使其唯一，或设置 replace_all=true"

        if replace_all:
            new_content = content.replace(old_string, new_string)
            replaced = count
        else:
            new_content = content.replace(old_string, new_string, 1)
            replaced = 1

        try:
            file_path.write_text(new_content, encoding="utf-8")
            return f"已编辑: {file_path}（替换了 {replaced} 处）"
        except Exception as e:
            return f"错误: 写入文件失败 - {e}"
