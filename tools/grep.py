"""内容搜索工具 - 优先使用 ripgrep，回退到 Python 正则"""

import asyncio
import os
import re
from tools.base import Tool


class GrepTool(Tool):
    name = "grep"
    description = (
        "在文件内容中搜索匹配的文本。支持正则表达式。"
        "优先使用 ripgrep(rg) 以获得最佳性能，若不可用则回退到 Python 正则搜索。"
        "可通过 glob 参数限制搜索的文件类型。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "pattern": {
                "type": "string",
                "description": "搜索模式（正则表达式）",
            },
            "path": {
                "type": "string",
                "description": "搜索的目录或文件路径（默认当前目录）",
            },
            "glob": {
                "type": "string",
                "description": "文件名过滤（如 '*.py', '*.js'）",
            },
            "case_insensitive": {
                "type": "boolean",
                "description": "是否忽略大小写（默认 false）",
            },
            "max_results": {
                "type": "integer",
                "description": "最大结果数（默认 50）",
            },
        },
        "required": ["pattern"],
    }
    is_read_only = True
    is_concurrent_safe = True

    async def execute(self, **params) -> str:
        pattern = params["pattern"]
        search_path = params.get("path", os.getcwd())
        glob_filter = params.get("glob")
        case_insensitive = params.get("case_insensitive", False)
        max_results = params.get("max_results", 50)

        try:
            return await self._rg_search(pattern, search_path, glob_filter, case_insensitive, max_results)
        except FileNotFoundError:
            return await self._python_search(pattern, search_path, glob_filter, case_insensitive, max_results)
        except Exception:
            return await self._python_search(pattern, search_path, glob_filter, case_insensitive, max_results)

    async def _rg_search(self, pattern, path, glob_filter, case_insensitive, max_results) -> str:
        cmd = ["rg", "--line-number", "--no-heading", f"--max-count={max_results}"]
        if case_insensitive:
            cmd.append("-i")
        if glob_filter:
            cmd.extend(["--glob", glob_filter])
        cmd.extend(["--", pattern, path])

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=30)

        # rg 返回码: 0=有匹配, 1=无匹配, 2=错误
        if proc.returncode == 2:
            err_msg = stderr.decode("utf-8", errors="replace").strip()
            return f"错误: 搜索失败 - {err_msg}" if err_msg else "错误: 搜索失败（rg 返回错误）"

        output = stdout.decode("utf-8", errors="replace").strip()

        if not output:
            return "未找到匹配结果"

        lines = output.splitlines()
        if len(lines) > max_results:
            lines = lines[:max_results]
            return "\n".join(lines) + f"\n\n（结果已截断，共显示 {max_results} 条）"
        return "\n".join(lines)

    async def _python_search(self, pattern, path, glob_filter, case_insensitive, max_results) -> str:
        from pathlib import Path as P

        flags = re.IGNORECASE if case_insensitive else 0
        try:
            regex = re.compile(pattern, flags)
        except re.error as e:
            return f"错误: 无效的正则表达式 - {e}"

        search_path = P(path).resolve()
        if not search_path.exists():
            return f"错误: 路径不存在 - {search_path}"

        results = []

        if search_path.is_file():
            files = [search_path]
        else:
            glob_pat = glob_filter or "**/*"
            if not glob_pat.startswith("**/"):
                glob_pat = "**/" + glob_pat
            files = sorted(search_path.glob(glob_pat))

        for fp in files:
            if not fp.is_file():
                continue
            try:
                text = fp.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            for i, line in enumerate(text.splitlines(), 1):
                if regex.search(line):
                    rel = fp.relative_to(search_path) if search_path.is_dir() else fp.name
                    results.append(f"{rel}:{i}:{line.rstrip()}")
                    if len(results) >= max_results:
                        break
            if len(results) >= max_results:
                break

        if not results:
            return "未找到匹配结果"
        return "\n".join(results)
