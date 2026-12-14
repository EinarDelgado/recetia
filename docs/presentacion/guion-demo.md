# Guion de presentación (máx. 4 min) y demo

## Antes de empezar (5 min antes)
```bash
ollama run qwen2.5:3b "hola"                 # precalienta el modelo en la GPU (evita la carga de ~20 s)
python -m uvicorn app.main:app --port 8000   # abrir http://localhost:8000
```
Verificar en la esquina superior derecha: `IA: ollama:qwen2.5:3b · KB: mcp-stdio`.
**Plan B sin GPU:** `RECETIA_LLM_PROVIDER=fake python -m uvicorn app.main:app` (respuestas deterministas).

## Tiempos
| Min | Lámina | Mensaje clave |
|-----|--------|---------------|
| 0:00 | 1. Portada | Problema → solución → alcance (sin compras, nutrición ni registro) |
| 0:30 | 2. Arquitectura | Original (1 agente) → final (5 agentes + MCP + reflexión). Por qué: un modelo de 3B necesita tareas pequeñas y reglas |
| 1:15 | 3. Multiagentes | Dos niveles: 6 agentes de desarrollo (yo como director) y 5 agentes runtime |
| 1:45 | 4. Entregables | Repo con issues/PR/commits identificables, 112 pruebas en CI, specs, modelo de datos; eval 50 % → 100 % |
| 2:15 | 5. AI Dev Log | Fases, ejemplo de prompt, errores de la IA corregidos |
| 2:45 | **DEMO** | (abajo) |

## Demo (≈ 75 s)
1. Escribir `huevo, arroz, cebolla, tomate, pollo` → **Sugerir recetas** (2). Mientras carga, señalar la **traza de agentes**.
2. Mostrar una tarjeta: ingredientes, pasos, etiquetas.
3. Clic en **Vegetariana** → el pollo se reemplaza (sustituto del MCP marcado como «no lo tienes»).
4. Clic en **Menos ingredientes** → sigue siendo vegetariana (bug #16 corregido).
5. Escribir `¿cuántas calorías tiene?` → rechazo inmediato (RN-07, sin LLM).

## Preguntas probables
- **¿Dónde está el MCP?** `mcp_server/server.py`: servidor propio con 5 tools. La app lo levanta por stdio al iniciar (`/api/health` lista las tools) y Claude Code lo usa vía `.mcp.json`.
- **¿Por qué un modelo local tan pequeño?** Es gratis, privado y corre en mi GPU (GTX 1070). La calidad se compensa con salida JSON estructurada, reglas deterministas y el bucle de reflexión. Con una variable de entorno se cambia a la nube.
- **¿Cómo pruebas algo no determinista?** Las 112 pruebas usan FakeLLM (orquestación y reglas). La calidad del modelo se mide aparte con `scripts/eval_agents.py`.
- **¿Qué hace el agente Calidad si el LLM se equivoca?** Devuelve feedback con el código de la regla (p. ej. RN-05) y el agente vuelve a generar. Si aún falla, aplica una auto-corrección determinista con los sustitutos del MCP.
- **¿Cómo distingues commits humanos de los de agentes?** Los de agentes llevan el sufijo `[agent:<rol>]` y el trailer `Co-Authored-By: Claude`. Los merges de cada PR los hace el director (humano).
- **¿Qué mejorarías?** Generar las recetas una por una para más variedad, streaming de la respuesta y normalizar los títulos con el catálogo (ver `docs/evals/eval-v1.1.md`).
