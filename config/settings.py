"""
Settings
=========
Loads configuration from environment variables or a .env file.
All agents share the same settings instance.
"""

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    _env_path = Path(__file__).parent.parent / ".env"
    if _env_path.exists():
        load_dotenv(_env_path)
except ImportError:
    pass  # python-dotenv is optional; env vars can be set directly


class Settings:
    """Central configuration for the pipeline."""

    # Anthropic model to use for all agents
    model: str = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-6")

    # Max output tokens per agent call
    max_tokens: int = int(os.environ.get("MAX_TOKENS", "4096"))

    # Anthropic API key — REQUIRED
    @property
    def anthropic_api_key(self) -> str:
        key = os.environ.get("ANTHROPIC_API_KEY", "")
        if not key:
            raise EnvironmentError(
                "ANTHROPIC_API_KEY environment variable is not set.\n"
                "Set it in your shell or create a .env file with:\n"
                "  ANTHROPIC_API_KEY=sk-ant-..."
            )
        return key

    # Optional: path hints for log and code directories
    # These are passed as context to agents 3 & 4 via environment variables.
    log_base_path: str = os.environ.get("LOG_BASE_PATH", "/var/log")
    code_base_path: str = os.environ.get("CODE_BASE_PATH", "/app/src")
