"""Pruebas unitarias de cada agente con FakeLLM y base de conocimiento local."""

import pytest

from app import rules
from app.agents.agents import AdjusterAgent, ChefAgent, PantryAgent, QualityAgent, RouterAgent
from app.agents.base import Trace
from app.llm import FakeLLM, LLMError
from app.models import Intent
from tests.conftest import make_recipe

PANTRY = ["sal", "pimienta", "aceite", "agua", "azúcar"]


async def test_router_fuera_de_alcance_sin_llamar_al_llm(kb):
    llm = FakeLLM()
    intent, _ = await RouterAgent(llm, kb).classify("¿cuántas calorías tiene?", True, Trace())
    assert intent == Intent.OUT_OF_SCOPE
    assert llm.calls == []


async def test_router_ajuste_por_palabras_clave(kb):
    trace = Trace()
    intent, _ = await RouterAgent(FakeLLM(), kb).classify("hazla vegetariana", True, trace)
    assert intent == Intent.ADJUST_RECIPE
    assert trace.steps[0].agent == "Router"


async def test_router_usa_llm_para_ingredientes(kb, fake_llm):
    intent, ings = await RouterAgent(fake_llm, kb).classify("tengo pasta, tomate", False, Trace())
    assert intent == Intent.NEW_INGREDIENTS
    assert ings == ["pasta", "tomate"]


async def test_router_ajuste_sin_recetas_se_convierte_en_ayuda(kb):
    llm = FakeLLM({"[AGENTE:ROUTER]": lambda s, u: {"intent": "adjust_recipe", "ingredients": []}})
    intent, _ = await RouterAgent(llm, kb).classify("cámbiala", False, Trace())
    assert intent == Intent.HELP


async def test_router_si_el_llm_falla_responde_ayuda(kb):
    intent, _ = await RouterAgent(FakeLLM(), kb).classify("hola", False, Trace())
    assert intent == Intent.HELP


async def test_pantry_agent_normaliza_y_descarta_lo_que_no_es_comida(kb, fake_llm):
    trace = Trace()
    recognized, discarded = await PantryAgent(fake_llm, kb).run(["2 huevos", "zapato"], trace)
    assert [r["name"] for r in recognized] == ["huevo"]
    assert discarded == ["zapato"]
    assert len(trace.steps) == 2


async def test_pantry_agent_acepta_comida_no_catalogada(kb):
    llm = FakeLLM({"[AGENTE:DESPENSA]": lambda s, u: {
        "items": [{"input": "Kale", "is_food": True, "name": "kale"}]}})
    recognized, discarded = await PantryAgent(llm, kb).run(["arroz", "Kale"], Trace())
    assert [r["name"] for r in recognized] == ["arroz", "kale"]
    assert discarded == []


async def test_chef_genera_la_cantidad_pedida(kb, fake_llm):
    recipes = await ChefAgent(fake_llm, kb).generate(["arroz", "huevo"], PANTRY, 2, Trace())
    assert len(recipes) == 2
    assert all(len(r.steps) >= 3 for r in recipes)


async def test_chef_incluye_feedback_en_el_prompt(kb, fake_llm):
    await ChefAgent(fake_llm, kb).generate(["arroz"], PANTRY, 1, Trace(), feedback=["RN-02: x"])
    assert "RN-02: x" in fake_llm.calls[-1]["user"]


async def test_chef_sin_recetas_lanza_error(kb):
    llm = FakeLLM({"[AGENTE:CHEF]": lambda s, u: {"recipes": []}})
    trace = Trace()
    with pytest.raises(LLMError):
        await ChefAgent(llm, kb).generate(["arroz"], PANTRY, 1, trace)
    assert trace.steps[-1].status == "error"


async def test_adjuster_aplica_sustitutos(kb, fake_llm):
    original = make_recipe(["pollo", "arroz"])
    adjusted, summary = await AdjusterAgent(fake_llm, kb).adjust(
        original, "hazla vegetariana", rules.Constraints(diet="vegetariano"),
        {"pollo": ["tofu"]}, ["pollo", "arroz"], Trace(),
    )
    assert [i.name for i in adjusted.ingredients] == ["tofu", "arroz"]
    assert adjusted.parent_id == original.id
    assert "tofu" in summary


async def test_quality_marca_disponibilidad_y_etiqueta_dieta(kb):
    recipe = make_recipe(["tofu", "arroz", "sal"])
    issues = await QualityAgent(FakeLLM(), kb).review(
        recipe, ["arroz"], PANTRY, Trace(), constraints=rules.Constraints(diet="vegetariano"),
        allow_substitutes=True,
    )
    assert issues == []
    assert [i.available for i in recipe.ingredients] == [False, True, True]
    assert "vegetariano" in recipe.tags


async def test_quality_detecta_violacion_de_dieta_via_kb(kb):
    recipe = make_recipe(["pechuga de pollo", "arroz"])
    trace = Trace()
    issues = await QualityAgent(FakeLLM(), kb).review(
        recipe, ["pollo", "arroz"], PANTRY, trace, constraints=rules.Constraints(diet="vegetariano"),
    )
    assert any(i.startswith("RN-05") for i in issues)
    assert trace.steps[-1].status == "observaciones"
