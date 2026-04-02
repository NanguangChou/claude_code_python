"""配置管理模块 - 通过环境变量和 .env 文件加载配置"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv


def _load_env():
    """按优先级加载 .env 文件：当前工作目录 > ~/.agent_code/ > 用户主目录
    多个 .env 文件会合并加载，但优先级高的覆盖低的（先加载 = 优先级高）"""
    loaded = False
    # 优先级1：当前工作目录
    cwd_env = Path.cwd() / ".env"
    if cwd_env.exists():
        load_dotenv(cwd_env, override=True)
        loaded = True

    # 优先级2：全局配置目录（全局安装后在任意目录都能找到 API 配置）
    global_env = Path.home() / ".agent_code" / ".env"
    if global_env.exists():
        load_dotenv(global_env, override=not loaded)
        loaded = True

    if not loaded:
        load_dotenv()


_load_env()


@dataclass
class Config:
    # API 基础地址，不带 /v1 后缀
    base_url: str = field(default_factory=lambda: os.getenv("LLM_BASE_URL", "https://api.openai.com"))
    api_key: str = field(default_factory=lambda: os.getenv("LLM_API_KEY", ""))
    model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "gpt-4o"))
    max_tokens: int = field(default_factory=lambda: int(os.getenv("LLM_MAX_TOKENS", "128000")))
    temperature: float = field(default_factory=lambda: float(os.getenv("LLM_TEMPERATURE", "0")))

    # 微压缩阈值（占 max_tokens 比例）
    micro_compact_ratio: float = 0.80
    # 全压缩阈值
    full_compact_ratio: float = 0.90

    # 工作区根目录（文件写入/编辑沙箱边界）
    workspace_root: str = field(default_factory=lambda: os.getcwd())
    # 自动批准模式（可被 --yes 命令行参数覆盖）
    auto_approve: bool = field(default_factory=lambda: os.getenv("AGENT_AUTO_APPROVE", "").lower() in ("1", "true", "yes"))

    def validate(self) -> list[str]:
        errors = []
        if not self.base_url:
            errors.append("LLM_BASE_URL 未设置")
        if not self.api_key:
            errors.append("LLM_API_KEY 未设置")
        if not self.model:
            errors.append("LLM_MODEL 未设置")
        return errors


config = Config()
