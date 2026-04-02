"""配置管理模块 - 通过环境变量和 .env 文件加载配置"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv


def _load_env():
    """按优先级加载 .env 文件：当前目录 > 用户主目录"""
    for env_path in [Path.cwd() / ".env", Path.home() / ".env"]:
        if env_path.exists():
            load_dotenv(env_path)
            return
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

    # 输出保留 token 数
    output_reserve: int = 4096
    # 微压缩阈值（占 max_tokens 比例）
    micro_compact_ratio: float = 0.80
    # 全压缩阈值
    full_compact_ratio: float = 0.90

    # 工作目录
    working_dir: str = field(default_factory=lambda: os.getcwd())
    # 自动批准模式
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
