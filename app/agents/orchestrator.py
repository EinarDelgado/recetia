"""Orquestador multiagente (patrón *supervisor* + bucle de reflexión generador/revisor).

Flujo de sugerencias:  Despensa → Chef → Calidad → (Chef con feedback) → Calidad
Flujo de chat:         Router → {Despensa/Chef/Calidad | Ajustador/Calidad | respuesta directa}
"""

from __future__ import annotations

from app import rules
from app.agents.agents import AdjusterAgent, ChefAgent, PantryAgent, QualityAgent, RouterAgent
from app.agents.base import Trace
from app.kb_client import KnowledgeClient
from app.llm import LLM, LLMError
from app.models import (
    ChatResponse,
    Intent,
    NormalizedIngredient,
    Recipe,
    SuggestResponse,
)
from app.storage import Storage

MAX_REVIEW_ROUNDS = 1  # reintentos del bucle de reflexión

HELP_TEXT = (
    "Escríbeme los ingredientes que tienes (por ejemplo: «tengo arroz, huevo y cebolla») y te "
    "sugiero recetas. Luego puedes pedir ajustes como «hazla vegetariana», «con menos "
    "ingredientes» o «sin cebolla»."
)
OUT_OF_SCOPE_TEXT = (
    "Lo siento, {topic} está fuera de lo que puedo hacer. Puedo sugerirte recetas con tus "
    "ingredientes y ajustarlas (vegetariana, con menos ingredientes, sin algún ingrediente...)."
)


class DomainError(Exception):
    """Error de negocio que se muestra al usuario (HTTP 422)."""


