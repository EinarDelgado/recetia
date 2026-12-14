# Spec: Modelo de datos

Persistencia en **SQLite** (`data/recetia.db`, ver `app/storage.py`). Las recetas se guardan como
JSON (documento) más columnas indexables; los ajustes forman un árbol mediante `parent_id`.

```mermaid
erDiagram
    SESSIONS ||--o{ SESSION_INGREDIENTS : tiene
    SESSIONS ||--o{ RECIPES : genera
    SESSIONS ||--o{ MESSAGES : contiene
    SESSIONS ||--o{ AGENT_RUNS : registra
    RECIPES ||--o{ RECIPES : "ajuste de (parent_id)"

    SESSIONS {
        text id PK "uuid corto, anónimo"
        text created_at
        text updated_at
    }
    SESSION_INGREDIENTS {
        text session_id PK,FK
        text name PK "nombre canónico"
        text category "categoría del catálogo MCP"
        text raw_input "texto original del usuario"
    }
    RECIPES {
        text id PK
        text session_id FK
        text parent_id FK "receta original si es un ajuste"
        text title
        text adjustment "petición que originó el ajuste"
        text data "JSON del modelo Recipe"
        text created_at
    }
    MESSAGES {
        int id PK
        text session_id FK
        text role "user | assistant"
        text content
        text intent "new_ingredients | adjust_recipe | out_of_scope | help"
        text created_at
    }
    AGENT_RUNS {
        int id PK
        text session_id FK
        text agent "Router | Despensa | Chef | Ajustador | Calidad"
        text action
        text detail
        text status "ok | observaciones | error"
        int duration_ms
        text created_at
    }
```

## Documento `Recipe` (columna `recipes.data`)
| Campo | Tipo | Descripción |
|-------|------|-------------|
| id | str | Identificador |
| title, description | str | |
| servings | int | 1–12 (RN-04) |
| time_minutes | int | 5–240 (RN-04) |
| difficulty | str | fácil / media / difícil |
| ingredients | list[{name, quantity, available}] | `available=false` → el usuario no lo tiene |
| steps | list[str] | ≥ 3 (RN-04) |
| tags | list[str] | p. ej. `vegetariano`, `rápido` |
| parent_id / adjustment | str? | Trazabilidad de ajustes |
| warnings | list[str] | Reglas que no se pudieron cumplir |

## Catálogo de conocimiento (servidor MCP, `mcp_server/data/ingredients.json`)
| Entidad | Campos |
|---------|--------|
| categories | nombre → `{animal, flesh}` (20 categorías) |
| ingredients | `{name, category, synonyms[]}` (102 ingredientes, incluye productos panameños: ñame, otoe, guandú, culantro, achiote...) |
| pantry_basics | sal, pimienta, aceite, agua, azúcar |
| substitutions | ingrediente → `{vegetariano: [...], vegano: [...]}` |
