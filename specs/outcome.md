# Spec: Outcome (Resultado esperado)

## Problema
En muchos hogares se desperdicia comida o se repite siempre el mismo plato porque la persona
**no sabe qué cocinar con lo que ya tiene en la nevera/despensa**. Buscar recetas en internet
obliga a filtrar manualmente recetas que piden ingredientes que no se tienen, y adaptarlas
(por ejemplo, a una versión vegetariana) requiere conocimiento culinario.

## Usuario objetivo
Personas que cocinan en casa (estudiantes, trabajadores, familias) con conocimientos culinarios
básicos o intermedios.

## Propuesta de valor
**RecetIA** es una aplicación web con IA generativa **multiagente** que:
1. Recibe los ingredientes que el usuario tiene disponibles.
2. Sugiere de 1 a 3 recetas con sus pasos de preparación, usando solo esos ingredientes
   y una despensa básica (sal, pimienta, aceite, agua, azúcar).
3. Permite pedir ajustes por chat: versión vegetariana/vegana, menos ingredientes,
   quitar un ingrediente, cambiar porciones.

## Alcance (acordado con el profesor)
| Incluido | Fuera de alcance |
|----------|------------------|
| Sugerir recetas a partir de ingredientes | Compras en línea / precios |
| Pasos de preparación | Información nutricional detallada (calorías, macros) |
| Ajustes por chat | Registro / inicio de sesión de usuarios |
| Historial de la sesión (anónima) | Aplicación móvil nativa |

## Resultados medibles (criterios de éxito)
| Métrica | Meta | Cómo se mide |
|---------|------|--------------|
| Recetas que respetan los ingredientes disponibles (RN-02) | ≥ 90 % | `scripts/eval_agents.py` + agente Calidad |
| Ajustes vegetarianos sin carne (RN-05) | 100 % de los entregados sin advertencia | agente Calidad + MCP `check_diet` |
| Solicitudes fuera de alcance rechazadas (RN-07) | 100 % | pruebas automatizadas |
| Tiempo de respuesta con LLM local (2 recetas) | < 60 s en GTX 1070 | traza de agentes (`duration_ms`) |
| Cobertura de pruebas | ≥ 85 % | `pytest --cov` en CI |
