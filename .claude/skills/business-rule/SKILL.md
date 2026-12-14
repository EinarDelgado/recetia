---
name: business-rule
description: Pasos para agregar o modificar una regla de negocio RN-xx de RecetIA de punta a punta (spec, código, agente Calidad, pruebas).
---
# Skill: agregar una regla de negocio

1. **Spec**: agrega la fila `RN-xx` en `specs/business-rules.md` (regla + dónde se aplica).
2. **Criterio**: agrega o actualiza el escenario Gherkin en `specs/acceptance-criteria.md`.
3. **Código**: implementa la verificación en `app/rules.py` como función pura. El mensaje de
   incumplimiento empieza con `"RN-xx: "` (el orquestador lo quita al mostrarlo al usuario).
4. **Agente**: si depende del contexto (dieta, receta original), conéctala en `QualityAgent.review`
   o en `Orchestrator`.
5. **Pruebas**: prueba unitaria en `tests/unit/test_rules.py` (caso que cumple y caso que incumple)
   + prueba de integración si cambia la API.
6. `ruff check . && python -m pytest`.
