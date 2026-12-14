# Equipo de agentes

El proyecto usa **dos niveles de multiagentes**:

## 1. Agentes de desarrollo (construyen el software) — `.claude/agents/`
El humano actúa como **director del proyecto**: define el problema, prioriza, revisa y aprueba.

| Agente | Fase del ciclo | Responsabilidad | Entregables |
|--------|----------------|-----------------|-------------|
| `product-owner` | Idea, descubrimiento, requerimientos, backlog | Convierte la idea en outcome, historias de usuario, criterios de aceptación e issues | `specs/outcome.md`, `specs/requirements.md`, `specs/acceptance-criteria.md`, issues |
| `architect` | UX/UI, arquitectura | Diseña arquitectura, modelo de datos, contratos API, ADRs y diagramas | `specs/architecture.md`, `specs/data-model.md`, `specs/api.md`, `docs/diagrams/` |
| `developer` | Desarrollo | Implementa features en ramas `feat/*` siguiendo las specs | código en `app/`, `mcp_server/` |
| `reviewer` | Code review | Revisa cada PR contra specs, reglas RN y seguridad; deja comentarios | comentarios de PR |
| `qa-tester` | Testing | Escribe pruebas unitarias/integración, corre evaluaciones con el LLM real, reporta bugs | `tests/`, `docs/evals/`, issues `bug` |
| `devops` | Deployment | CI/CD, Docker, documentación de despliegue | `.github/workflows/`, `Dockerfile`, `specs/deployment.md` |

## 2. Agentes de la aplicación (resuelven el problema del usuario) — `app/agents/`
| Agente | Rol |
|--------|-----|
| Router | Coordinador: clasifica la intención del mensaje |
| Despensa | Normaliza ingredientes con MCP y valida los desconocidos con el LLM |
| Chef | Genera recetas (salida JSON estructurada) |
| Ajustador | Adapta la receta (vegetariana, menos ingredientes, sin X, porciones) |
| Calidad | Revisor: reglas de negocio + MCP, devuelve feedback (bucle de reflexión) |

Orquestación: patrón **supervisor** (`app/agents/orchestrator.py`) + **generador/revisor**.
