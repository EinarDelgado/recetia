# Spec: Reglas de negocio

Implementadas de forma **determinista** en `app/rules.py` y aplicadas por el **agente Calidad**.
Cuando una receta las incumple, Calidad devuelve retroalimentación y el agente generador
(Chef o Ajustador) la corrige (**bucle de reflexión**, máximo 1 reintento). Si aún falla,
la receta se entrega con advertencias visibles.

| Código | Regla | Dónde se aplica |
|--------|-------|-----------------|
| **RN-01** | Una consulta acepta de 1 a 20 ingredientes de máximo 60 caracteres. Los textos que no son comida se descartan (catálogo MCP + validación LLM). Si ninguno es válido → error 422. | `SuggestRequest`, agente Despensa |
| **RN-02** | Una receta sugerida solo usa ingredientes del usuario + despensa básica (sal, pimienta, aceite, agua, azúcar). Se permite **como máximo 1** ingrediente faltante. Debe usar al menos un ingrediente del usuario. | Calidad (`validate_recipe`) |
| **RN-03** | Las recetas de un mismo lote deben ser distintas (similitud de títulos < 60 %, Jaccard). | Calidad (`duplicate_titles`) |
| **RN-04** | Estructura mínima: título, ≥ 2 ingredientes, ≥ 3 pasos, porciones 1–12, tiempo 5–240 min. | Calidad |
| **RN-05** | Una versión vegetariana no contiene carne, aves, pescado, mariscos, embutidos ni caldos de origen animal. Vegana: además sin huevo, lácteos ni miel. Se valida con la tool MCP `check_diet`. | Calidad + MCP |
| **RN-06** | "Menos ingredientes" ⇒ la receta ajustada tiene **estrictamente menos** ingredientes que la original. | Calidad |
| **RN-07** | Temas fuera de alcance (compras/precios, nutrición detallada/calorías, registro de usuarios) se rechazan amablemente **sin llamar al LLM**. | Router (`detect_out_of_scope`) |
| **RN-08** | "Sin X" ⇒ la receta ajustada no contiene X. | Calidad |
| **RN-09** | "Para N personas" ⇒ la receta ajustada rinde N porciones. | Calidad |
| **RN-10** | En los ajustes se permiten ingredientes sustitutos que el usuario no tiene, pero se marcan como `available=false` y se avisan en la respuesta ("Necesitarás conseguir: …"). | Calidad, Orquestador |
| **RN-11** | Un ajuste conserva la dieta de la receta de origen: si la receta ya es vegetariana/vegana, los ajustes siguientes la mantienen. | Orquestador (`extract_constraints` + etiquetas) |
| **RN-12** | Las sesiones son anónimas; no se solicitan datos personales. | Storage |
