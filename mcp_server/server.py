"""Servidor MCP ``recetia-kb``.

Expone la base de conocimiento culinaria como herramientas MCP para que los
agentes de RecetIA (y también Claude Code durante el desarrollo) las consuman.

Ejecutar:  python -m mcp_server.server     (transporte stdio)
"""

from __future__ import annotations

import json

from mcp.server.fastmcp import FastMCP

from mcp_server.knowledge import get_knowledge_base

mcp = FastMCP("recetia-kb", log_level="WARNING")


@mcp.tool()
def normalize_ingredients(items: list[str]) -> dict:
    """Normaliza una lista de ingredientes escritos por el usuario.

    Devuelve los reconocidos (nombre canónico, categoría, si es de origen animal)
    y los que no se encuentran en el catálogo.
    """
    return get_knowledge_base().normalize(items)


@mcp.tool()
def get_pantry_basics() -> list[str]:
    """Ingredientes de despensa básica que se asume que todo usuario tiene."""
    return get_knowledge_base().pantry


@mcp.tool()
def check_diet(ingredients: list[str], diet: str) -> dict:
    """Verifica si una lista de ingredientes cumple una dieta (vegetariano | vegano)."""
    return get_knowledge_base().check_diet(ingredients, diet)


@mcp.tool()
def get_substitutions(ingredient: str, diet: str) -> list[str]:
    """Sugiere sustitutos de un ingrediente para cumplir una dieta."""
    return get_knowledge_base().substitutions(ingredient, diet)


@mcp.tool()
def search_ingredients(query: str, limit: int = 10) -> list[str]:
    """Busca ingredientes del catálogo (autocompletado)."""
    return get_knowledge_base().search(query, limit)


@mcp.resource("recetia://catalog")
def catalog() -> str:
    """Catálogo completo de ingredientes en JSON."""
    kb = get_knowledge_base()
    return json.dumps({"size": kb.size, "items": kb.search("", limit=kb.size)}, ensure_ascii=False)


@mcp.prompt()
def chef_system_prompt() -> str:
    """Prompt base sugerido para un agente chef que use esta base de conocimiento."""
    pantry = ", ".join(get_knowledge_base().pantry)
    return (
        "Eres un chef casero. Usa solo los ingredientes del usuario y la despensa "
        f"básica ({pantry}). Responde en español."
    )


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
