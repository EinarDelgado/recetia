---
name: recipe-prompting
description: Cómo escribir o modificar los prompts de los agentes runtime de RecetIA (Router, Despensa, Chef, Ajustador) para que funcionen bien con modelos pequeños locales.
---
# Skill: prompts de agentes de RecetIA

## Estructura obligatoria
1. El system prompt se arma con `Agent.system_prompt(body)`: incluye la etiqueta `[AGENTE:<NOMBRE>]`
   (la usa `FakeLLM` en pruebas), el rol y la instrucción de responder en español y en JSON.
2. Siempre pasa un **JSON Schema** (`app/agents/schemas.py`) a `llm.complete_json`; Ollama lo aplica
   como salida estructurada (`format`).
3. Reglas numeradas y cortas (los modelos de 3B siguen mejor listas que párrafos).
4. Los datos variables (ingredientes, receta actual, feedback) van en el mensaje *user*, no en el system.
5. El conocimiento (despensa, sustitutos, dietas) viene de las tools MCP, no se escribe en el prompt.

## Bucle de reflexión
Si el agente Calidad devuelve incumplimientos, se reenvían como lista
"Corrige estos problemas: - RN-xx: ..." al mismo agente. Mantén el código RN en el texto: ayuda al
modelo y permite verificarlo en pruebas (`test_bucle_de_reflexion_corrige_receta`).

## Checklist antes de hacer commit
- [ ] Prueba con `FakeLLM` actualizada en `app/fake_responses.py` si cambió el formato.
- [ ] `python scripts/eval_agents.py` con el modelo real: tasa de aprobación ≥ 90 %.
- [ ] Registrar el cambio de prompt en `specs/ai-log.md`.
