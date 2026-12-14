# Historial de cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) · Versionado [SemVer](https://semver.org/lang/es/).

## [1.0.0] — 2026-12-14
Primera versión entregada (presentación final).

### Agregado
- Specs: outcome, requerimientos/backlog, arquitectura (original y final), reglas de negocio,
  API, criterios de aceptación, modelo de datos, UX/UI, testing, deployment y AI log (#2).
- Configuración del repositorio: CI en GitHub Actions (ruff + pytest en Python 3.11/3.12),
  plantillas de issues y PR, agentes de desarrollo y skills de Claude Code (#1).
- Servidor MCP `recetia-kb`: catálogo de 102 ingredientes, 5 tools (`normalize_ingredients`,
  `get_pantry_basics`, `check_diet`, `get_substitutions`, `search_ingredients`), resource y prompt (#3).
- Proveedores LLM intercambiables: Ollama local (salida JSON estructurada), API compatible con
  OpenAI en la nube y FakeLLM para pruebas (#4).
- Pipeline multiagente: Router, Despensa, Chef, Ajustador y Calidad con orquestador supervisor y
  bucle de reflexión; reglas RN-01…RN-10 (#4, #5).
- API REST con FastAPI y persistencia SQLite (sesiones, recetas, mensajes, traza de agentes) (#6).
- Interfaz web: ingredientes con autocompletado, tarjetas de recetas, chat de ajustes, accesos
  rápidos y traza de agentes (#7).
- Script de evaluación con el LLM real y reporte en `docs/evals/` (#8).
- Docker y docker-compose (app + Ollama) (#9).

### Corregido
- RN-11: un ajuste posterior (p. ej. "menos ingredientes") sobre una receta vegetariana volvía
  a introducir carne; ahora la dieta se hereda de la receta de origen (#16, PR #20).
- El proveedor LLM reintenta una vez ante errores transitorios de red (#17, PR #21).

### Mejorado (feedback de la evaluación v1.0)
- Auto-corrección determinista de los ajustes cuando el LLM no cumple tras el bucle de reflexión:
  sustitutos MCP para la dieta, quitar exclusiones y reducir ingredientes de despensa (#17, PR #21).
  Ajustes que cumplen las restricciones: 50 % → 100 % (`docs/evals/eval-v1.1.md`).

### Cambiado
- RN-03: el agente Calidad también revisa la variedad del lote; el Chef recibe instrucciones de
  usar técnicas distintas (antes devolvía 3 variantes de "Pollo al ajillo").
- La UI sugiere 2 recetas por defecto para reducir el tiempo de respuesta con el modelo local.

## [0.1.0] — Propuesta
### Agregado
- Idea y alcance del proyecto enviados al profesor; arquitectura de alto nivel original (1 agente).
