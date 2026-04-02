"""Bash 工具 - 执行 shell 命令，带安全拦截"""

import asyncio
import os
import re
from tools.base import Tool

# 硬阻断命令模式（匹配到直接拒绝，不执行）
_DANGEROUS_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"rm\s+(-[^\s]*\s+)*-r[^\s]*\s+(/|~|\$HOME)\b"), "递归删除根目录或家目录"),
    (re.compile(r"rm\s+(-[^\s]*\s+)*-rf\s"), "危险的 rm -rf（请指定明确路径）"),
    (re.compile(r"\bdd\s+if="), "直接磁盘写入 (dd)"),
    (re.compile(r"\bmkfs\b"), "格式化文件系统 (mkfs)"),
    (re.compile(r":\(\)\s*\{\s*:\|:\s*&\s*\}\s*;"), "fork bomb"),
    (re.compile(r">\s*/dev/sd[a-z]"), "直接写入磁盘设备"),
    (re.compile(r"chmod\s+(-R\s+)?777\s+/\s*$"), "全局权限开放"),
    (re.compile(r"chown\s+-R\s+.*\s+/\s*$"), "递归更改根目录所有者"),
    (re.compile(r"\bDROP\s+(DATABASE|TABLE)\b", re.IGNORECASE), "删除数据库/表"),
    (re.compile(r"git\s+push\s+.*--force.*\s+(main|master)\b"), "强制推送到主分支"),
    (re.compile(r"git\s+push\s+-f\s"), "强制推送 (git push -f)"),
    (re.compile(r"git\s+reset\s+--hard"), "硬重置 (git reset --hard)"),
    (re.compile(r"curl\s+.*\|\s*(ba)?sh"), "从网络管道执行脚本"),
    (re.compile(r"wget\s+.*\|\s*(ba)?sh"), "从网络管道执行脚本"),
]

# 凭据泄露检测模式
_CREDENTIAL_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"password\s*=\s*\S+", re.IGNORECASE), "密码明文"),
    (re.compile(r"api[_-]?key\s*=\s*\S+", re.IGNORECASE), "API 密钥明文"),
    (re.compile(r"(secret|token)\s*=\s*['\"]?\S{8,}", re.IGNORECASE), "密钥/令牌明文"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS Access Key"),
]

# 敏感文件写入检测
_SENSITIVE_FILE_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r">\s*.*\.env\b"), "写入 .env 文件"),
    (re.compile(r">\s*.*credentials"), "写入凭据文件"),
    (re.compile(r">\s*~/.ssh/"), "写入 SSH 密钥"),
    (re.compile(r">\s*.*\.npmrc"), "写入 .npmrc"),
]


def check_command_safety(command: str) -> str | None:
    """检查命令安全性，返回拒绝原因或 None（安全）"""
    for pattern, reason in _DANGEROUS_PATTERNS:
        if pattern.search(command):
            return f"危险命令被拦截: {reason}"

    for pattern, reason in _CREDENTIAL_PATTERNS:
        if pattern.search(command):
            return f"凭据泄露风险: {reason}"

    for pattern, reason in _SENSITIVE_FILE_PATTERNS:
        if pattern.search(command):
            return f"敏感文件写入: {reason}"

    return None


class BashTool(Tool):
    name = "bash"
    description = (
        "执行 shell 命令。用于运行系统命令、安装依赖、git 操作等。"
        "命令在当前工作目录下执行。长时间运行的命令会在超时后被终止。"
        "危险命令（rm -rf /、force push 等）会被安全拦截器阻止。"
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

        # 安全拦截
        safety_issue = check_command_safety(command)
        if safety_issue:
            return f"错误: {safety_issue}\n命令: {command}"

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
            try:
                proc.kill()
            except ProcessLookupError:
                pass
            return f"错误: 命令超时（{timeout}秒）"
        except Exception as e:
            return f"错误: {e}"
