# 🍳 RecetIA — Recetas con lo que tienes

> Proyecto final · Tópicos Especiales II · UTP FISC · 1GS-242 · II semestre 2026 · Prof. Regis Rivera
> Autor / director del proyecto: **Einar Delgado**

Aplicación web con **IA generativa multiagente** que, a partir de los ingredientes que tienes
disponibles, **sugiere recetas con sus pasos de preparación** y permite **pedir ajustes por chat**
(versión vegetariana o vegana, con menos ingredientes, sin un ingrediente, para N personas).

**Alcance:** sugerir y ajustar recetas. **No incluye** compras en línea, información nutricional
detallada ni registro de usuarios (el sistema rechaza esas solicitudes, regla RN-07).

![Arquitectura final](docs/diagrams/arquitectura-final.png)

## ✨ Características
- **5 agentes de IA** en tiempo de ejecución: Router, Despensa, Chef, Ajustador y Calidad, coordinados
  por un orquestador (patrón *supervisor*) con **bucle de reflexión** (Calidad → feedback → Chef/Ajustador).
- **Servidor MCP propio (`recetia-kb`)** con el catálogo de 102 ingredientes (incluye productos
  panameños), dietas y sustitutos: 5 tools, 1 resource y 1 prompt. Lo usan la app y Claude Code.
- **IA local por defecto** (Ollama + `qwen2.5:3b` en GPU) con salida JSON estructurada; también
  funciona con **cualquier API en la nube compatible con OpenAI** (Groq, OpenRouter, DeepSeek, OpenAI).
- **12 reglas de negocio** verificadas de forma determinista (`specs/business-rules.md`).
- **Traza de agentes** visible en la UI y persistida (`/api/stats/agents`).
- **112 pruebas automatizadas** (unitarias + integración + servidor MCP real), cobertura 95 %, CI en GitHub Actions.
- **Evaluación con el LLM real** (`scripts/eval_agents.py`, reportes en `docs/evals/`).

## 🚀 Ejecución rápida
Requisitos: Python 3.11+, [Ollama](https://ollama.com) (opcional si usas la nube o el modo demo).

```bash
git clone https://github.com/EinarDelgado/recetia.git
cd recetia
pip install -r requirements-dev.txt

ollama pull qwen2.5:3b                       # modelo local (1.9 GB)
python -m uvicorn app.main:app --port 8000   # abrir http://localhost:8000
```

Otras formas:
```bash
# Demo sin LLM (respuestas deterministas)
RECETIA_LLM_PROVIDER=fake python -m uvicorn app.main:app

# LLM en la nube (ej. Groq)
RECETIA_LLM_PROVIDER=openai OPENAI_BASE_URL=https://api.groq.com/openai/v1 \
OPENAI_API_KEY=... RECETIA_LLM_MODEL=llama-3.3-70b-versatile python -m uvicorn app.main:app

# Docker (app + Ollama)
docker compose up --build
```
Variables disponibles en [`.env.example`](.env.example).

## 🧪 Pruebas
```bash
python -m pytest --cov        # 112 pruebas, no requieren LLM (FakeLLM)
ruff check .                  # lint
python scripts/eval_agents.py # evaluación con el modelo real → docs/evals/latest.md
```

## 📈 Evaluación con el modelo real
| Versión | Recetas que cumplen las reglas | Ajustes que cumplen las restricciones |
|---|---|---|
| [v1.0](docs/evals/eval-v1.0.md) | 100 % | 50 % |
| [v1.1](docs/evals/eval-v1.1.md) (reintento + auto-corrección) | 92 % | 100 % |

## 🎤 Presentación
[`docs/presentacion/RecetIA-presentacion.pptx`](docs/presentacion/RecetIA-presentacion.pptx) (5 láminas).

## 🗂️ Estructura
```
app/
  agents/        orquestador + 5 agentes + esquemas JSON
  rules.py       reglas de negocio RN-xx (deterministas)
  llm.py         proveedores LLM: Ollama · OpenAI-compatible · Fake
  kb_client.py   cliente MCP (stdio) y cliente local
  storage.py     SQLite
  main.py        API FastAPI
  static/        interfaz web
mcp_server/      servidor MCP recetia-kb + catálogo JSON
tests/           unit/ + integration/
specs/           outcome · requirements · architecture · business-rules · api ·
                 acceptance-criteria · data-model · ux-ui · testing · deployment · ai-log
docs/            diagramas (Mermaid + PNG), evaluaciones, presentación
.claude/         agentes de desarrollo (6 roles) + skills
.github/         CI, plantillas de issues y PR
```

## 🤖 Desarrollo asistido por multiagentes
El proyecto se construyó con un equipo de agentes de desarrollo (Claude Code, `.claude/agents/`):
**product-owner, architect, developer, reviewer, qa-tester y devops**, dirigidos por el humano.
Ver [`AGENTS.md`](AGENTS.md), [`CLAUDE.md`](CLAUDE.md) y el registro completo en
[`specs/ai-log.md`](specs/ai-log.md).

- **Commits identificables:** `[agent:<rol>]` + `Co-Authored-By: Claude` para los agentes; `[human]` y los merges de PR para el director.
- **Flujo:** issue → rama (`feat/*`, `fix/*`, `docs/*`, `test/*`, `chore/*`) → PR con CI → review del agente `reviewer` → merge por el humano.

## 📚 Documentación (Specs)
| Spec | Contenido |
|------|-----------|
| [outcome](specs/outcome.md) | Problema, usuario, propuesta de valor, alcance, métricas |
| [requirements](specs/requirements.md) | RF/RNF, backlog de historias de usuario |
| [architecture](specs/architecture.md) | Arquitectura original vs final, agentes, flujos, ADRs |
| [business-rules](specs/business-rules.md) | RN-01 … RN-12 |
| [api](specs/api.md) | Endpoints REST + tools MCP |
| [acceptance-criteria](specs/acceptance-criteria.md) | CA-01 … CA-10 en Gherkin con su prueba |
| [data-model](specs/data-model.md) | Diagrama ER y documentos |
| [ux-ui](specs/ux-ui.md) | Flujo de pantalla y decisiones de diseño |
| [testing](specs/testing.md) | Estrategia de pruebas y resultados |
| [deployment](specs/deployment.md) | Local, Docker, nube |
| [ai-log](specs/ai-log.md) | AI Development Log |
| [CHANGELOG](CHANGELOG.md) | Historial de cambios |
