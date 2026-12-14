# Spec: Despliegue

| Modo | Comando | Uso |
|------|---------|-----|
| Local + GPU (por defecto) | `python -m uvicorn app.main:app --port 8000` | Desarrollo y demo (Ollama `qwen2.5:3b`) |
| Demo sin LLM | `RECETIA_LLM_PROVIDER=fake python -m uvicorn app.main:app` | Presentación sin GPU / respaldo |
| Nube (LLM) | `RECETIA_LLM_PROVIDER=openai OPENAI_BASE_URL=… OPENAI_API_KEY=… RECETIA_LLM_MODEL=…` | Respuesta más rápida |
| Docker | `docker compose up --build` y luego `docker compose exec ollama ollama pull qwen2.5:3b` | Entorno reproducible |

## Variables de entorno
| Variable | Por defecto | Descripción |
|----------|-------------|-------------|
| `RECETIA_LLM_PROVIDER` | `ollama` | `ollama` · `openai` · `fake` |
| `RECETIA_LLM_MODEL` | `qwen2.5:3b` | Modelo |
| `OLLAMA_URL` | `http://localhost:11434` | Servidor Ollama |
| `OPENAI_BASE_URL` / `OPENAI_API_KEY` | — | API compatible con OpenAI |
| `RECETIA_LLM_TIMEOUT` | `180` | Segundos |
| `RECETIA_LLM_TEMPERATURE` | `0.4` | Creatividad |
| `RECETIA_USE_MCP` | `true` | `false` usa la base de conocimiento en proceso |
| `RECETIA_DB_PATH` | `data/recetia.db` | Archivo SQLite |
| `RECETIA_MAX_RECIPES` | `3` | Máximo de recetas por consulta |

## Pipeline CI/CD
`.github/workflows/ci.yml` corre en cada push a `main` y en cada PR: instalación →
`ruff check` → `pytest` con cobertura mínima de 85 % (incluye levantar el servidor MCP real) →
publica el reporte JUnit. La rama `main` solo recibe cambios por PR con CI en verde.

## Verificación posterior al despliegue
`GET /api/health` debe responder `knowledge_base: "mcp-stdio"` y listar las 5 tools MCP.
