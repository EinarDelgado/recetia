"""Respuestas deterministas del ``FakeLLM``.

Permiten correr las pruebas automatizadas (y una demo sin GPU) sin un modelo real.
"""

from __future__ import annotations

import json
import re

from app.llm import FakeLLM

_MEATS = ("pollo", "carne", "res", "cerdo", "atún", "atun", "pescado", "camarón", "jamón", "tocino")


def _user_ingredients(user: str) -> list[str]:
    match = re.search(r"Ingredientes del usuario: (.+)", user)
    return [i.strip() for i in match.group(1).split(",")] if match else []


def chef(system: str, user: str) -> dict:
    ings = _user_ingredients(user) or ["arroz", "huevo"]
    count = int(re.search(r"Propón (\d+)", system).group(1)) if "Propón" in system else 1
    styles = [("Salteado de", 15), ("Sopa casera de", 35), ("Tortilla de", 20)]
    recipes = []
    for n in range(count):
        prefix, minutes = styles[n % len(styles)]
        main = ings[n % len(ings)]
        recipes.append(
            {
                "title": f"{prefix} {main}",
                "description": f"Receta sencilla a base de {main}.",
                "servings": 2,
                "time_minutes": minutes,
                "difficulty": "fácil",
                "ingredients": [{"name": i, "quantity": "al gusto"} for i in ings[:4]]
                + [{"name": "sal", "quantity": "1 pizca"}, {"name": "aceite", "quantity": "1 cda"}],
                "steps": [
                    f"Lava y corta {', '.join(ings[:4])}.",
                    "Calienta el aceite en una sartén a fuego medio.",
                    f"Cocina el {main} con el resto de ingredientes por {minutes - 5} minutos.",
                    "Sazona con sal y sirve caliente.",
                ],
                "tags": ["rápido"] if minutes < 30 else ["casero"],
            }
        )
    return {"recipes": recipes}


def adjuster(system: str, user: str) -> dict:
    current = json.loads(re.search(r"Receta actual: (\{.*\})", user).group(1))
    request = re.search(r"Petición del usuario: (.+)", user).group(1).lower()
    subs_line = re.search(r"Sustitutos sugeridos por la base de conocimiento: (.+)", user)
    subs = {}
    if subs_line:
        for pair in subs_line.group(1).split(";"):
            if "→" in pair:
                k, v = pair.split("→")
                subs[k.strip()] = v.split(",")[0].strip()
    ingredients = current["ingredients"]
    summary = []
    if subs:
        ingredients = [
            {"name": subs.get(i["name"], i["name"]), "quantity": i["quantity"]} for i in ingredients
        ]
        summary.append("Reemplacé " + ", ".join(f"{k} por {v}" for k, v in subs.items()))
    if "vegetarian" in request or "vegan" in request:
        ingredients = [i for i in ingredients if not any(m in i["name"] for m in _MEATS)]
        current["title"] += " (versión vegetariana)"
        current["tags"] = [*current.get("tags", []), "vegetariano"]
    if "menos ingredientes" in request:
        ingredients = ingredients[: max(2, len(ingredients) - 2)]
        summary.append("Reduje la lista de ingredientes")
    for excluded in re.findall(r"sin ([a-záéíóúñ]+)", request):
        ingredients = [i for i in ingredients if excluded not in i["name"]]
        summary.append(f"Quité {excluded}")
    current["ingredients"] = ingredients
    return {"summary": ". ".join(summary) or "Ajusté la receta según tu pedido.", "recipe": current}


def router(system: str, user: str) -> dict:
    message = user.split("Mensaje:", 1)[-1].strip()
    lower = message.lower()
    if lower.startswith("tengo") or "," in message:
        items = re.sub(r"^tengo\s*", "", lower).replace(" y ", ",").split(",")
        return {"intent": "new_ingredients", "ingredients": [i.strip() for i in items if i.strip()]}
    return {"intent": "help", "ingredients": []}


def pantry(system: str, user: str) -> dict:
    items = json.loads(user)
    return {"items": [{"input": i, "is_food": False, "name": i} for i in items]}


def default_fake_llm() -> FakeLLM:
    return FakeLLM(
        {
            "[AGENTE:CHEF]": chef,
            "[AGENTE:AJUSTADOR]": adjuster,
            "[AGENTE:ROUTER]": router,
            "[AGENTE:DESPENSA]": pantry,
        }
    )
