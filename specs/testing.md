# Spec: Estrategia de pruebas

## Pirámide de pruebas
| Nivel | Qué cubre | Archivos | LLM |
|-------|-----------|----------|-----|
| Unitarias | Reglas RN-xx, base de conocimiento, parser JSON, proveedores LLM, cada agente, storage | `tests/unit/` | FakeLLM |
| Integración | API completa (FastAPI + orquestador + agentes), UI estática, **servidor MCP real por stdio** | `tests/integration/` | FakeLLM |
| Automatizadas en CI | Todo lo anterior + lint, en Python 3.11 y 3.12, en cada PR | `.github/workflows/ci.yml` | — |
| Evaluación (evals) | Calidad de los agentes con el **modelo real** de punta a punta | `scripts/eval_agents.py` → `docs/evals/` | Ollama |
| Manual / exploratoria | Demo en navegador | — | Ollama |

## Por qué FakeLLM
Las salidas de un LLM no son deterministas: si las pruebas dependieran del modelo, fallarían al azar
y CI necesitaría GPU. `FakeLLM` (`app/fake_responses.py`) enruta por la etiqueta `[AGENTE:X]` del
prompt de sistema y devuelve respuestas construidas a partir de la entrada. Así las pruebas verifican
**la orquestación, las reglas y los contratos**, y la calidad del modelo se mide aparte con evals.

## Casos clave
- **Bucle de reflexión** (`test_bucle_de_reflexion_corrige_receta`): el primer intento del Chef incumple RN-02; se verifica que Calidad envía el feedback "RN-02" y que se entrega la receta corregida.
- **Fallo del LLM** (`test_error_del_llm_devuelve_422`): sin respuesta del modelo, la API responde 422 con un mensaje claro.
- **Fuera de alcance sin LLM** (`test_router_fuera_de_alcance_sin_llamar_al_llm`): RN-07 no consume tokens.
- **MCP real** (`test_mcp_server.py`): levanta `python -m mcp_server.server` y compara cada tool con la base local.

## Trazabilidad
Cada criterio de aceptación CA-xx está mapeado a su prueba en `specs/acceptance-criteria.md`.

## Resultados
| Versión | Pruebas | Cobertura | Eval: recetas OK | Eval: ajustes OK |
|---------|---------|-----------|------------------|------------------|
| 1.0 (antes de las mejoras) | 100 ✅ | 93.8 % | 10/10 (100 %) | 3/6 (50 %) |
| 1.1 (reintento de red + auto-corrección, #17) | 112 ✅ | 95 % | 11/12 (92 %) | 6/6 (100 %) |

Comandos:
```bash
python -m pytest --cov --cov-report=term-missing
python scripts/eval_agents.py --out docs/evals/latest.md
```
