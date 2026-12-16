import time
from typing import Any

from openai import APIConnectionError, APITimeoutError, AzureOpenAI, OpenAI, RateLimitError

from config.settings import Settings, settings as default_settings
from src.metrics import CallMetrics, estimate_cost_usd


class LLMClient:
    def __init__(self, cfg: Settings = default_settings) -> None:
        self.cfg = cfg
        self.provider = cfg.llm_provider.lower()
        self.client, self.model = self._build_client()

    def _build_client(self) -> tuple[OpenAI | AzureOpenAI, str]:
        if self.provider == "azure":
            return (
                AzureOpenAI(
                    azure_endpoint=self.cfg.azure_openai_endpoint,
                    api_key=self.cfg.azure_openai_api_key,
                    api_version=self.cfg.azure_openai_api_version,
                    timeout=self.cfg.llm_timeout_seconds,
                    max_retries=0,
                ),
                self.cfg.azure_openai_deployment,
            )
        if self.provider == "ollama":
            return (
                OpenAI(
                    base_url=self.cfg.ollama_base_url,
                    api_key="ollama",
                    timeout=self.cfg.llm_timeout_seconds,
                    max_retries=0,
                ),
                self.cfg.ollama_model,
            )
        return (
            OpenAI(
                api_key=self.cfg.openai_api_key,
                timeout=self.cfg.llm_timeout_seconds,
                max_retries=0,
            ),
            self.cfg.openai_model,
        )

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> tuple[str, CallMetrics]:
        temp = self.cfg.llm_temperature if temperature is None else temperature
        max_tok = self.cfg.llm_max_tokens if max_tokens is None else max_tokens

        last_error: Exception | None = None
        for attempt in range(1, self.cfg.llm_max_retries + 1):
            start = time.perf_counter()
            try:
                response: Any = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temp,
                    max_tokens=max_tok,
                )
                latency_ms = (time.perf_counter() - start) * 1000
                usage = response.usage
                p_tok = usage.prompt_tokens if usage else 0
                c_tok = usage.completion_tokens if usage else 0
                t_tok = usage.total_tokens if usage else 0

                metrics = CallMetrics(
                    provider=self.provider,
                    model=self.model,
                    prompt_tokens=p_tok,
                    completion_tokens=c_tok,
                    total_tokens=t_tok,
                    latency_ms=round(latency_ms, 2),
                    estimated_cost_usd=round(estimate_cost_usd(self.model, p_tok, c_tok), 6),
                )
                content = response.choices[0].message.content or ""
                return content, metrics
            except (RateLimitError, APITimeoutError, APIConnectionError) as exc:
                last_error = exc
                if attempt == self.cfg.llm_max_retries:
                    break
                time.sleep(2 ** (attempt - 1))

        raise RuntimeError(
            f"Falha ao chamar o provedor '{self.provider}' após {self.cfg.llm_max_retries} tentativas: {last_error}"
        )
