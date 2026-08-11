"""日志工具：基于 loguru，支持请求级上下文（request_id）绑定。"""
from __future__ import annotations

import sys
from pathlib import Path

from loguru import logger

from config import settings

_LOG_DIR = Path(settings.log.dir)
_LOG_DIR.mkdir(parents=True, exist_ok=True)

_configured = False


def setup_logger() -> None:
    """初始化 loguru 日志器，控制台 + 文件双输出。"""
    global _configured
    if _configured:
        return
    logger.remove()
    logger.add(
        sys.stderr,
        level=settings.log.level,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "{extra[request_id]} | {message}"
        ),
        colorize=True,
    )
    logger.add(
        str(_LOG_DIR / "novel_agent_{time:YYYY-MM-DD}.log"),
        level=settings.log.level,
        rotation="00:00",
        retention="14 days",
        format="{time} | {level} | {extra[request_id]} | {message}",
    )
    _configured = True


def get_logger(request_id: str = "-"):
    """获取绑定了 request_id 的 logger 上下文。"""
    setup_logger()
    return logger.bind(request_id=request_id)
