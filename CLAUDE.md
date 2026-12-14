# CLAUDE.md — Guía para agentes de desarrollo

Proyecto **RecetIA**: aplicación web que sugiere y ajusta recetas con IA generativa multiagente.
El humano (Einar Delgado) es el **director del proyecto**: define alcance, aprueba PRs y hace merge.
Los agentes de desarrollo (`.claude/agents/`) apoyan en cada fase.

## Comandos
```bash
pip install -r requirements-dev.txt
python -m pytest --cov                 # pruebas + cobertura (no requieren LLM)
ruff check .                           # lint
python -m uvicorn app.main:app --port 8000   # app (requiere Ollama con qwen2.5:3b)
RECETIA_LLM_PROVIDER=fake python -m uvicorn app.main:app   # demo sin LLM
python scripts/eval_agents.py          # evaluación con el LLM real
```

## Reglas del repositorio
- Specs primero: cualquier cambio de comportamiento actualiza `specs/` (business-rules, api, acceptance-criteria).
- Cada regla de negocio tiene código `RN-xx` y al menos una prueba en `tests/unit/test_rules.py`.
- Las pruebas **nunca** llaman a un LLM real: usar `FakeLLM` (`app/fake_responses.py`).
- El conocimiento culinario vive en el servidor MCP (`mcp_server/`), no en los prompts.
- Ramas: `feat/*`, `fix/*`, `docs/*`, `test/*`, `chore/*`. Nunca commit directo a `main`.
- Commits: Conventional Commits. Los commits generados por agentes llevan el sufijo `[agent:<rol>]`
  y el trailer `Co-Authored-By: Claude`; los del humano llevan `[human]`.
- Todo PR referencia su issue (`Closes #n`) y requiere CI en verde + revisión del agente reviewer.
- Registrar en `specs/ai-log.md` cada sesión relevante con agentes (prompt, agente, resultado, correcciones humanas).

## MCP
`.mcp.json` registra el servidor `recetia-kb`; los agentes de desarrollo pueden consultar el catálogo
(p. ej. para escribir pruebas con ingredientes reales) con sus tools.

## Skills disponibles
- `.claude/skills/recipe-prompting/` — cómo escribir/ajustar prompts de los agentes runtime.
- `.claude/skills/business-rule/` — cómo agregar una regla RN-xx de punta a punta.
- `.claude/skills/git-workflow/` — flujo issue → rama → commits → PR → review → merge.
