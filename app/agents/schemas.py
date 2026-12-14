"""Esquemas JSON que se exigen al LLM (salida estructurada) y conversión segura a modelos."""

from __future__ import annotations

from typing import Any

from app.models import Recipe, RecipeIngredient

RECIPE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "description": {"type": "string"},
        "servings": {"type": "integer"},
        "time_minutes": {"type": "integer"},
        "difficulty": {"type": "string", "enum": ["fácil", "media", "difícil"]},
        "ingredients": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"name": {"type": "string"}, "quantity": {"type": "string"}},
                "required": ["name", "quantity"],
            },
        },
        "steps": {"type": "array", "items": {"type": "string"}},
        "tags": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["title", "description", "servings", "time_minutes", "ingredients", "steps"],
}

RECIPES_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"recipes": {"type": "array", "items": RECIPE_SCHEMA}},
    "required": ["recipes"],
}

ADJUST_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"summary": {"type": "string"}, "recipe": RECIPE_SCHEMA},
    "required": ["summary", "recipe"],
}

INTENT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "intent": {
            "type": "string",
            "enum": ["new_ingredients", "adjust_recipe", "out_of_scope", "help"],
        },
        "ingredients": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["intent", "ingredients"],
}

FOOD_CHECK_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "input": {"type": "string"},
                    "is_food": {"type": "boolean"},
                    "name": {"type": "string"},
                },
                "required": ["input", "is_food", "name"],
            },
        }
    },
    "required": ["items"],
}


def _to_int(value: Any, default: int) -> int:
    try:
        return int(float(str(value).split()[0]))
    except (ValueError, IndexError):
        return default


def recipe_from_llm(data: dict, **extra: Any) -> Recipe:
    """Convierte un dict del LLM en ``Recipe`` tolerando tipos imperfectos."""
    ingredients = []
    for item in data.get("ingredients") or []:
        if isinstance(item, str):
            ingredients.append(RecipeIngredient(name=item.strip()))
        elif isinstance(item, dict) and str(item.get("name", "")).strip():
            ingredients.append(
                RecipeIngredient(
                    name=str(item["name"]).strip(), quantity=str(item.get("quantity", "")).strip()
                )
            )
    steps = [str(s).strip() for s in data.get("steps") or [] if str(s).strip()]
    tags = [str(t).strip().lower() for t in data.get("tags") or [] if str(t).strip()]
    return Recipe(
        title=str(data.get("title", "")).strip() or "Receta sin título",
        description=str(data.get("description", "")).strip(),
        servings=_to_int(data.get("servings"), 2),
        time_minutes=_to_int(data.get("time_minutes"), 30),
        difficulty=str(data.get("difficulty", "fácil")) or "fácil",
        ingredients=ingredients,
        steps=steps,
        tags=tags[:6],
        **extra,
    )


def recipe_to_prompt(recipe: Recipe) -> dict:
    return {
        "title": recipe.title,
        "description": recipe.description,
        "servings": recipe.servings,
        "time_minutes": recipe.time_minutes,
        "difficulty": recipe.difficulty,
        "ingredients": [{"name": i.name, "quantity": i.quantity} for i in recipe.ingredients],
        "steps": recipe.steps,
        "tags": recipe.tags,
    }
