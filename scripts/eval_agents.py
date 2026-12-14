"""Evaluación automática de los agentes con el LLM REAL (no corre en CI).

Ejecuta un conjunto de casos (ingredientes + ajustes) a través del orquestador completo
—con MCP— y mide cuántas recetas cumplen las reglas de negocio sin advertencias.

Uso:  python scripts/eval_agents.py [--cases N] [--out docs/evals/reporte.md]
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.agents.orchestrator import DomainError, Orchestrator  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.kb_client import MCPKnowledgeClient  # noqa: E402
from app.llm import build_llm  # noqa: E402
from app.storage import Storage  # noqa: E402

CASES = [
    {"ingredients": ["pollo", "arroz", "cebolla", "tomate"], "adjust": "Hazla vegetariana"},
    {"ingredients": ["huevo", "papa", "cebolla"], "adjust": "Hazla con menos ingredientes"},
    {"ingredients": ["pasta", "tomate", "ajo", "queso"], "adjust": "Hazla vegana"},
    {"ingredients": ["carne molida", "papa", "zanahoria", "arveja"], "adjust": "sin zanahoria"},
    {"ingredients": ["plátano maduro", "queso blanco", "huevo"], "adjust": "Que sea para 4 personas"},
    {"ingredients": ["atún en lata", "arroz", "pimentón", "culantro"], "adjust": "Hazla vegetariana"},
]


async def run(n_cases: int, out: Path) -> None:
    settings = get_settings()
    llm = build_llm(settings)
    kb = MCPKnowledgeClient()
    await kb.connect()
    storage = Storage(":memory:")
    orch = Orchestrator(llm, kb, storage, max_recipes=2)
    rows, total_recipes, clean_recipes, adjust_ok = [], 0, 0, 0
    start_all = time.perf_counter()
    try:
        for case in CASES[:n_cases]:
            sid = storage.create_session()
            t0 = time.perf_counter()
            try:
                res = await orch.suggest(sid, case["ingredients"], 2)
            except DomainError as exc:
                rows.append((case, "ERROR", str(exc), 0, "-", "-"))
                continue
            t_suggest = time.perf_counter() - t0
            total_recipes += len(res.recipes)
            clean = [r for r in res.recipes if not r.warnings]
            clean_recipes += len(clean)
            retries = sum(1 for s in res.trace if "feedback" in s.action)
            t1 = time.perf_counter()
            chat = await orch.chat(sid, case["adjust"], res.recipes[0].id)
            t_adjust = time.perf_counter() - t1
            adjusted = chat.recipes[0] if chat.recipes else None
            ok = adjusted is not None and not adjusted.warnings
            adjust_ok += ok
            rows.append((
                case,
                " / ".join(r.title for r in res.recipes),
                f"{len(clean)}/{len(res.recipes)} sin advertencias, reintentos: {retries}",
                round(t_suggest, 1),
                ("✅ " if ok else "⚠️ ") + (adjusted.title if adjusted else chat.reply[:60]),
                round(t_adjust, 1),
            ))
            print(f"✓ {case['ingredients']} -> {rows[-1][2]} | ajuste: {rows[-1][4]}")
    finally:
        await kb.close()

    elapsed = time.perf_counter() - start_all
    n = len(rows)
    lines = [
        f"# Evaluación de agentes — {datetime.now():%Y-%m-%d %H:%M}",
        "",
        f"- Modelo: `{llm.name}` · Base de conocimiento: MCP stdio",
        f"- Casos: {n} · Tiempo total: {elapsed:.0f} s",
        f"- **Recetas que cumplen todas las reglas: {clean_recipes}/{total_recipes} "
        f"({100 * clean_recipes / max(total_recipes, 1):.0f} %)**",
        f"- **Ajustes que cumplen las restricciones: {adjust_ok}/{n} ({100 * adjust_ok / max(n, 1):.0f} %)**",
        "",
        "| Ingredientes | Recetas sugeridas | Calidad | t (s) | Ajuste pedido → resultado | t (s) |",
        "|---|---|---|---|---|---|",
    ]
    for case, titles, quality, ts, adj, ta in rows:
        lines.append(
            f"| {', '.join(case['ingredients'])} | {titles} | {quality} | {ts} | "
            f"«{case['adjust']}» → {adj} | {ta} |"
        )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nReporte: {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", type=int, default=len(CASES))
    parser.add_argument("--out", type=Path, default=Path("docs/evals/latest.md"))
    args = parser.parse_args()
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    asyncio.run(run(args.cases, args.out))
