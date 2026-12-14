"""Modelos de dominio y contratos de la API (Pydantic)."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

MAX_INGREDIENTS = 20


def _now() -> datetime:
    return datetime.now(UTC)


def new_id() -> str:
    return uuid4().hex[:12]


class Intent(StrEnum):
    NEW_INGREDIENTS = "new_ingredients"
    ADJUST_RECIPE = "adjust_recipe"
    OUT_OF_SCOPE = "out_of_scope"
    HELP = "help"


class RecipeIngredient(BaseModel):
    name: str
    quantity: str = ""
    available: bool = True  # False = el usuario no lo tiene (faltante o sustituto sugerido)


class Recipe(BaseModel):
    id: str = Field(default_factory=new_id)
    title: str
    description: str = ""
    servings: int = 2
    time_minutes: int = 30
    difficulty: str = "fácil"
    ingredients: list[RecipeIngredient]
    steps: list[str]
    tags: list[str] = Field(default_factory=list)
    parent_id: str | None = None  # receta original si esta es un ajuste
    adjustment: str | None = None  # descripción del ajuste aplicado
    warnings: list[str] = Field(default_factory=list)


class AgentStep(BaseModel):
    """Una entrada de la traza de agentes (observabilidad del pipeline)."""

    agent: str
    action: str
    detail: str = ""
    duration_ms: int = 0
    status: str = "ok"


# ---------------------------------------------------------------- API: entrada
class SuggestRequest(BaseModel):
    ingredients: list[str] = Field(..., min_length=1)
    max_recipes: int = Field(3, ge=1, le=3)

    @field_validator("ingredients")
    @classmethod
    def _clean(cls, value: list[str]) -> list[str]:
        cleaned = [v.strip() for v in value if v and v.strip()]
        if not cleaned:
            raise ValueError("Debe indicar al menos un ingrediente")
        if len(cleaned) > MAX_INGREDIENTS:
            raise ValueError(f"Máximo {MAX_INGREDIENTS} ingredientes por consulta")
        if any(len(v) > 60 for v in cleaned):
            raise ValueError("Cada ingrediente debe tener como máximo 60 caracteres")
        return cleaned


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=500)
    recipe_id: str | None = None


# ----------------------------------------------------------------- API: salida
class NormalizedIngredient(BaseModel):
    input: str
    name: str
    category: str


class SuggestResponse(BaseModel):
    session_id: str
    ingredients: list[NormalizedIngredient]
    discarded: list[str]
    recipes: list[Recipe]
    trace: list[AgentStep]
    warnings: list[str] = Field(default_factory=list)


class ChatResponse(BaseModel):
    session_id: str
    intent: Intent
    reply: str
    recipes: list[Recipe] = Field(default_factory=list)
    trace: list[AgentStep]


class Message(BaseModel):
    role: str
    content: str
    intent: str | None = None
    created_at: datetime = Field(default_factory=_now)


class SessionView(BaseModel):
    session_id: str
    created_at: datetime
    ingredients: list[str]
    recipes: list[Recipe]
    messages: list[Message]