class Orchestrator:
    def __init__(self, llm: LLM, kb: KnowledgeClient, storage: Storage, max_recipes: int = 3):
        self.llm = llm
        self.kb = kb
        self.storage = storage
        self.max_recipes = max_recipes
        self.router = RouterAgent(llm, kb)
        self.pantry_agent = PantryAgent(llm, kb)
        self.chef = ChefAgent(llm, kb)
        self.adjuster = AdjusterAgent(llm, kb)
        self.quality = QualityAgent(llm, kb)

    # --------------------------------------------------------------- sugerir
    async def suggest(self, sid: str, raw_ingredients: list[str], count: int | None = None,
                      trace: Trace | None = None) -> SuggestResponse:
        trace = trace or Trace()
        count = min(count or self.max_recipes, self.max_recipes)
        recognized, discarded = await self.pantry_agent.run(raw_ingredients, trace)
        if not recognized:
            self.storage.log_trace(sid, trace.steps)
            raise DomainError(
                "Ninguno de los elementos indicados es un ingrediente válido: " + ", ".join(discarded)
            )
        self.storage.set_ingredients(sid, recognized)
        available = [r["name"] for r in recognized]
        pantry = await self.kb.get_pantry_basics()

        try:
            recipes = await self.chef.generate(available, pantry, count, trace)
            recipes = await self._review_loop(recipes, available, pantry, trace)
        except LLMError as exc:
            self.storage.log_trace(sid, trace.steps)
            raise DomainError(f"El modelo de IA no respondió correctamente: {exc}") from exc

        self.storage.save_recipes(sid, recipes)
        self.storage.log_trace(sid, trace.steps)
        warnings = [f"Se ignoró «{d}»: no parece un ingrediente." for d in discarded]
        return SuggestResponse(
            session_id=sid,
            ingredients=[NormalizedIngredient(**r) for r in recognized],
            discarded=discarded,
            recipes=recipes,
            trace=trace.steps,
            warnings=warnings,
        )

    async def _review_loop(self, recipes: list[Recipe], available: list[str], pantry: list[str],
                           trace: Trace) -> list[Recipe]:
        reviewed = [(r, await self.quality.review(r, available, pantry, trace)) for r in recipes]
        reviewed = self._flag_duplicates(reviewed, trace)
        for _ in range(MAX_REVIEW_ROUNDS):
            failing = [(r, issues) for r, issues in reviewed if issues]
            if not failing:
                break
            feedback = sorted({i for _, issues in failing for i in issues})
            keep = [r.title for r, issues in reviewed if not issues]
            if keep:
                feedback.append("No repitas estas recetas ya aprobadas: " + ", ".join(keep))
            try:
                retry = await self.chef.generate(available, pantry, len(failing), trace, feedback)
            except LLMError:
                break
            new_reviewed = [(r, await self.quality.review(r, available, pantry, trace)) for r in retry]
            # Se reemplaza cada receta fallida si la nueva tiene menos incumplimientos.
            replacements = iter(new_reviewed)
            merged = []
            for recipe, issues in reviewed:
                if issues:
                    candidate = next(replacements, None)
                    if candidate and len(candidate[1]) <= len(issues):
                        merged.append(candidate)
                        continue
                merged.append((recipe, issues))
            reviewed = self._flag_duplicates(merged, trace)
        out = []
        for recipe, issues in reviewed:
            recipe.warnings = [_friendly(i) for i in issues]
            out.append(recipe)
        return out

    @staticmethod
    def _flag_duplicates(reviewed: list[tuple[Recipe, list[str]]],
                         trace: Trace) -> list[tuple[Recipe, list[str]]]:
        """El agente Calidad también revisa el lote completo: recetas repetidas (RN-03)."""
        with trace.step("Calidad", "revisar variedad del lote (RN-03)") as step:
            dups = rules.duplicate_titles([r for r, _ in reviewed])
            out = []
            for idx, (recipe, issues) in enumerate(reviewed):
                issues = [i for i in issues if not i.startswith("RN-03")]
                if idx in dups:
                    issues.append(f"RN-03: «{recipe.title}» es muy parecida a «{dups[idx]}»")
                out.append((recipe, issues))
            step.status = "ok" if not dups else "observaciones"
            step.detail = "recetas variadas" if not dups else f"{len(dups)} receta(s) repetida(s)"
            return out

    # ------------------------------------------------------------------ chat
    async def chat(self, sid: str, message: str, recipe_id: str | None = None) -> ChatResponse:
        trace = Trace()
        self.storage.add_message(sid, "user", message)
        has_recipes = self.storage.latest_recipe(sid) is not None
        intent, ingredients = await self.router.classify(message, has_recipes, trace)

        recipes: list[Recipe] = []
        if intent == Intent.OUT_OF_SCOPE:
            topic = rules.detect_out_of_scope(message) or "ese tema"
            reply = OUT_OF_SCOPE_TEXT.format(topic=topic)
        elif intent == Intent.HELP:
            reply = HELP_TEXT
        elif intent == Intent.NEW_INGREDIENTS:
            try:
                result = await self.suggest(sid, ingredients, trace=trace)
                recipes = result.recipes
                reply = "Con " + ", ".join(i.name for i in result.ingredients) + \
                    f" te propongo {len(recipes)} receta(s): " + "; ".join(r.title for r in recipes) + "."
                if result.discarded:
                    reply += " Ignoré: " + ", ".join(result.discarded) + "."
            except DomainError as exc:
                reply = str(exc)
        else:
            try:
                recipe, reply = await self._adjust(sid, message, recipe_id, trace)
                recipes = [recipe]
            except DomainError as exc:
                reply = str(exc)

        self.storage.add_message(sid, "assistant", reply, intent.value)
        if intent != Intent.NEW_INGREDIENTS:  # suggest() ya registró su traza
            self.storage.log_trace(sid, trace.steps)
        return ChatResponse(session_id=sid, intent=intent, reply=reply, recipes=recipes,
                            trace=trace.steps)

    async def _adjust(self, sid: str, message: str, recipe_id: str | None,
                      trace: Trace) -> tuple[Recipe, str]:
        original = self.storage.get_recipe(sid, recipe_id) if recipe_id else None
        original = original or self.storage.latest_recipe(sid)
        if original is None:
            raise DomainError("Primero indícame tus ingredientes para sugerirte una receta.")
        available = self.storage.get_ingredients(sid)
        pantry = await self.kb.get_pantry_basics()
        constraints = rules.inherit_diet(rules.extract_constraints(message), original.tags, message)

        substitutions: dict[str, list[str]] = {}
        if constraints.diet:
            with trace.step("Ajustador", "consultar sustitutos (MCP get_substitutions)") as step:
                names = [i.name for i in original.ingredients]
                diet = await self.kb.check_diet(names, constraints.diet)
                for bad in diet["violations"]:
                    substitutions[bad] = await self.kb.get_substitutions(bad, constraints.diet)
                step.detail = str(substitutions) if substitutions else "la receta ya cumple la dieta"

        try:
            adjusted, summary = await self.adjuster.adjust(
                original, message, constraints, substitutions, available, trace
            )
            issues = await self.quality.review(
                adjusted, available, pantry, trace, constraints=constraints, original=original,
                allow_substitutes=True,
            )
            for _ in range(MAX_REVIEW_ROUNDS):
                if not issues:
                    break
                retry, retry_summary = await self.adjuster.adjust(
                    original, message, constraints, substitutions, available, trace, feedback=issues
                )
                retry_issues = await self.quality.review(
                    retry, available, pantry, trace, constraints=constraints, original=original,
                    allow_substitutes=True,
                )
                if len(retry_issues) <= len(issues):
                    adjusted, summary, issues = retry, retry_summary, retry_issues
            if issues:
                issues = await self._autocorrect(adjusted, constraints, original, available, pantry, trace)
        except LLMError as exc:
            raise DomainError(f"El modelo de IA no respondió correctamente: {exc}") from exc

        adjusted.warnings = [_friendly(i) for i in issues]
        self.storage.save_recipes(sid, [adjusted])
        missing = [i.name for i in adjusted.ingredients if not i.available]
        reply = summary
        if missing:
            reply += " Necesitarás conseguir: " + ", ".join(missing) + "."
        if issues:
            reply += " ⚠️ Revisa las advertencias de la receta."
        return adjusted, reply

    async def _autocorrect(self, recipe: Recipe, constraints: rules.Constraints, original: Recipe,
                           available: list[str], pantry: list[str], trace: Trace) -> list[str]:
        """Último recurso determinista cuando el LLM no cumple tras el bucle de reflexión."""
        with trace.step("Calidad", "auto-corrección determinista (MCP)") as step:
            fixes: dict[str, str | None] = {}
            if constraints.diet:
                diet = await self.kb.check_diet([i.name for i in recipe.ingredients], constraints.diet)
                for bad in diet["violations"]:
                    options = await self.kb.get_substitutions(bad, constraints.diet)
                    fixes[bad] = options[0] if options else None
            changes = rules.autocorrect(recipe, constraints, original, fixes, pantry)
            step.detail = ", ".join(changes) or "sin cambios posibles"
        return await self.quality.review(
            recipe, available, pantry, trace, constraints=constraints, original=original,
            allow_substitutes=True,
        )


def _friendly(issue: str) -> str:
    """Quita el código de regla para mostrar el mensaje al usuario."""
    return issue.split(": ", 1)[1].capitalize() if ": " in issue else issue
