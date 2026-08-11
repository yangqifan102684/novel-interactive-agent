"""日志工具：基于 loguru，支持请求级上下文（request_id）绑定。"""
from __future__ import annotations

import sys
from pathlib import Path

from loguru import logger

from config import settings

_LOG_DIR = Path(settings.log.dir)
_LOG_DIR.mkdir(parents=True, exist_ok=True)

_configured = False


def _console_format(record: dict) -> str:
    record["extra"].setdefault("request_id", "-")
    return (
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "{extra[request_id]} | {message}\n"
    )


def _file_format(record: dict) -> str:
    record["extra"].setdefault("request_id", "-")
    return "{time} | {level} | {extra[request_id]} | {message}\n"


def setup_logger() -> None:
    """初始化 loguru 日志器，控制台 + 文件双输出。

    request_id 通过格式函数兜底为「-」，避免未绑定的直接 logger 调用触发 KeyError。
    """
    global _configured
    if _configured:
        return
    logger.remove()
    logger.add(
        sys.stderr,
        level=settings.log.level,
        format=_console_format,
        colorize=True,
    )
    logger.add(
        str(_LOG_DIR / "novel_agent_{time:YYYY-MM-DD}.log"),
        level=settings.log.level,
        rotation="00:00",
        retention="14 days",
        format=_file_format,
    )
    _configured = True


def get_logger(request_id: str = "-"):
    """获取绑定了 request_id 的 logger 上下文。"""
    setup_logger()
    return logger.bind(request_id=request_id)
