"""Reglas de negocio deterministas (ver specs/business-rules.md).

Funciones puras: no llaman al LLM ni a MCP, por lo que se prueban fácilmente.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.models import Recipe
from mcp_server.knowledge import normalize_text

# RN-02: ingredientes que la receta puede pedir y el usuario no tiene
MAX_MISSING_INGREDIENTS = 1
# RN-04: estructura mínima de una receta
MIN_RECIPE_INGREDIENTS = 2
MIN_RECIPE_STEPS = 3
MAX_SERVINGS = 12
MIN_TIME, MAX_TIME = 5, 240

# RN-07: temas fuera del alcance acordado con el profesor
OUT_OF_SCOPE_PATTERNS = {
    "nutrición detallada": r"\b(calori\w*|kcal|nutri\w*|macro\w*|carbohidrat\w*|"
    r"gramos de (proteina|grasa|azucar)|indice glucemico|vitamina\w*)\b",
    "compras en línea": r"\b(compr\w*|tienda\w*|supermercado\w*|precio\w*|cuesta|"
    r"delivery|domicilio|pedido\w*|carrito|pagar|ordenar en linea)\b",
    "registro de usuarios": r"\b(registr\w*|iniciar sesion|login|contrasena|mi cuenta|crear cuenta|"
    r"usuario y clave)\b",
}

_ADJUST_HINTS = (
    "vegetarian", "vegan", "sin ", "menos", "mas ", "cambia", "reemplaza", "sustitu",
    "en vez", "en lugar", "picante", "rapid", "porcion", "personas", "version", "ajusta",
    "quita", "agrega", "anade", "facil", "sencill", "light", "saludable", "sin carne",
)


@dataclass
class Constraints:
    """Restricciones derivadas del mensaje de ajuste del usuario."""

    diet: str | None = None
    fewer_ingredients: bool = False
    exclusions: list[str] = field(default_factory=list)
    servings: int | None = None

    def describe(self) -> list[str]:
        out = []
        if self.diet:
            out.append(f"debe ser {self.diet} (sin carnes, aves, pescados ni mariscos"
                       + (", ni huevo, lácteos o miel" if self.diet == "vegano" else "") + ")")
        if self.fewer_ingredients:
            out.append("debe tener MENOS ingredientes que la receta original")
        for item in self.exclusions:
            out.append(f"no debe contener {item}")
        if self.servings:
            out.append(f"debe rendir {self.servings} porciones")
        return out


def detect_out_of_scope(message: str) -> str | None:
    text = normalize_text(message)
    for topic, pattern in OUT_OF_SCOPE_PATTERNS.items():
        if re.search(pattern, text):
            return topic
    return None


def looks_like_adjustment(message: str) -> bool:
    text = normalize_text(message) + " "
    return any(h in text for h in _ADJUST_HINTS)


def extract_constraints(message: str) -> Constraints:
    text = normalize_text(message)
    c = Constraints()
    if re.search(r"\bvegan[oa]s?\b", text):
        c.diet = "vegano"
    elif re.search(r"\bvegetarian[oa]s?\b|\bsin carne\b", text):
        c.diet = "vegetariano"
    if re.search(r"\bmenos ingrediente|\bmas sencill|\bmas simple|\bmenos cosas|\bpocos ingrediente",
                 text):
        c.fewer_ingredients = True
    for match in re.finditer(r"\bsin ([a-z ]+?)(?=$| y | ni |,| con | para | por | pero )", text):
        item = match.group(1).strip()
        if item and item not in {"carne", "gluten"} and len(item) <= 30:
            c.exclusions.append(item)
    servings = re.search(r"\bpara (\d{1,2}) (personas|porciones)", message.lower())
    if servings:
        c.servings = int(servings.group(1))
    return c


_FLESH_REQUEST = re.compile(
    r"\b(carne|pollo|pescado|cerdo|res|atun|jamon|camaron\w*|tocino|chorizo|salchicha|pavo|mariscos?)\b"
)


def inherit_diet(constraints: Constraints, source_tags: list[str], message: str) -> Constraints:
    """RN-11: un ajuste conserva la dieta de la receta de origen.

    Si el mensaje no pide otra dieta, se hereda la etiqueta ``vegano``/``vegetariano`` de la
    receta original, salvo que el usuario pida explícitamente agregar carne o pescado.
    """
    if constraints.diet:
        return constraints
    if _FLESH_REQUEST.search(normalize_text(message)):
        return constraints
    tags = {normalize_text(t) for t in source_tags}
    for diet in ("vegano", "vegetariano"):
        if diet in tags:
            constraints.diet = diet
            break
    return constraints


def _matches(name: str, canon: dict[str, str], targets: set[str]) -> bool:
    key = canon.get(name, normalize_text(name))
    if key in targets:
        return True
    words = set(normalize_text(name).split())
    return any(t and set(t.split()) <= words for t in targets)


def ingredient_availability(
    recipe: Recipe, available: list[str], pantry: list[str], canon: dict[str, str]
) -> dict[str, bool]:
    """Indica, por ingrediente de la receta, si el usuario lo tiene (o es de despensa)."""
    targets = {normalize_text(x) for x in [*available, *pantry]}
    return {ing.name: _matches(ing.name, canon, targets) for ing in recipe.ingredients}


def validate_recipe(
    recipe: Recipe,
    available: list[str],
    pantry: list[str],
    canon: dict[str, str],
    *,
    constraints: Constraints | None = None,
    original: Recipe | None = None,
    diet_violations: list[str] | None = None,
    allow_substitutes: bool = False,
) -> list[str]:
    """Devuelve la lista de incumplimientos (vacía = receta válida)."""
    issues: list[str] = []
    if not recipe.title.strip():
        issues.append("RN-04: la receta no tiene título")
    if len(recipe.ingredients) < MIN_RECIPE_INGREDIENTS:
        issues.append(f"RN-04: se requieren al menos {MIN_RECIPE_INGREDIENTS} ingredientes")
    if len([s for s in recipe.steps if s.strip()]) < MIN_RECIPE_STEPS:
        issues.append(f"RN-04: se requieren al menos {MIN_RECIPE_STEPS} pasos de preparación")
    if not 1 <= recipe.servings <= MAX_SERVINGS:
        issues.append(f"RN-04: porciones fuera de rango (1-{MAX_SERVINGS})")
    if not MIN_TIME <= recipe.time_minutes <= MAX_TIME:
        issues.append(f"RN-04: tiempo fuera de rango ({MIN_TIME}-{MAX_TIME} min)")

    availability = ingredient_availability(recipe, available, pantry, canon)
    user_targets = {normalize_text(x) for x in available}
    if not any(_matches(i.name, canon, user_targets) for i in recipe.ingredients):
        issues.append("RN-02: la receta no usa ninguno de los ingredientes del usuario")
    missing = [name for name, ok in availability.items() if not ok]
    if not allow_substitutes and len(missing) > MAX_MISSING_INGREDIENTS:
        issues.append(
            "RN-02: usa ingredientes que el usuario no tiene: " + ", ".join(missing)
        )

    constraints = constraints or Constraints()
    if constraints.diet and diet_violations:
        issues.append(
            f"RN-05: no es {constraints.diet}, contiene: " + ", ".join(diet_violations)
        )
    if constraints.fewer_ingredients and original is not None:
        if len(recipe.ingredients) >= len(original.ingredients):
            issues.append(
                f"RN-06: debe tener menos de {len(original.ingredients)} ingredientes "
                f"(tiene {len(recipe.ingredients)})"
            )
    for excluded in constraints.exclusions:
        ex = normalize_text(excluded)
        hits = [i.name for i in recipe.ingredients
                if ex in normalize_text(i.name) or canon.get(i.name) == ex]
        if hits:
            issues.append(f"RN-08: el usuario pidió sin {excluded}, pero contiene: " + ", ".join(hits))
    if constraints.servings and recipe.servings != constraints.servings:
        issues.append(f"RN-09: debe rendir {constraints.servings} porciones")
    return issues


def _title_words(title: str) -> set[str]:
    ignore = {"con", "de", "del", "al", "a", "la", "el", "en", "y", "receta", "casero", "casera"}
    return {w for w in normalize_text(title).split() if w not in ignore and len(w) > 2}


def duplicate_titles(recipes: list[Recipe], threshold: float = 0.6) -> dict[int, str]:
    """RN-03: detecta recetas demasiado parecidas (similitud de Jaccard entre títulos).

    Devuelve {índice de la receta repetida: título de la receta a la que se parece}.
    """
    duplicates: dict[int, str] = {}
    words = [_title_words(r.title) for r in recipes]
    for j in range(len(recipes)):
        for i in range(j):
            if i in duplicates:
                continue
            union = words[i] | words[j]
            if union and len(words[i] & words[j]) / len(union) >= threshold:
                duplicates[j] = recipes[i].title
                break
    return duplicates


def _replace_word(text: str, old: str, new: str) -> str:
    return re.sub(rf"\b{re.escape(old)}\b", new, text, flags=re.IGNORECASE)


def autocorrect(
    recipe: Recipe,
    constraints: Constraints,
    original: Recipe | None,
    diet_fixes: dict[str, str | None],
    pantry: list[str],
) -> list[str]:
    """Corrección determinista de último recurso (después del bucle de reflexión).

    - RN-05: reemplaza cada ingrediente que viola la dieta por su sustituto (o lo quita) en
      ingredientes, pasos y título.
    - RN-08: quita los ingredientes excluidos.
    - RN-06: quita ingredientes de despensa hasta tener menos que la receta original.
    Devuelve la lista de cambios aplicados (para la traza y la respuesta al usuario).
    """
    changes: list[str] = []
    for bad, substitute in diet_fixes.items():
        if substitute:
            for ing in recipe.ingredients:
                if ing.name == bad:
                    ing.name = substitute
            recipe.steps = [_replace_word(s, bad, substitute) for s in recipe.steps]
            recipe.title = _replace_word(recipe.title, bad, substitute)
            changes.append(f"{bad} → {substitute}")
        else:
            recipe.ingredients = [i for i in recipe.ingredients if i.name != bad]
            changes.append(f"sin {bad}")
    for excluded in constraints.exclusions:
        ex = normalize_text(excluded)
        before = len(recipe.ingredients)
        recipe.ingredients = [i for i in recipe.ingredients if ex not in normalize_text(i.name)]
        if len(recipe.ingredients) < before:
            recipe.steps = [_replace_word(s, excluded, "").replace("  ", " ") for s in recipe.steps]
            changes.append(f"sin {excluded}")
    if constraints.fewer_ingredients and original is not None:
        pantry_keys = {normalize_text(p) for p in pantry}
        while len(recipe.ingredients) >= len(original.ingredients):
            removable = [i for i in recipe.ingredients if normalize_text(i.name) in pantry_keys]
            if not removable or len(recipe.ingredients) <= MIN_RECIPE_INGREDIENTS:
                break
            recipe.ingredients.remove(removable[-1])
            changes.append(f"{removable[-1].name} al gusto (fuera de la lista)")
    if constraints.servings and recipe.servings != constraints.servings:
        recipe.servings = constraints.servings
        changes.append(f"{constraints.servings} porciones")
    return changes
