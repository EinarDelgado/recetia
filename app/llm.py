"""Abstracción del proveedor de LLM (local u en la nube).

- ``OllamaLLM``: modelos locales (por defecto qwen2.5:3b) con salida estructurada JSON-Schema.
- ``OpenAICompatibleLLM``: cualquier API compatible con OpenAI (OpenAI, Groq, OpenRouter, DeepSeek...).
- ``FakeLLM``: respuestas predefinidas para pruebas automatizadas deterministas.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from typing import Any, Protocol

import httpx

from app.config import Settings


class LLMError(RuntimeError):
    """Error al invocar o interpretar la respuesta del modelo."""


class LLM(Protocol):
    name: str

    async def complete_json(self, system: str, user: str, schema: dict[str, Any]) -> dict: ...


def parse_json(text: str) -> dict:
    """Extrae el primer objeto JSON de un texto (tolera ```json ...``` y texto extra)."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, flags=re.DOTALL)
    if fenced:
        text = fenced.group(1)
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise LLMError(f"La respuesta del modelo no contiene JSON: {text[:200]!r}") from None
        try:
            value = json.loads(text[start : end + 1])
        except json.JSONDecodeError as exc:
            raise LLMError(f"JSON inválido devuelto por el modelo: {exc}") from exc
    if not isinstance(value, dict):
        raise LLMError("Se esperaba un objeto JSON")
    return value


async def _post_with_retry(url: str, payload: dict, timeout: float, headers: dict | None = None,
                           retries: int = 1) -> httpx.Response:
    """POST con reintento ante errores transitorios de red (p. ej. Ollama recargando el modelo)."""
    last: Exception | None = None
    for _ in range(retries + 1):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
                return resp
        except httpx.TransportError as exc:
            last = exc
        except httpx.HTTPError as exc:
            raise LLMError(f"Error HTTP del proveedor LLM: {exc}") from exc
    raise LLMError(f"No se pudo contactar al proveedor LLM: {last!r}")


class OllamaLLM:
    def __init__(self, model: str, base_url: str, timeout: float, temperature: float):
        self.name = f"ollama:{model}"
        self._model = model
        self._url = base_url.rstrip("/") + "/api/chat"
        self._timeout = timeout
        self._temperature = temperature

    async def complete_json(self, system: str, user: str, schema: dict[str, Any]) -> dict:
        payload = {
            "model": self._model,
            "stream": False,
            "format": schema,
            "options": {"temperature": self._temperature},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        resp = await _post_with_retry(self._url, payload, self._timeout)
        return parse_json(resp.json()["message"]["content"])


class OpenAICompatibleLLM:
    def __init__(self, model: str, base_url: str, api_key: str, timeout: float, temperature: float):
        if not api_key:
            raise LLMError("OPENAI_API_KEY es requerido para el proveedor 'openai'")
        self.name = f"openai:{model}"
        self._model = model
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._headers = {"Authorization": f"Bearer {api_key}"}
        self._timeout = timeout
        self._temperature = temperature

    async def complete_json(self, system: str, user: str, schema: dict[str, Any]) -> dict:
        payload = {
            "model": self._model,
            "temperature": self._temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "system",
                    "content": f"{system}\nResponde SOLO con JSON que cumpla este esquema: "
                    f"{json.dumps(schema, ensure_ascii=False)}",
                },
                {"role": "user", "content": user},
            ],
        }
        resp = await _post_with_retry(self._url, payload, self._timeout, self._headers)
        return parse_json(resp.json()["choices"][0]["message"]["content"])


Responder = Callable[[str, str], dict]


class FakeLLM:
    """LLM de prueba. ``responders`` asocia una etiqueta (presente en el system prompt) a una función."""

    def __init__(self, responders: dict[str, Responder] | None = None):
        self.name = "fake"
        self.responders = responders or {}
        self.calls: list[dict[str, str]] = []

    async def complete_json(self, system: str, user: str, schema: dict[str, Any]) -> dict:
        self.calls.append({"system": system, "user": user})
        for tag, responder in self.responders.items():
            if tag in system:
                return responder(system, user)
        raise LLMError("FakeLLM sin respuesta configurada para este prompt")


def build_llm(settings: Settings) -> LLM:
    provider = settings.llm_provider.lower()
    if provider == "ollama":
        return OllamaLLM(
            settings.llm_model, settings.ollama_url, settings.llm_timeout, settings.llm_temperature
        )
    if provider == "openai":
        return OpenAICompatibleLLM(
            settings.llm_model,
            settings.openai_base_url,
            settings.openai_api_key,
            settings.llm_timeout,
            settings.llm_temperature,
        )
    if provider == "fake":
        from app.fake_responses import default_fake_llm

        return default_fake_llm()
    raise LLMError(f"Proveedor LLM desconocido: {settings.llm_provider}")
