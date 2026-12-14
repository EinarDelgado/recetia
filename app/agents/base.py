"""Clase base de los agentes de RecetIA."""

from __future__ import annotations

import time
from contextlib import contextmanager

from app.kb_client import KnowledgeClient
from app.llm import LLM
from app.models import AgentStep


class Trace:
    """Bitácora de lo que hace cada agente en una petición (se muestra en la UI)."""

    def __init__(self) -> None:
        self.steps: list[AgentStep] = []

    @contextmanager
    def step(self, agent: str, action: str):
        entry = AgentStep(agent=agent, action=action)
        start = time.perf_counter()
        try:
            yield entry
        except Exception as exc:
            entry.status = "error"
            entry.detail = entry.detail or str(exc)[:200]
            raise
        finally:
            entry.duration_ms = int((time.perf_counter() - start) * 1000)
            self.steps.append(entry)


class Agent:
    """Un agente = rol + prompt de sistema + herramientas (LLM y/o MCP)."""

    #: identificador usado en la traza y en los prompts (FakeLLM lo usa para enrutar)
    name: str = "agente"
    role: str = ""

    def __init__(self, llm: LLM, kb: KnowledgeClient):
        self.llm = llm
        self.kb = kb

    @property
    def tag(self) -> str:
        return f"[AGENTE:{self.name.upper()}]"

    def system_prompt(self, body: str) -> str:
        return f"{self.tag} {self.role}\n{body}\nResponde siempre en español y solo con JSON válido."
