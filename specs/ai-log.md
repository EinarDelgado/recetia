# AI Development Log

Registro de cómo se usó la IA (multiagentes) en cada fase del ciclo de desarrollo.
**Herramienta:** Claude Code (Claude Opus) con agentes de rol definidos en `.claude/agents/` ·
**Runtime:** Ollama `qwen2.5:3b` local · **Director:** Einar Delgado (humano).

## Resumen
| Fase | Agente(s) | Qué hizo la IA | Qué decidió / corrigió el humano |
|------|-----------|----------------|----------------------------------|
| Idea / descubrimiento | product-owner | Propuso el outcome, usuario objetivo y métricas | Definió el tema y el alcance (sin compras, nutrición ni registro) |
| Requerimientos / backlog | product-owner | RF/RNF, 10 historias, criterios Gherkin, issues | Priorizó ajustes vegetariano y "menos ingredientes" |
| UX/UI | architect | Wireframe de una pantalla y 3 pasos | Pidió traza de agentes visible para la demo |
| Arquitectura | architect | Pasó de 1 agente a 5 + MCP + reflexión, ADRs | Aprobó modelo local por defecto y nube opcional |
| Desarrollo | developer | Servidor MCP, agentes, API, UI | Revisó prompts y redujo recetas por defecto a 2 |
| Code review | reviewer | Comentarios en cada PR | Aceptó/rechazó sugerencias, hizo los merges |
| Testing | qa-tester | 112 pruebas, FakeLLM, script de evaluación | Validó el bug de dieta (#16) y priorizó la mejora (#17) |
| Deployment | devops | CI, Docker, guía de despliegue | Eligió GitHub Actions y SQLite |
| Feedback / mejoras | todos | Reporte de evaluación y backlog futuro | Seleccionó mejoras para la versión 1.1 |

## Sesiones

### S-01 · Descubrimiento y outcome — agente `product-owner`
**Prompt:**
> Actúa como product owner. Mi proyecto final es una app web que sugiere recetas con los ingredientes
> que el usuario tiene y permite pedir ajustes por chat (vegetariana, menos ingredientes). El alcance
> NO incluye compras, info nutricional ni registro. Ayúdame a definir el problema, el usuario objetivo
> y unas métricas de éxito medibles para `specs/outcome.md`.

**Resultado:** `specs/outcome.md` con problema, propuesta de valor, tabla de alcance y 5 métricas.
**Corrección humana:** se quitó la métrica "satisfacción del usuario (encuesta)" por no poder medirse antes de la entrega.

### S-02 · Requerimientos, backlog e issues — agente `product-owner`
**Prompt:**
> Con base en el outcome, escribe los requerimientos funcionales y no funcionales, un backlog de
> historias de usuario con puntos y los criterios de aceptación en Gherkin. Después crea los issues en
> GitHub con gh y etiquétalos.

**Resultado:** `specs/requirements.md`, `specs/acceptance-criteria.md`, issues #1–#9 (los PR #10–#15 implementan el backlog).
**Corrección humana:** se agregó RF-11 (mostrar la traza de agentes) para que se note el trabajo multiagente en la demo.

### S-03 · Arquitectura — agente `architect`
**Prompt:**
> Tengo una GTX 1070 con 8 GB y quiero usar un modelo local con Ollama (qwen2.5:3b). Propón una
> arquitectura multiagente para la app de recetas: qué agentes tendría, cómo se coordinan y dónde
> encaja MCP. Compárala con mi diagrama original de un solo agente y explica por qué cambiarías cosas.
> Documenta las decisiones como ADR.

**Resultado:** arquitectura de 5 agentes con patrón supervisor + bucle generador/revisor, servidor MCP
`recetia-kb` para el conocimiento culinario, 6 ADR en `specs/architecture.md`, diagramas Mermaid.
**Decisión humana:** usar reglas deterministas para el agente Calidad en lugar de un "LLM juez", porque con un modelo de 3B el juez sería lento y poco confiable.

### S-04 · Modelo de datos y API — agente `architect`
**Prompt:**
> Diseña el modelo de datos en SQLite (sin usuarios, sesiones anónimas) y los endpoints REST para
> sugerir recetas y chatear. Quiero guardar también qué agente hizo qué y cuánto tardó.

**Resultado:** `specs/data-model.md` (5 tablas, recetas versionadas con `parent_id`), `specs/api.md`.

### S-05 · Servidor MCP — agente `developer`
**Prompt:**
> Implementa un servidor MCP en Python con el SDK oficial que exponga un catálogo de ingredientes
> en español (incluye cosas de Panamá como ñame, otoe, culantro, guandú). Necesito tools para
> normalizar lo que escribe el usuario (plurales, cantidades, sinónimos), revisar si algo es
> vegetariano/vegano y sugerir sustitutos. Separa la lógica para poder probarla sin MCP.

**Resultado:** `mcp_server/knowledge.py` + `mcp_server/server.py` (5 tools, 1 resource, 1 prompt).
**Iteración:** la primera versión resolvía "caldo de pollo" como "pollo"; se corrigió indexando los alias sin palabras vacías.
**Nota técnica:** el SDK `mcp` 2.x renombró FastMCP; se fijó `mcp<2` para estabilidad.

### S-06 · Agentes y orquestador — agente `developer`
**Prompt:**
> Programa los agentes Router, Despensa, Chef, Ajustador y Calidad y un orquestador que los coordine.
> El Chef debe devolver JSON con un esquema fijo (usa structured outputs de Ollama). Si Calidad
> encuentra problemas, que el Chef lo intente otra vez con ese feedback, máximo un reintento.
> Deja una abstracción para poder cambiar a un modelo en la nube.

**Resultado:** `app/agents/`, `app/llm.py`, `app/rules.py`.
**Problema detectado en prueba manual:** el modelo devolvía 3 variantes de "Pollo al ajillo" (sin ajo).
**Corrección (humano + agente):** nueva regla RN-03 (variedad del lote) y regla 6 en el prompt del Chef (técnicas distintas, título solo con ingredientes usados).

### S-07 · Interfaz web — agente `developer`
**Prompt:**
> Hazme una interfaz sencilla en HTML/CSS/JS sin frameworks: a la izquierda los ingredientes como
> chips, en el centro las tarjetas de recetas y a la derecha el chat con botones rápidos para
> vegetariana, vegana y menos ingredientes. Marca los ingredientes que el usuario no tiene y muestra
> la traza de agentes.

**Resultado:** `app/static/` (index.html, styles.css, app.js).
**Corrección humana:** valor por defecto de 3 → 2 recetas (con 3 el modelo local tardaba ~60 s).

### S-08 · Pruebas — agente `qa-tester`
**Prompt:**
> Escribe pruebas unitarias y de integración con pytest para las reglas, los agentes, el storage y la
> API. No quiero depender del LLM en las pruebas, así que usa un LLM falso. Agrega una prueba que
> levante el servidor MCP de verdad. Cada criterio de aceptación debe tener su prueba.

**Resultado:** 98 pruebas iniciales, cobertura 93 %, `app/fake_responses.py`.
**Iteración:** la prueba MCP fallaba con *"cancel scope in a different task"* (fixture async de anyio); se reescribió dentro de una sola tarea.

### S-09 · Evaluación con el modelo real — agente `qa-tester`
**Prompt:**
> Crea un script que corra varios casos reales contra Ollama (ingredientes + un ajuste) y genere un
> reporte en markdown con cuántas recetas pasan las reglas, cuántos reintentos hubo y los tiempos.

**Resultado:** `scripts/eval_agents.py`, reportes en `docs/evals/`.

### S-10 · Bug de dieta en ajustes sucesivos — agente `qa-tester` + humano
**Hallazgo en la prueba end-to-end con el LLM real:** tras "Hazla vegetariana" y luego "con menos ingredientes", la receta
volvió a tener pollo.
**Prompt:**
> Encontré un bug: si hago una receta vegetariana y después pido menos ingredientes, vuelve a salir el
> pollo. Crea el issue con los pasos para reproducirlo, escribe primero una prueba que falle y luego
> corrígelo en una rama fix.

**Resultado:** issue #16, PR #20 (primer commit con la prueba en rojo, segundo con el fix), prueba `test_ajuste_posterior_conserva_dieta`, regla RN-11 (la dieta se hereda de las etiquetas de la receta de origen).

### S-11 · Mejora guiada por la evaluación — agentes `qa-tester` + `developer`
**Prompt:**
> La evaluación dio 100 % en recetas pero solo 50 % en ajustes, y un caso falló porque Ollama cortó la
> conexión. Propón cómo mejorarlo sin cambiar de modelo, impleméntalo con pruebas y vuelve a correr la
> evaluación para comparar.

**Resultado:** issue #17, PR #21: reintento ante errores de red + auto-corrección determinista con sustitutos MCP.
Evaluación v1.1: ajustes 100 % (antes 50 %).

### S-12 · CI/CD y Docker — agente `devops`
**Prompt:**
> Configura GitHub Actions para correr ruff y pytest con cobertura mínima de 85 % en Python 3.11 y
> 3.12 en cada PR, y agrega un Dockerfile y docker-compose con Ollama.

**Resultado:** `.github/workflows/ci.yml`, `Dockerfile`, `docker-compose.yml`, `specs/deployment.md`.

### S-13 · Code review — agente `reviewer`
**Prompt (por cada PR):**
> Revisa el PR #n contra las specs y las reglas de negocio. Fíjate en pruebas faltantes, manejo de
> errores del LLM y que no se salga del alcance. Deja tu revisión como comentario en el PR.

**Resultado:** comentarios de revisión en los PR (ver pestaña *Pull requests* del repositorio).

## Métricas de uso de IA
| Métrica | Valor |
|---------|-------|
| Agentes de desarrollo | 6 roles |
| Agentes runtime | 5 |
| Sesiones registradas | 13 |
| Issues creados (backlog + bug + mejora) | 11 |
| Pull Requests (todos con review del agente reviewer y CI) | 12 |
| Errores de la IA detectados y corregidos | 6 (alias MCP, recetas repetidas, prueba MCP async, isort en CI, `.gitignore` de `mcp_server/data`, dieta en ajustes) |

## Lecciones aprendidas
1. Los modelos pequeños (3B) necesitan **salida estructurada + reglas deterministas**; el bucle de reflexión corrigió las violaciones de dieta en las pruebas manuales.
2. Separar el conocimiento en **MCP** permitió probarlo aparte y reutilizarlo desde Claude Code.
3. Las **evaluaciones con el modelo real** encontraron problemas que las pruebas con FakeLLM no podían ver (#16, #17): ambos tipos de prueba se complementan.
4. El humano conserva el control: los agentes abren PRs y comentan, pero **solo el director hace merge**.
