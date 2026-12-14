"""Pruebas de integración de la API (FastAPI + orquestador + agentes con FakeLLM)."""

from app.llm import FakeLLM


def test_health(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["llm"] == "fake"
    assert body["knowledge_base"] == "local"


def test_sesion_inexistente_404(client):
    assert client.get("/api/sessions/nope").status_code == 404
    assert client.post("/api/sessions/nope/chat", json={"message": "hola"}).status_code == 404


def test_sugerir_recetas_flujo_completo(client, session_id):
    resp = client.post(
        f"/api/sessions/{session_id}/suggestions",
        json={"ingredients": ["2 huevos", "arroz", "zapato"], "max_recipes": 2},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert [i["name"] for i in body["ingredients"]] == ["huevo", "arroz"]
    assert body["discarded"] == ["zapato"]
    assert len(body["recipes"]) == 2
    agents = [s["agent"] for s in body["trace"]]
    assert agents[:3] == ["Despensa", "Despensa", "Chef"]
    assert "Calidad" in agents
    # Todas las recetas usan ingredientes disponibles o de despensa
    for recipe in body["recipes"]:
        assert all(i["available"] for i in recipe["ingredients"])
    session = client.get(f"/api/sessions/{session_id}").json()
    assert session["ingredients"] == ["huevo", "arroz"]
    assert len(session["recipes"]) == 2
    assert len(session["messages"]) == 2


def test_validaciones_de_entrada(client, session_id):
    url = f"/api/sessions/{session_id}/suggestions"
    assert client.post(url, json={"ingredients": []}).status_code == 422
    assert client.post(url, json={"ingredients": ["  "]}).status_code == 422
    assert client.post(url, json={"ingredients": [f"i{n}" for n in range(21)]}).status_code == 422
    assert client.post(url, json={"ingredients": ["x" * 61]}).status_code == 422
    assert client.post(url, json={"ingredients": ["arroz"], "max_recipes": 4}).status_code == 422


def test_solo_ingredientes_invalidos_devuelve_422(client, session_id):
    resp = client.post(f"/api/sessions/{session_id}/suggestions",
                       json={"ingredients": ["zapato", "piedra"]})
    assert resp.status_code == 422
    assert "zapato" in resp.json()["detail"]


def test_chat_ajuste_vegetariano(client, session_id):
    client.post(f"/api/sessions/{session_id}/suggestions",
                json={"ingredients": ["pollo", "arroz", "cebolla"], "max_recipes": 1})
    resp = client.post(f"/api/sessions/{session_id}/chat", json={"message": "Hazla vegetariana"})
    body = resp.json()
    assert body["intent"] == "adjust_recipe"
    recipe = body["recipes"][0]
    names = [i["name"] for i in recipe["ingredients"]]
    assert "pollo" not in names and "tofu" in names
    assert "vegetariano" in recipe["tags"]
    assert recipe["parent_id"] is not None
    assert "conseguir: tofu" in body["reply"]
    assert [s["agent"] for s in body["trace"]][:2] == ["Router", "Ajustador"]


def test_chat_menos_ingredientes_sobre_receta_seleccionada(client, session_id):
    data = client.post(f"/api/sessions/{session_id}/suggestions",
                       json={"ingredients": ["pasta", "tomate", "cebolla", "ajo"],
                             "max_recipes": 2}).json()
    target = data["recipes"][1]
    body = client.post(f"/api/sessions/{session_id}/chat",
                       json={"message": "hazla con menos ingredientes",
                             "recipe_id": target["id"]}).json()
    adjusted = body["recipes"][0]
    assert adjusted["parent_id"] == target["id"]
    assert len(adjusted["ingredients"]) < len(target["ingredients"])
    assert adjusted["warnings"] == []


def test_chat_fuera_de_alcance(client, session_id):
    body = client.post(f"/api/sessions/{session_id}/chat",
                       json={"message": "¿Dónde compro los ingredientes?"}).json()
    assert body["intent"] == "out_of_scope"
    assert "fuera de lo que puedo hacer" in body["reply"]
    assert body["recipes"] == []


def test_chat_ingredientes_nuevos(client, session_id):
    body = client.post(f"/api/sessions/{session_id}/chat",
                       json={"message": "tengo pasta, tomate y queso"}).json()
    assert body["intent"] == "new_ingredients"
    assert len(body["recipes"]) == 3
    assert body["reply"].startswith("Con pasta, tomate, queso")


def test_chat_ajuste_sin_recetas_pide_ingredientes(client, session_id):
    body = client.post(f"/api/sessions/{session_id}/chat", json={"message": "hola"}).json()
    assert body["intent"] == "help"


def test_bucle_de_reflexion_corrige_receta(client, session_id, fake_llm):
    """Si el Chef incumple RN-02, Calidad devuelve feedback y el Chef regenera."""
    calls = {"n": 0}

    def chef(system, user):
        calls["n"] += 1
        bad = calls["n"] == 1
        ings = ["arroz", "queso", "jamón"] if bad else ["arroz", "huevo"]
        return {"recipes": [{"title": "Arroz" + (" malo" if bad else " bueno"),
                             "description": "", "servings": 2, "time_minutes": 20,
                             "ingredients": [{"name": i, "quantity": "1"} for i in ings],
                             "steps": ["a", "b", "c"]}]}

    fake_llm.responders["[AGENTE:CHEF]"] = chef
    body = client.post(f"/api/sessions/{session_id}/suggestions",
                       json={"ingredients": ["arroz", "huevo"], "max_recipes": 1}).json()
    assert calls["n"] == 2
    assert body["recipes"][0]["title"] == "Arroz bueno"
    assert "RN-02" in fake_llm.calls[-1]["user"]


def test_error_del_llm_devuelve_422(kb, storage):
    from fastapi.testclient import TestClient

    from app.config import Settings
    from app.main import create_app

    app = create_app(settings=Settings(use_mcp=False), llm=FakeLLM(), kb=kb, storage=storage)
    with TestClient(app) as c:
        sid = c.post("/api/sessions").json()["session_id"]
        resp = c.post(f"/api/sessions/{sid}/suggestions", json={"ingredients": ["arroz"]})
        assert resp.status_code == 422
        assert "modelo de IA" in resp.json()["detail"]


def test_busqueda_de_ingredientes_y_estadisticas(client, session_id):
    assert "papa" in client.get("/api/ingredients?q=pa").json()["items"]
    client.post(f"/api/sessions/{session_id}/suggestions", json={"ingredients": ["arroz"]})
    agents = {a["agent"] for a in client.get("/api/stats/agents").json()["agents"]}
    assert {"Despensa", "Chef", "Calidad"} <= agents
