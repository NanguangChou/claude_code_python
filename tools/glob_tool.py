"""文件名模式匹配搜索工具"""

import os
from pathlib import Path
from tools.base import Tool


class GlobTool(Tool):
    name = "glob"
    description = (
        "按文件名模式搜索文件。返回匹配的文件路径列表。"
        "支持递归搜索。模式不以 '**/' 开头时会自动添加以启用递归。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "pattern": {
                "type": "string",
                "description": "glob 模式（如 '*.py', '**/*.js', 'src/**/*.ts'）",
            },
            "path": {
                "type": "string",
                "description": "搜索根目录（默认当前目录）",
            },
            "max_results": {
                "type": "integer",
                "description": "最大结果数（默认 100）",
            },
        },
        "required": ["pattern"],
    }
    is_read_only = True
    is_concurrent_safe = True

    async def execute(self, **params) -> str:
        pattern = params["pattern"]
        root = Path(params.get("path", os.getcwd())).resolve()
        max_results = params.get("max_results", 100)

        if not root.exists():
            return f"错误: 目录不存在 - {root}"

        # 自动添加递归前缀
        if not pattern.startswith("**/") and not pattern.startswith("/"):
            pattern = "**/" + pattern

        try:
            matches = sorted(root.glob(pattern))
        except Exception as e:
            return f"错误: 无效的 glob 模式 - {e}"

        # 过滤隐藏目录和常见忽略目录
        skip_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv", ".tox"}
        filtered = []
        for m in matches:
            parts = m.relative_to(root).parts
            if any(p in skip_dirs for p in parts):
                continue
            filtered.append(m)
            if len(filtered) >= max_results:
                break

        if not filtered:
            return "未找到匹配的文件"

        lines = [str(f.relative_to(root)) for f in filtered]
        result = "\n".join(lines)
        if len(filtered) >= max_results:
            result += f"\n\n（结果已截断，显示前 {max_results} 个）"
        return result
