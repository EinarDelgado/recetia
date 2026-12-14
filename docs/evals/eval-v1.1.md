# Evaluación de agentes — 2026-12-13 20:46

- Modelo: `ollama:qwen2.5:3b` · Base de conocimiento: MCP stdio
- Casos: 6 · Tiempo total: 380 s
- **Recetas que cumplen todas las reglas: 11/12 (92 %)**
- **Ajustes que cumplen las restricciones: 6/6 (100 %)**

| Ingredientes | Recetas sugeridas | Calidad | t (s) | Ajuste pedido → resultado | t (s) |
|---|---|---|---|---|---|
| pollo, arroz, cebolla, tomate | Pollo al Ajillo / Arroz con Pollo y Tomate | 2/2 sin advertencias, reintentos: 0 | 50.3 | «Hazla vegetariana» → ✅ Pollo al Ajillo (Vegetariano) | 24.9 |
| huevo, papa, cebolla | Huevo con Papa y Cebolla / Huevo a la Pimienta con Papas | 2/2 sin advertencias, reintentos: 0 | 31.7 | «Hazla con menos ingredientes» → ✅ Huevo con Cebolla y Huevo | 14.5 |
| pasta, tomate, ajo, queso | Pasta al Horno con Tomate y Ajo / Pasta al Horno con Tomate y Ajo | 1/2 sin advertencias, reintentos: 1 | 61.7 | «Hazla vegana» → ✅ Pasta al Horno con Tomate y Ajo | 20.4 |
| carne molida, papa, zanahoria, arveja | Tortilla de Arveja con Carne de Res / Sopa de Papa y Zanahoria | 2/2 sin advertencias, reintentos: 0 | 31.7 | «sin zanahoria» → ✅ Tortilla de Arveja con Carne de Res | 18.3 |
| plátano maduro, queso blanco, huevo | Plátano con Queso / Tortilla de Huevo con Plátano | 2/2 sin advertencias, reintentos: 0 | 27.1 | «Que sea para 4 personas» → ✅ Plátano con Queso y Huevo | 18.1 |
| atún en lata, arroz, pimentón, culantro | Atún al Horno / Arroz con Atún y Culantro | 2/2 sin advertencias, reintentos: 0 | 37.9 | «Hazla vegetariana» → ✅ Atún al Horno (versión vegetariana) | 43.1 |

## Comparación con v1.0
| Métrica | v1.0 | v1.1 |
|---|---|---|
| Recetas que cumplen todas las reglas | 10/10 (100 %) | 11/12 (92 %) |
| Ajustes que cumplen las restricciones | 3/6 (50 %) | **6/6 (100 %)** |
| Casos con error de red | 1 | **0** (reintento) |

## Observaciones (próximas mejoras)
- En «pasta, tomate, ajo, queso» el Chef repitió el título incluso después del reintento por RN-03; la receta se entrega con advertencia visible. Mejora futura: generar las recetas una por una indicando las técnicas ya usadas.
- En «Atún al Horno (versión vegetariana)» la auto-corrección cambió los ingredientes, pero el título conserva «Atún» porque el modelo lo escribió con mayúscula y tilde distinta a la del ingrediente. Mejora futura: normalizar el título con el catálogo MCP.
