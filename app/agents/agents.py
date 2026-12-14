"""Agentes especializados de RecetIA.

| Agente      | Rol                                                         | Herramientas        |
|-------------|-------------------------------------------------------------|---------------------|
| Router      | Clasifica la intención del mensaje del chat                 | reglas + LLM        |
| Despensa    | Normaliza ingredientes y descarta lo que no es comida       | MCP + LLM           |
| Chef        | Genera recetas con los ingredientes disponibles             | LLM + MCP (despensa)|
| Ajustador   | Modifica una receta según lo pedido en el chat              | LLM + MCP (sustit.) |
| Calidad     | Revisa reglas de negocio y devuelve retroalimentación       | reglas + MCP        |
"""

from __future__ import annotations

import json

from app import rules
from app.agents.base import Agent, Trace
from app.agents.schemas import (
    ADJUST_SCHEMA,
    FOOD_CHECK_SCHEMA,
    INTENT_SCHEMA,
    RECIPES_SCHEMA,
    recipe_from_llm,
    recipe_to_prompt,
)
from app.llm import LLMError
from app.models import Intent, Recipe, RecipeIngredient
from mcp_server.knowledge import normalize_text


class RouterAgent(Agent):
    name = "router"
    role = (
        "Eres el agente coordinador de un asistente de recetas. Clasificas el mensaje del usuario."
    )

    async def classify(
        self, message: str, has_recipes: bool, trace: Trace
    ) -> tuple[Intent, list[str]]:
        with trace.step("Router", "clasificar intención") as step:
            topic = rules.detect_out_of_scope(message)
            if topic:
                step.detail = f"fuera de alcance ({topic}) — regla RN-07"
                return Intent.OUT_OF_SCOPE, []
            if has_recipes and rules.looks_like_adjustment(message):
                step.detail = "ajuste de receta — regla por palabras clave"
                return Intent.ADJUST_RECIPE, []
            body = (
                "Intenciones posibles:\n"
                "- new_ingredients: el usuario lista ingredientes que tiene o pide recetas nuevas.\n"
                "- adjust_recipe: pide cambiar la receta actual (vegetariana, menos ingredientes, sin X...).\n"
                "- out_of_scope: compras, precios, calorías, nutrición o registro de usuarios.\n"
                "- help: saludo, duda sobre cómo usar la app u otro tema.\n"
                "Si es new_ingredients, extrae los ingredientes en 'ingredients' (nombres cortos)."
            )
            user = f"¿Hay recetas mostradas?: {'sí' if has_recipes else 'no'}\nMensaje: {message}"
            try:
                data = await self.llm.complete_json(self.system_prompt(body), user, INTENT_SCHEMA)
                intent = Intent(data.get("intent", "help"))
                ingredients = [str(i) for i in data.get("ingredients") or [] if str(i).strip()]
            except (LLMError, ValueError):
                intent, ingredients = Intent.HELP, []
            if intent == Intent.ADJUST_RECIPE and not has_recipes:
                intent = Intent.HELP
            if intent == Intent.NEW_INGREDIENTS and not ingredients:
                ingredients = [p for p in message.replace(" y ", ",").split(",") if p.strip()]
            step.detail = f"{intent.value} — clasificado por LLM"
            return intent, ingredients


class PantryAgent(Agent):
    name = "despensa"
    role = "Eres un experto en alimentos. Decides si cada texto es un ingrediente comestible."

    async def run(self, items: list[str], trace: Trace) -> tuple[list[dict], list[str]]:
        with trace.step("Despensa", "normalizar ingredientes (MCP normalize_ingredients)") as step:
            result = await self.kb.normalize_ingredients(items)
            recognized = [
                {"input": r["input"], "name": r["name"], "category": r["category"]}
                for r in result["recognized"]
            ]
            unknown: list[str] = result["unknown"]
            step.detail = f"{len(recognized)} reconocidos, {len(unknown)} desconocidos"
        discarded: list[str] = []
        if unknown:
            with trace.step("Despensa", "validar ingredientes desconocidos (LLM)") as step:
                body = (
                    "Para cada texto indica is_food=true si es un alimento o ingrediente de cocina "
                    "real, y en 'name' su nombre corto en singular y minúsculas."
                )
                try:
                    data = await self.llm.complete_json(
                        self.system_prompt(body), json.dumps(unknown, ensure_ascii=False),
                        FOOD_CHECK_SCHEMA,
                    )
                    verdicts = {normalize_text(v.get("input", "")): v for v in data.get("items", [])}
                except LLMError:
                    verdicts = {}
                known = {r["name"] for r in recognized}
                for raw in unknown:
                    v = verdicts.get(normalize_text(raw))
                    if v and v.get("is_food"):
                        name = str(v.get("name") or raw).strip().lower()
                        if name not in known:
                            known.add(name)
                            recognized.append({"input": raw, "name": name, "category": "otro"})
                    else:
                        discarded.append(raw)
                step.detail = f"aceptados: {len(unknown) - len(discarded)}, descartados: {discarded}"
        return recognized, discarded


