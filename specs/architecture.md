# Spec: Arquitectura

## Arquitectura de alto nivel — ORIGINAL (propuesta inicial)
La propuesta enviada al profesor contemplaba un único agente conversacional:

```mermaid
flowchart LR
    U[Usuario] --> W[Aplicación web]
    W --> A[Agente IA de recetas]
    A --> L[(LLM)]
    W --> DB[(Historial)]
```

## Arquitectura de alto nivel — FINAL (implementada)
Durante el diseño se dividió el agente único en **5 agentes especializados** coordinados por un
**orquestador** (patrón *supervisor*), con un **bucle de reflexión** generador → revisor, y la
base de conocimiento culinaria se separó en un **servidor MCP**.

```mermaid
flowchart LR
    U[👤 Usuario] -->|HTTP/JSON| UI[Web UI<br/>HTML + JS]
    UI --> API[FastAPI<br/>/api/*]
    API --> ORQ{{Orquestador<br/>supervisor}}
    ORQ --> R[Agente Router<br/>intención]
    ORQ --> D[Agente Despensa<br/>normaliza]
    ORQ --> C[Agente Chef<br/>genera]
    ORQ --> AJ[Agente Ajustador<br/>modifica]
    ORQ --> Q[Agente Calidad<br/>revisa reglas]
    Q -. feedback .-> C
    Q -. feedback .-> AJ
    R & D & C & AJ --> LLM[(LLM<br/>Ollama qwen2.5:3b local<br/>o API nube)]
    D & AJ & Q & C -->|MCP stdio| MCP[[Servidor MCP<br/>recetia-kb]]
    MCP --> KB[(Catálogo de ingredientes<br/>dietas · sustitutos)]
    API --> DB[(SQLite<br/>sesiones · recetas ·<br/>mensajes · agent_runs)]
```

Diagramas fuente: `docs/diagrams/arquitectura-original.mmd`, `docs/diagrams/arquitectura-final.mmd`
(imágenes PNG en la misma carpeta).

### Cambios respecto a la original
| Cambio | Motivo |
|--------|--------|
| 1 agente → 5 agentes especializados | Un modelo pequeño (3B) rinde mejor con tareas acotadas; permite revisar y corregir. |
| Agente Calidad + reglas deterministas | Los LLM pequeños alucinan ingredientes; las reglas los detectan sin costo de tokens. |
| Servidor MCP `recetia-kb` | Desacopla el conocimiento culinario; lo reutilizan la app **y** Claude Code en desarrollo. |
| Traza de agentes persistida (`agent_runs`) | Observabilidad y métricas por agente (`/api/stats/agents`). |
| Proveedor LLM intercambiable | Local (privado, gratis) o nube (más rápido) sin cambiar código. |

## Componentes
| Componente | Tecnología | Archivo |
|------------|------------|---------|
| UI | HTML5, CSS, JavaScript vanilla | `app/static/` |
| API REST | Python 3.12, FastAPI, Pydantic v2 | `app/main.py`, `app/models.py` |
| Orquestador | asyncio, patrón supervisor + reflexión | `app/agents/orchestrator.py` |
| Agentes | Router, Despensa, Chef, Ajustador, Calidad | `app/agents/agents.py` |
| Reglas de negocio | Python puro | `app/rules.py` |
| LLM | Ollama (local) · API compatible OpenAI (nube) · FakeLLM (pruebas) | `app/llm.py` |
| Salida estructurada | JSON Schema enviado al LLM (`format`) | `app/agents/schemas.py` |
| Servidor MCP | SDK oficial `mcp` (FastMCP), transporte stdio | `mcp_server/server.py` |
| Cliente MCP | `mcp.ClientSession` con sesión persistente | `app/kb_client.py` |
| Persistencia | SQLite | `app/storage.py` |
| CI | GitHub Actions: ruff + pytest + cobertura | `.github/workflows/ci.yml` |

## Agentes de la aplicación (runtime)
| Agente | Responsabilidad | Usa LLM | Usa MCP |
|--------|-----------------|---------|---------|
| **Router** | Clasifica el mensaje: ingredientes nuevos, ajuste, ayuda, fuera de alcance. Reglas primero (rápido y sin costo), LLM como respaldo. | Sí (respaldo) | No |
| **Despensa** | Normaliza ingredientes (`normalize_ingredients`) y pregunta al LLM solo por los desconocidos. | Sí | Sí |
| **Chef** | Genera N recetas distintas con salida JSON estructurada. | Sí | Sí (`get_pantry_basics`, vía orquestador) |
| **Ajustador** | Reescribe la receta seleccionada según la petición, con sustitutos de `get_substitutions`. | Sí | Sí |
| **Calidad** | Aplica RN-02…RN-09, marca disponibilidad, verifica dieta con `check_diet`, detecta duplicados y devuelve feedback. | No (determinista) | Sí |

## Flujos
### Sugerir recetas
```mermaid
sequenceDiagram
    participant UI
    participant O as Orquestador
    participant D as Despensa
    participant M as MCP recetia-kb
    participant C as Chef
    participant Q as Calidad
    UI->>O: POST /suggestions {ingredients}
    O->>D: run(ingredients)
    D->>M: normalize_ingredients
    D-->>O: reconocidos + descartados
    O->>M: get_pantry_basics
    O->>C: generate(n)
    C-->>O: recetas (JSON)
    loop por receta
        O->>Q: review(receta)
        Q->>M: normalize_ingredients(receta)
    end
    alt hay incumplimientos
        O->>C: generate(feedback)
        O->>Q: review(nuevas)
    end
    O-->>UI: recetas + traza
```

### Ajustar por chat
Router → (dieta) MCP `check_diet` + `get_substitutions` → Ajustador → Calidad → (feedback) Ajustador → Calidad.

## Decisiones (ADR resumidas)
1. **ADR-01 – FastAPI + JS vanilla**: una sola tecnología de backend, UI sin build step para facilitar la demo.
2. **ADR-02 – qwen2.5:3b local por defecto**: corre en la GPU del equipo (GTX 1070, 8 GB), sin costo ni envío de datos; la nube es opcional.
3. **ADR-03 – Salida estructurada con JSON Schema**: reduce errores de parseo en modelos pequeños.
4. **ADR-04 – Reglas deterministas en lugar de "LLM-as-judge"** para Calidad: más rápido, reproducible y testeable.
5. **ADR-05 – MCP stdio con sesión persistente**: se abre una vez en el `lifespan` de FastAPI; si falla, respaldo `LocalKnowledgeClient` con la misma lógica.
6. **ADR-06 – SQLite**: suficiente para sesiones anónimas; sin servidor de BD que administrar.
