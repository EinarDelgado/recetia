# Spec: API REST

Base: `http://localhost:8000` · Formato: JSON · Documentación interactiva: `/docs` (OpenAPI/Swagger).

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/api/health` | Estado, versión, LLM activo, transporte de la base de conocimiento y tools MCP |
| POST | `/api/sessions` | Crea una sesión anónima → `201 {"session_id"}` |
| GET | `/api/sessions/{id}` | Ingredientes, recetas y mensajes de la sesión |
| POST | `/api/sessions/{id}/suggestions` | Sugiere recetas a partir de ingredientes |
| POST | `/api/sessions/{id}/chat` | Mensaje de chat (ajuste, ingredientes nuevos, ayuda) |
| GET | `/api/ingredients?q=&limit=` | Autocompletado de ingredientes (vía MCP `search_ingredients`) |
| GET | `/api/stats/agents` | Ejecuciones, tiempo promedio y observaciones por agente |

## POST `/api/sessions/{id}/suggestions`
Request:
```json
{ "ingredients": ["2 huevos", "arroz", "cebolla"], "max_recipes": 2 }
```
Validaciones (RN-01): 1–20 ingredientes, cada uno ≤ 60 caracteres, `max_recipes` 1–3.

Response `200`:
```json
{
  "session_id": "a1b2c3d4e5f6",
  "ingredients": [{"input": "2 huevos", "name": "huevo", "category": "huevo"}],
  "discarded": [],
  "recipes": [{
    "id": "9f8e7d6c5b4a", "title": "Arroz con huevo y cebolla", "description": "...",
    "servings": 2, "time_minutes": 20, "difficulty": "fácil",
    "ingredients": [{"name": "arroz", "quantity": "1 taza", "available": true}],
    "steps": ["...", "...", "..."], "tags": ["rápido"],
    "parent_id": null, "adjustment": null, "warnings": []
  }],
  "trace": [{"agent": "Despensa", "action": "normalizar ingredientes (MCP normalize_ingredients)",
             "detail": "3 reconocidos, 0 desconocidos", "duration_ms": 7, "status": "ok"}],
  "warnings": []
}
```

## POST `/api/sessions/{id}/chat`
Request:
```json
{ "message": "Hazla vegetariana", "recipe_id": "9f8e7d6c5b4a" }
```
`recipe_id` es opcional (por defecto la última receta). Response `200`:
```json
{
  "session_id": "a1b2c3d4e5f6",
  "intent": "adjust_recipe",
  "reply": "Reemplacé el pollo por tofu. Necesitarás conseguir: tofu.",
  "recipes": [{ "...": "receta ajustada con parent_id = receta original" }],
  "trace": [ ... ]
}
```
`intent` ∈ `new_ingredients | adjust_recipe | out_of_scope | help`.

## Errores
| Código | Cuándo |
|--------|--------|
| 404 | La sesión no existe |
| 422 | Validación de entrada (Pydantic) o error de negocio: ningún ingrediente válido, el LLM no respondió correctamente |

## MCP: servidor `recetia-kb` (stdio)
| Tool | Parámetros | Retorna |
|------|------------|---------|
| `normalize_ingredients` | `items: list[str]` | `{recognized: [{input, name, category, animal, flesh}], unknown: [str]}` |
| `get_pantry_basics` | — | `list[str]` |
| `check_diet` | `ingredients: list[str], diet: "vegetariano"\|"vegano"` | `{diet, compliant, violations}` |
| `get_substitutions` | `ingredient: str, diet: str` | `list[str]` |
| `search_ingredients` | `query: str, limit: int` | `list[str]` |

Resource: `recetia://catalog` · Prompt: `chef_system_prompt`.
