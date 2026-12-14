"""Base de conocimiento culinaria de RecetIA.

Lógica pura (sin dependencias de MCP) para que pueda probarse de forma unitaria.
El servidor MCP (``mcp_server.server``) expone estas funciones como *tools*.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DATA_FILE = Path(__file__).parent / "data" / "ingredients.json"

DIETS = ("vegetariano", "vegano")

# Palabras que suelen acompañar a un ingrediente y que no forman parte de su nombre.
_STOPWORDS = {
    "de", "del", "la", "el", "los", "las", "un", "una", "unos", "unas", "y",
    "taza", "tazas", "cucharada", "cucharadas", "cucharadita", "cucharaditas",
    "gramos", "gr", "g", "kg", "kilo", "kilos", "libra", "libras", "lb", "ml",
    "litro", "litros", "lata", "latas", "paquete", "pizca", "unidad", "unidades",
    "media", "medio", "fresco", "fresca", "frescos", "frescas", "picado", "picada",
    "al", "gusto", "grande", "grandes", "pequeno", "pequena", "mediano", "mediana",
}


def normalize_text(text: str) -> str:
    """Minúsculas, sin tildes, sin signos ni espacios repetidos."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^a-z\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _singular(word: str) -> str:
    if len(word) > 4 and word.endswith("es") and word[-3] not in "aeiou":
        return word[:-2]
    if len(word) > 3 and word.endswith("s"):
        return word[:-1]
    return word


def _strip_quantities(text: str) -> str:
    words = [w for w in normalize_text(text).split() if w not in _STOPWORDS]
    return " ".join(words)


@dataclass(frozen=True)
class Ingredient:
    name: str
    category: str
    animal: bool
    flesh: bool

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "category": self.category,
            "animal": self.animal,
            "flesh": self.flesh,
        }


class KnowledgeBase:
    """Catálogo de ingredientes, despensa básica, dietas y sustituciones."""

    def __init__(self, data: dict):
        self._categories: dict[str, dict] = data["categories"]
        self._ingredients: dict[str, Ingredient] = {}
        self._index: dict[str, str] = {}
        for item in data["ingredients"]:
            cat = self._categories[item["category"]]
            ing = Ingredient(item["name"], item["category"], cat["animal"], cat["flesh"])
            key = normalize_text(item["name"])
            self._ingredients[key] = ing
            for alias in [item["name"], *item.get("synonyms", [])]:
                for alias_key in {normalize_text(alias), _strip_quantities(alias)}:
                    self._index.setdefault(alias_key, key)
                    self._index.setdefault(" ".join(_singular(w) for w in alias_key.split()), key)
        self.pantry: list[str] = [self.lookup(p).name for p in data["pantry_basics"]]
        self._subs: dict[str, dict[str, list[str]]] = {
            normalize_text(k): v for k, v in data["substitutions"].items()
        }

    # ------------------------------------------------------------------ lookup
    def lookup(self, raw: str) -> Ingredient | None:
        """Busca un ingrediente por nombre o sinónimo, tolerando cantidades y plurales."""
        cleaned = _strip_quantities(raw)
        if not cleaned:
            return None
        candidates = [cleaned, " ".join(_singular(w) for w in cleaned.split())]
        for cand in candidates:
            if cand in self._index:
                return self._ingredients[self._index[cand]]
        # Coincidencia parcial: el alias más largo contenido en el texto.
        best: str | None = None
        padded = f" {candidates[1]} "
        for alias, _key in self._index.items():
            if f" {alias} " in padded and (best is None or len(alias) > len(best)):
                best = alias
        return self._ingredients[self._index[best]] if best else None

    def normalize(self, items: list[str]) -> dict:
        recognized: list[dict] = []
        unknown: list[str] = []
        seen: set[str] = set()
        for raw in items:
            if not raw or not raw.strip():
                continue
            ing = self.lookup(raw)
            if ing is None:
                if raw.strip() not in unknown:
                    unknown.append(raw.strip())
                continue
            if ing.name in seen:
                continue
            seen.add(ing.name)
            recognized.append({"input": raw.strip(), **ing.to_dict()})
        return {"recognized": recognized, "unknown": unknown}

    def search(self, query: str, limit: int = 10) -> list[str]:
        q = normalize_text(query)
        names = sorted(i.name for i in self._ingredients.values())
        if not q:
            return names[:limit]
        starts = [n for n in names if normalize_text(n).startswith(q)]
        contains = [n for n in names if q in normalize_text(n) and n not in starts]
        return (starts + contains)[:limit]

    # ------------------------------------------------------------------- dietas
    def is_pantry(self, raw: str) -> bool:
        ing = self.lookup(raw)
        return ing is not None and ing.name in self.pantry

    def violates_diet(self, raw: str, diet: str) -> bool:
        diet = normalize_text(diet)
        if diet not in DIETS:
            raise ValueError(f"Dieta no soportada: {diet}")
        ing = self.lookup(raw)
        if ing is None:
            # Respaldo por palabras clave para nombres no catalogados.
            text = normalize_text(raw)
            flesh_words = ("carne", "pollo", "pescado", "jamon", "cerdo", "res ", "marisco")
            if any(w in f"{text} " for w in flesh_words):
                return True
            if diet == "vegano" and any(w in text for w in ("leche", "queso", "huevo", "miel")):
                return "coco" not in text
            return False
        if ing.flesh:
            return True
        return diet == "vegano" and ing.animal

    def check_diet(self, ingredients: list[str], diet: str) -> dict:
        violations = [i for i in ingredients if self.violates_diet(i, diet)]
        return {"diet": normalize_text(diet), "compliant": not violations, "violations": violations}

    def substitutions(self, raw: str, diet: str) -> list[str]:
        ing = self.lookup(raw)
        if ing is None:
            return []
        options = self._subs.get(normalize_text(ing.name), {}).get(normalize_text(diet), [])
        result = []
        for option in options:
            found = self.lookup(option)
            result.append(found.name if found else option)
        return result

    @property
    def size(self) -> int:
        return len(self._ingredients)


@lru_cache(maxsize=1)
def get_knowledge_base() -> KnowledgeBase:
    with DATA_FILE.open(encoding="utf-8") as fh:
        return KnowledgeBase(json.load(fh))
