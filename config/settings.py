"""全局配置管理（pydantic-settings + 环境变量）。

所有敏感信息通过 .env 注入，禁止硬编码。
模型层默认接入国内大模型（DeepSeek / 混元 / 通义等），均走 OpenAI 兼容协议，
通过环境变量切换，无需修改业务代码。
"""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="APP_", env_file=".env", extra="ignore")

    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    request_timeout: float = 30.0
    max_retries: int = 2
    mock: bool = False  # 全局 Mock 模式：true 时所有外部依赖（大模型/数据库/向量库）均使用内置模拟数据，零外部服务即可跑通全流程


class LLMSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LLM_", env_file=".env", extra="ignore")

    # 主模型（默认国内大模型，走 OpenAI 兼容协议）
    provider: str = "deepseek"
    base_url: str = "https://api.deepseek.com/v1"
    api_key: str = ""
    model: str = "deepseek-chat"
    temperature: float = 0.8
    max_tokens: int = 2048

    # 备用模型（主模型失败自动降级）
    fallback_base_url: str = "https://api.hunyuan.cloud.tencent.com/v1"
    fallback_api_key: str = ""
    fallback_model: str = "hunyuan-turbo"

    # 嵌入模型（RAG / 记忆向量化，默认国内兼容接口）
    embedding_base_url: str = "https://api.deepseek.com/v1"
    embedding_api_key: str = ""
    embedding_model: str = "deepseek-embedding"


class DBSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DB_", env_file=".env", extra="ignore")

    postgres_dsn: str = "postgresql+psycopg://novel:novel@localhost:5432/novel_agent"
    redis_url: str = "redis://localhost:6379/0"
    milvus_host: str = "localhost"
    milvus_port: int = 19530
    milvus_collection: str = "novel_corpus"


class VectorSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="VEC_", env_file=".env", extra="ignore")

    top_k: int = 5
    score_threshold: float = 0.6


class LogSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LOG_", env_file=".env", extra="ignore")

    level: str = "INFO"
    dir: str = "logs"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app: AppSettings = AppSettings()
    llm: LLMSettings = LLMSettings()
    db: DBSettings = DBSettings()
    vec: VectorSettings = VectorSettings()
    log: LogSettings = LogSettings()


@lru_cache
def get_settings() -> Settings:
    """返回全局唯一配置实例（带缓存）。"""
    return Settings()


settings = get_settings()
