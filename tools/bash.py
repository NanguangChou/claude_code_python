"""Bash 工具 - 执行 shell 命令"""

import asyncio
import os
from tools.base import Tool


class BashTool(Tool):
    name = "bash"
    description = (
        "执行 shell 命令。用于运行系统命令、安装依赖、git 操作等。"
        "命令在当前工作目录下执行。长时间运行的命令会在超时后被终止。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "command": {
                "type": "string",
                "description": "要执行的 shell 命令",
            },
            "working_directory": {
                "type": "string",
                "description": "工作目录（可选，默认当前目录）",
            },
            "timeout": {
                "type": "integer",
                "description": "超时秒数（可选，默认 60）",
            },
        },
        "required": ["command"],
    }
    is_read_only = False
    is_concurrent_safe = False

    async def execute(self, **params) -> str:
        command = params["command"]
        cwd = params.get("working_directory", os.getcwd())
        timeout = params.get("timeout", 60)

        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=cwd,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)

            output_parts = []
            if stdout:
                output_parts.append(stdout.decode("utf-8", errors="replace"))
            if stderr:
                output_parts.append(f"[stderr]\n{stderr.decode('utf-8', errors='replace')}")

            output = "\n".join(output_parts) if output_parts else "(无输出)"

            MAX_OUTPUT = 50000
            if len(output) > MAX_OUTPUT:
                half = MAX_OUTPUT // 2
                output = output[:half] + f"\n\n... 输出过长，已截断（共 {len(output)} 字符）...\n\n" + output[-half:]

            return f"退出码: {proc.returncode}\n{output}"

        except asyncio.TimeoutError:
            proc.kill()
            return f"错误: 命令超时（{timeout}秒）"
        except Exception as e:
            return f"错误: {e}"
