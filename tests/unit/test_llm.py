import httpx
import pytest

from app.agents.schemas import recipe_from_llm
from app.config import Settings
from app.llm import FakeLLM, LLMError, OllamaLLM, build_llm, parse_json


def test_parse_json_directo():
    assert parse_json('{"a": 1}') == {"a": 1}


def test_parse_json_con_bloque_de_codigo_y_think():
    text = '<think>razono...</think>Aquí tienes:\n```json\n{"ok": true}\n```'
    assert parse_json(text) == {"ok": True}


def test_parse_json_con_texto_alrededor():
    assert parse_json('Respuesta: {"x": [1, 2]} fin') == {"x": [1, 2]}


@pytest.mark.parametrize("text", ["sin json", "[1, 2]", "{malo: }"])
def test_parse_json_invalido(text):
    with pytest.raises(LLMError):
        parse_json(text)


def test_recipe_from_llm_tolera_tipos_imperfectos():
    recipe = recipe_from_llm(
        {
            "title": "  Arroz  ",
            "servings": "4 porciones",
            "time_minutes": "25.0",
            "ingredients": ["arroz", {"name": "huevo", "quantity": 2}, {"name": ""}],
            "steps": ["Uno", "", "Dos"],
            "tags": ["Rápido"],
        }
    )
    assert recipe.title == "Arroz"
    assert recipe.servings == 4 and recipe.time_minutes == 25
    assert [i.name for i in recipe.ingredients] == ["arroz", "huevo"]
    assert recipe.ingredients[1].quantity == "2"
    assert recipe.steps == ["Uno", "Dos"]
    assert recipe.tags == ["rápido"]


def test_recipe_from_llm_valores_por_defecto():
    recipe = recipe_from_llm({"servings": "muchas"})
    assert recipe.title == "Receta sin título"
    assert recipe.servings == 2 and recipe.time_minutes == 30


async def test_fake_llm_enruta_por_etiqueta():
    llm = FakeLLM({"[AGENTE:X]": lambda s, u: {"eco": u}})
    assert await llm.complete_json("[AGENTE:X] rol", "hola", {}) == {"eco": "hola"}
    with pytest.raises(LLMError):
        await llm.complete_json("[AGENTE:Y]", "hola", {})
    assert len(llm.calls) == 2


async def test_ollama_envia_esquema_y_parsea(monkeypatch):
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = request.read()
        return httpx.Response(200, json={"message": {"content": '{"recipes": []}'}})

    transport = httpx.MockTransport(handler)
    original = httpx.AsyncClient.__init__

    def patched(self, *args, **kwargs):
        kwargs["transport"] = transport
        original(self, *args, **kwargs)

    monkeypatch.setattr(httpx.AsyncClient, "__init__", patched)
    llm = OllamaLLM("qwen2.5:3b", "http://ollama:11434", 5, 0.2)
    assert await llm.complete_json("sys", "user", {"type": "object"}) == {"recipes": []}
    body = captured["body"].replace(b" ", b"")
    assert b'"format":{"type":"object"}' in body


def test_build_llm_proveedores():
    assert build_llm(Settings(llm_provider="ollama")).name.startswith("ollama:")
    assert build_llm(Settings(llm_provider="fake")).name == "fake"
    with pytest.raises(LLMError):
        build_llm(Settings(llm_provider="openai", openai_api_key=""))
    with pytest.raises(LLMError):
        build_llm(Settings(llm_provider="desconocido"))


async def test_ollama_reintenta_ante_error_de_red(monkeypatch):
    attempts = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["n"] += 1
        if attempts["n"] == 1:
            raise httpx.ConnectError("conexión cerrada")
        return httpx.Response(200, json={"message": {"content": '{"ok": true}'}})

    transport = httpx.MockTransport(handler)
    original = httpx.AsyncClient.__init__
    monkeypatch.setattr(httpx.AsyncClient, "__init__",
                        lambda self, *a, **k: original(self, *a, **{**k, "transport": transport}))
    llm = OllamaLLM("m", "http://ollama:11434", 5, 0.2)
    assert await llm.complete_json("s", "u", {}) == {"ok": True}
    assert attempts["n"] == 2


async def test_ollama_error_http_no_reintenta(monkeypatch):
    attempts = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["n"] += 1
        return httpx.Response(500, json={"error": "modelo no encontrado"})

    transport = httpx.MockTransport(handler)
    original = httpx.AsyncClient.__init__
    monkeypatch.setattr(httpx.AsyncClient, "__init__",
                        lambda self, *a, **k: original(self, *a, **{**k, "transport": transport}))
    with pytest.raises(LLMError):
        await OllamaLLM("m", "http://ollama:11434", 5, 0.2).complete_json("s", "u", {})
    assert attempts["n"] == 1
