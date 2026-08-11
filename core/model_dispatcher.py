"""模型调度器：统一封装大模型/嵌入模型调用，支持分层调度、降级、重试、成本统计。

默认接入国内大模型（DeepSeek/混元/通义等），均通过 OpenAI 兼容协议调用，
通过环境变量切换，无需修改业务代码。
"""
from __future__ import annotations

from dataclasses import dataclass

from loguru import logger

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover - 运行期依赖
    OpenAI = None  # type: ignore

from config import settings
from core import mock_data


@dataclass
class _Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    calls: int = 0


class ModelDispatcher:
    """统一模型调用入口。

    主模型失败时自动切换备用模型；按任务类型分配高/低配模型。
    """

    def __init__(self) -> None:
        self._client = None
        self._fallback_client = None
        self._usage = _Usage()
        self._cfg = settings.llm

    # ---- 客户端懒加载 ----
    def _get_client(self, fallback: bool = False):
        if OpenAI is None:
            raise RuntimeError("openai 未安装，请执行 pip install openai")
        if fallback:
            if self._fallback_client is None:
                self._fallback_client = OpenAI(
                    base_url=self._cfg.fallback_base_url,
                    api_key=self._cfg.fallback_api_key or "EMPTY",
                )
            return self._fallback_client
        if self._client is None:
            self._client = OpenAI(
                base_url=self._cfg.base_url,
                api_key=self._cfg.api_key or "EMPTY",
            )
        return self._client

    # ---- 文本生成 ----
    def generate(
        self,
        prompt: str,
        system: str = "",
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
        task: str = "core",
    ) -> str:
        """同步生成文本，主模型失败自动降级到备用模型。"""
        if settings.app.mock:
            # Mock 模式：返回结构化模拟输出，不发起任何真实 API 调用
            return mock_data.mock_unified_payload(prompt, system)
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        last_err: Exception | None = None
        for use_fallback in (False, True):
            try:
                client = self._get_client(fallback=use_fallback)
                model = self._cfg.fallback_model if use_fallback else self._cfg.model
                resp = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=temperature if temperature is not None else self._cfg.temperature,
                    max_tokens=max_tokens or self._cfg.max_tokens,
                )
                self._record(resp)
                return resp.choices[0].message.content or ""
            except Exception as exc:  # noqa: BLE001
                last_err = exc
                logger.warning(f"模型调用失败(fallback={use_fallback}): {exc}")
        raise RuntimeError(f"模型调用全部失败: {last_err}")

    async def generate_async(self, prompt: str, system: str = "", **kwargs) -> str:
        """异步生成（如需真异步可替换为 AsyncOpenAI）。"""
        return self.generate(prompt, system, **kwargs)

    # ---- 文本向量化 ----
    def embed(self, texts: list[str]) -> list[list[float]]:
        """批量文本向量化（用于 RAG / 记忆）。"""
        if settings.app.mock:
            return mock_data.mock_embeddings(texts)
        if OpenAI is None:
            raise RuntimeError("openai 未安装，请执行 pip install openai")
        client = OpenAI(
            base_url=self._cfg.embedding_base_url,
            api_key=self._cfg.embedding_api_key or "EMPTY",
        )
        resp = client.embeddings.create(model=self._cfg.embedding_model, input=texts)
        return [d.embedding for d in resp.data]

    # ---- 统计 ----
    def _record(self, resp) -> None:
        try:
            usage = resp.usage
            self._usage.prompt_tokens += usage.prompt_tokens or 0
            self._usage.completion_tokens += usage.completion_tokens or 0
            self._usage.calls += 1
        except Exception:  # noqa: BLE001
            pass

    def usage_summary(self) -> dict:
        """返回累计 token 消耗与调用次数（成本统计占位）。"""
        return {
            "calls": self._usage.calls,
            "prompt_tokens": self._usage.prompt_tokens,
            "completion_tokens": self._usage.completion_tokens,
        }
