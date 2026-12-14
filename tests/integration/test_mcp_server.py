"""Prueba de integración real del servidor MCP (proceso hijo por stdio).

La sesión MCP se abre y cierra dentro de la misma tarea asyncio (requisito de anyio),
por eso no se usa un fixture asíncrono.
"""

from app.kb_client import MCPKnowledgeClient


async def test_servidor_mcp_expone_tools_y_responde_igual_que_la_base_local(kb):
    client = MCPKnowledgeClient()
    await client.connect()
    try:
        assert set(client.tools) == {
            "normalize_ingredients", "get_pantry_basics", "check_diet",
            "get_substitutions", "search_ingredients",
        }
        items = ["2 huevos", "zapato", "pechuga de pollo"]
        assert await client.normalize_ingredients(items) == await kb.normalize_ingredients(items)
        assert await client.get_pantry_basics() == await kb.get_pantry_basics()
        assert await client.check_diet(["pollo", "arroz"], "vegetariano") == {
            "diet": "vegetariano", "compliant": False, "violations": ["pollo"]}
        assert await client.get_substitutions("pollo", "vegano") == ["tofu", "garbanzo"]
        assert "papa" in await client.search_ingredients("pa", 5)
    finally:
        await client.close()
