"""Prompt 模板中心：统一管理模板，支持变量注入与版本管理。"""
from __future__ import annotations

import re
from pathlib import Path

from loguru import logger

_PROMPT_DIR = Path("prompts")
_VAR_PATTERN = re.compile(r"\{\{(\w+)\}\}")


class PromptHub:
    """加载 prompts/ 目录下的 .md 模板并渲染变量。"""

    def __init__(self, prompt_dir: Path = _PROMPT_DIR) -> None:
        self._dir = prompt_dir
        self._cache: dict[str, str] = {}

    def load(self, name: str) -> str:
        if name in self._cache:
            return self._cache[name]
        path = self._dir / f"{name}.md"
        if not path.exists():
            raise FileNotFoundError(f"模板不存在: {path}")
        text = path.read_text(encoding="utf-8")
        self._cache[name] = text
        return text

    def render(self, template_name: str, **variables: str) -> str:
        template = self.load(template_name)
        missing = set(_VAR_PATTERN.findall(template)) - set(variables)
        if missing:
            logger.warning(f"模板 {template_name} 缺少变量: {missing}")
        return _VAR_PATTERN.sub(
            lambda m: str(variables.get(m.group(1), f"{{{m.group(1)}}}")), template
        )

    def clear_cache(self) -> None:
        self._cache.clear()