class ChefAgent(Agent):
    name = "chef"
    role = "Eres un chef casero latinoamericano, práctico y creativo."

    async def generate(
        self,
        ingredients: list[str],
        pantry: list[str],
        count: int,
        trace: Trace,
        feedback: list[str] | None = None,
    ) -> list[Recipe]:
        action = "generar recetas" if not feedback else "regenerar recetas con feedback de Calidad"
        with trace.step("Chef", action) as step:
            body = (
                f"Propón {count} recetas DISTINTAS entre sí.\n"
                "Reglas obligatorias:\n"
                "1. Usa SOLO los ingredientes del usuario y la despensa básica. Como máximo "
                f"{rules.MAX_MISSING_INGREDIENTS} ingrediente extra.\n"
                f"2. Cada receta: al menos {rules.MIN_RECIPE_INGREDIENTS} ingredientes con cantidad "
                f"y al menos {rules.MIN_RECIPE_STEPS} pasos claros y detallados.\n"
                "3. time_minutes es el tiempo total en minutos; servings, las porciones.\n"
                "4. tags: etiquetas cortas como 'vegetariano', 'rápido', 'desayuno'.\n"
                "5. Nombres de ingredientes simples (ej. 'huevo', no '2 huevos grandes').\n"
                "6. Cada receta usa una técnica distinta (salteado, sopa, guiso, horno, ensalada, "
                "tortilla, arroz...) y su título describe SOLO ingredientes que la receta usa."
            )
            user = (
                f"Ingredientes del usuario: {', '.join(ingredients)}\n"
                f"Despensa básica disponible: {', '.join(pantry)}"
            )
            if feedback:
                user += "\nCorrige estos problemas detectados en la propuesta anterior:\n- " + "\n- ".join(
                    feedback
                )
            data = await self.llm.complete_json(self.system_prompt(body), user, RECIPES_SCHEMA)
            recipes = [recipe_from_llm(r) for r in (data.get("recipes") or [])[:count]]
            step.detail = ", ".join(r.title for r in recipes) or "sin recetas"
            if not recipes:
                raise LLMError("El agente Chef no devolvió recetas")
            return recipes


class AdjusterAgent(Agent):
    name = "ajustador"
    role = "Eres un chef que adapta recetas a lo que pide el comensal sin perder sabor."

    async def adjust(
        self,
        recipe: Recipe,
        request: str,
        constraints: rules.Constraints,
        substitutions: dict[str, list[str]],
        available: list[str],
        trace: Trace,
        feedback: list[str] | None = None,
    ) -> tuple[Recipe, str]:
        action = "ajustar receta" if not feedback else "re-ajustar con feedback de Calidad"
        with trace.step("Ajustador", action) as step:
            body = (
                "Modifica la receta según la petición del usuario y devuelve la receta COMPLETA "
                "ajustada (título, ingredientes con cantidad y todos los pasos actualizados).\n"
                "En 'summary' explica en una o dos frases qué cambiaste."
            )
            lines = [
                f"Receta actual: {json.dumps(recipe_to_prompt(recipe), ensure_ascii=False)}",
                f"Petición del usuario: {request}",
                f"Ingredientes que tiene el usuario: {', '.join(available)}",
            ]
            if constraints.describe():
                lines.append("Restricciones obligatorias: " + "; ".join(constraints.describe()))
            if substitutions:
                subs = "; ".join(f"{k} → {', '.join(v)}" for k, v in substitutions.items() if v)
                if subs:
                    lines.append(f"Sustitutos sugeridos por la base de conocimiento: {subs}")
            if feedback:
                lines.append("Corrige estos problemas:\n- " + "\n- ".join(feedback))
            data = await self.llm.complete_json(self.system_prompt(body), "\n".join(lines), ADJUST_SCHEMA)
            raw = data.get("recipe") or {}
            adjusted = recipe_from_llm(raw, parent_id=recipe.parent_id or recipe.id, adjustment=request)
            summary = str(data.get("summary", "")).strip() or "Receta ajustada."
            step.detail = summary[:160]
            return adjusted, summary


class QualityAgent(Agent):
    """Agente revisor: combina reglas deterministas con herramientas MCP."""

    name = "calidad"
    role = "Revisor de calidad de recetas."

    async def review(
        self,
        recipe: Recipe,
        available: list[str],
        pantry: list[str],
        trace: Trace,
        *,
        constraints: rules.Constraints | None = None,
        original: Recipe | None = None,
        allow_substitutes: bool = False,
    ) -> list[str]:
        with trace.step("Calidad", f"revisar «{recipe.title[:40]}»") as step:
            names = [i.name for i in recipe.ingredients]
            normalized = await self.kb.normalize_ingredients(names)
            canon = {r["input"]: normalize_text(r["name"]) for r in normalized["recognized"]}
            violations: list[str] = []
            if constraints and constraints.diet:
                diet = await self.kb.check_diet(names, constraints.diet)
                violations = diet["violations"]
            issues = rules.validate_recipe(
                recipe, available, pantry, canon,
                constraints=constraints, original=original,
                diet_violations=violations, allow_substitutes=allow_substitutes,
            )
            # Marca disponibilidad de cada ingrediente (se muestra en la UI)
            availability = rules.ingredient_availability(recipe, available, pantry, canon)
            recipe.ingredients = [
                RecipeIngredient(name=i.name, quantity=i.quantity, available=availability[i.name])
                for i in recipe.ingredients
            ]
            if constraints and constraints.diet and not violations and constraints.diet not in recipe.tags:
                recipe.tags.append(constraints.diet)
            step.status = "ok" if not issues else "observaciones"
            step.detail = "aprobada" if not issues else "; ".join(issues)[:240]
            return issues
