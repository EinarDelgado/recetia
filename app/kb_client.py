"""Cliente de la base de conocimiento.

Los agentes dependen de la interfaz ``KnowledgeClient``. En ejecución normal se usa
``MCPKnowledgeClient``, que habla con el servidor MCP ``recetia-kb`` por stdio.
``LocalKnowledgeClient`` llama a la misma lógica en proceso (pruebas / respaldo).
"""

from __future__ import annotations

import json
import sys
from contextlib import AsyncExitStack
from typing import Any, Protocol

from mcp_server.knowledge import get_knowledge_base


class KnowledgeClient(Protocol):
    transport: str

    async def normalize_ingredients(self, items: list[str]) -> dict: ...
    async def get_pantry_basics(self) -> list[str]: ...
    async def check_diet(self, ingredients: list[str], diet: str) -> dict: ...
    async def get_substitutions(self, ingredient: str, diet: str) -> list[str]: ...
    async def search_ingredients(self, query: str, limit: int = 10) -> list[str]: ...


class LocalKnowledgeClient:
    transport = "local"

    def __init__(self) -> None:
        self._kb = get_knowledge_base()

    async def normalize_ingredients(self, items: list[str]) -> dict:
        return self._kb.normalize(items)

    async def get_pantry_basics(self) -> list[str]:
        return list(self._kb.pantry)

    async def check_diet(self, ingredients: list[str], diet: str) -> dict:
        return self._kb.check_diet(ingredients, diet)

    async def get_substitutions(self, ingredient: str, diet: str) -> list[str]:
        return self._kb.substitutions(ingredient, diet)

    async def search_ingredients(self, query: str, limit: int = 10) -> list[str]:
        return self._kb.search(query, limit)


class MCPKnowledgeClient:
    """Mantiene una sesión MCP abierta con ``python -m mcp_server.server``."""

    transport = "mcp-stdio"

    def __init__(self) -> None:
        self._stack: AsyncExitStack | None = None
        self._session: Any = None
        self.tools: list[str] = []

    async def connect(self) -> None:
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        params = StdioServerParameters(command=sys.executable, args=["-m", "mcp_server.server"])
        self._stack = AsyncExitStack()
        read, write = await self._stack.enter_async_context(stdio_client(params))
        self._session = await self._stack.enter_async_context(ClientSession(read, write))
        await self._session.initialize()
        listed = await self._session.list_tools()
        self.tools = [t.name for t in listed.tools]

    async def close(self) -> None:
        if self._stack is not None:
            await self._stack.aclose()
            self._stack = None

    async def _call(self, tool: str, args: dict) -> Any:
        if self._session is None:
            raise RuntimeError("Sesión MCP no inicializada")
        result = await self._session.call_tool(tool, args)
        if result.isError:
            raise RuntimeError(f"Error en tool MCP {tool}: {result.content}")
        structured = getattr(result, "structuredContent", None)
        if structured is not None:
            # FastMCP envuelve los resultados que no son objetos en {"result": ...}
            if set(structured) == {"result"}:
                return structured["result"]
            return structured
        text = "".join(getattr(c, "text", "") for c in result.content)
        return json.loads(text) if text else None

    async def normalize_ingredients(self, items: list[str]) -> dict:
        return await self._call("normalize_ingredients", {"items": items})

    async def get_pantry_basics(self) -> list[str]:
        return await self._call("get_pantry_basics", {})

    async def check_diet(self, ingredients: list[str], diet: str) -> dict:
        return await self._call("check_diet", {"ingredients": ingredients, "diet": diet})

    async def get_substitutions(self, ingredient: str, diet: str) -> list[str]:
        return await self._call("get_substitutions", {"ingredient": ingredient, "diet": diet})

    async def search_ingredients(self, query: str, limit: int = 10) -> list[str]:
        return await self._call("search_ingredients", {"query": query, "limit": limit})
