from app.models import AgentStep
from tests.conftest import make_recipe


def test_sesion_ingredientes_y_recetas(storage):
    sid = storage.create_session()
    assert storage.session_exists(sid)
    assert not storage.session_exists("nope")

    storage.set_ingredients(sid, [{"name": "arroz", "category": "cereal", "input": "Arroz"},
                                  {"name": "huevo", "category": "huevo"}])
    assert storage.get_ingredients(sid) == ["arroz", "huevo"]
    storage.set_ingredients(sid, [{"name": "pasta"}])  # reemplaza la lista
    assert storage.get_ingredients(sid) == ["pasta"]

    r1, r2 = make_recipe(["a", "b"], title="Uno"), make_recipe(["a", "b"], title="Dos")
    storage.save_recipes(sid, [r1, r2])
    assert storage.get_recipe(sid, r1.id).title == "Uno"
    assert storage.get_recipe("otra", r1.id) is None
    assert [r.title for r in storage.list_recipes(sid)] == ["Uno", "Dos"]
    assert storage.latest_recipe(sid).title == "Dos"


def test_ajuste_guarda_referencia_a_receta_original(storage):
    sid = storage.create_session()
    original = make_recipe(["a", "b"], title="Original")
    adjusted = make_recipe(["a"], title="Ajustada", parent_id=original.id, adjustment="sin b")
    storage.save_recipes(sid, [original])
    storage.save_recipes(sid, [adjusted])
    saved = storage.get_recipe(sid, adjusted.id)
    assert saved.parent_id == original.id and saved.adjustment == "sin b"


def test_mensajes_y_vista_de_sesion(storage):
    sid = storage.create_session()
    storage.add_message(sid, "user", "hola")
    storage.add_message(sid, "assistant", "¿qué ingredientes tienes?", "help")
    view = storage.session_view(sid)
    assert [m.role for m in view.messages] == ["user", "assistant"]
    assert view.messages[1].intent == "help"


def test_traza_y_estadisticas_de_agentes(storage):
    sid = storage.create_session()
    storage.log_trace(sid, [
        AgentStep(agent="Chef", action="generar", duration_ms=100),
        AgentStep(agent="Chef", action="generar", duration_ms=300, status="error"),
        AgentStep(agent="Calidad", action="revisar", duration_ms=2),
    ])
    stats = {s["agent"]: s for s in storage.agent_stats()}
    assert stats["Chef"] == {"agent": "Chef", "runs": 2, "avg_ms": 200, "with_issues": 1}
    assert stats["Calidad"]["runs"] == 1
