# Spec: Criterios de aceptación (Gherkin)

Cada criterio está cubierto por al menos una prueba automatizada (columna *Prueba*).

| ID | Criterio | Prueba |
|----|----------|--------|
| CA-01 | Normalizar ingredientes | `test_api.py::test_sugerir_recetas_flujo_completo`, `test_knowledge.py` |
| CA-02 | Descartar lo que no es comida | `test_api.py::test_solo_ingredientes_invalidos_devuelve_422` |
| CA-03 | Validar la entrada | `test_api.py::test_validaciones_de_entrada` |
| CA-04 | Recetas con ingredientes disponibles | `test_api.py::test_sugerir_recetas_flujo_completo`, `test_rules.py::test_rn02_*` |
| CA-05 | Corregir recetas inválidas (reflexión) | `test_api.py::test_bucle_de_reflexion_corrige_receta` |
| CA-06 | Versión vegetariana | `test_api.py::test_chat_ajuste_vegetariano` |
| CA-07 | Menos ingredientes | `test_api.py::test_chat_menos_ingredientes_sobre_receta_seleccionada` |
| CA-08 | Fuera de alcance | `test_api.py::test_chat_fuera_de_alcance`, `test_rules.py::test_detect_out_of_scope` |
| CA-09 | Conservar la dieta en ajustes sucesivos | `test_api.py::test_ajuste_posterior_conserva_dieta` |
| CA-10 | MCP disponible | `test_mcp_server.py` |

```gherkin
Característica: Sugerir recetas con lo que tengo

  Escenario: CA-01 Normalizar ingredientes
    Dado que escribo "2 huevos", "Arroz blanco" y "cebollas"
    Cuando pido sugerencias
    Entonces el sistema reconoce "huevo", "arroz" y "cebolla"

  Escenario: CA-02 Descartar lo que no es comida
    Dado que escribo "arroz" y "zapato"
    Cuando pido sugerencias
    Entonces "zapato" aparece como descartado y se muestra una advertencia
    Y si todos los elementos son inválidos recibo un error 422 con explicación

  Escenario: CA-03 Validar la entrada
    Cuando envío 0 ingredientes, más de 20, o uno de más de 60 caracteres
    Entonces recibo un error 422

  Escenario: CA-04 Recetas que respetan lo disponible
    Dado que tengo "huevo" y "arroz"
    Cuando pido 2 recetas
    Entonces recibo 2 recetas con al menos 2 ingredientes y 3 pasos
    Y cada receta usa como máximo 1 ingrediente que no tengo (despensa básica incluida)
    Y cada ingrediente indica si lo tengo o no

  Escenario: CA-05 Corrección automática
    Dado que el Chef propone una receta con 2 ingredientes que no tengo
    Cuando el agente Calidad la revisa
    Entonces el Chef recibe el feedback "RN-02" y genera una nueva receta válida

Característica: Ajustar recetas por chat

  Escenario: CA-06 Versión vegetariana
    Dado que tengo una receta con "pollo"
    Cuando escribo "Hazla vegetariana"
    Entonces recibo una receta sin carne, con sustituto (p. ej. "tofu") marcado como "no lo tienes"
    Y la receta queda etiquetada "vegetariano" y vinculada a la original

  Escenario: CA-07 Menos ingredientes
    Dado que selecciono una receta de 6 ingredientes
    Cuando escribo "hazla con menos ingredientes"
    Entonces la receta ajustada tiene menos de 6 ingredientes

  Escenario: CA-08 Fuera de alcance
    Cuando escribo "¿Dónde compro los ingredientes?" o "¿cuántas calorías tiene?"
    Entonces el asistente explica que está fuera de alcance y no genera recetas

  Escenario: CA-09 Conservar la dieta
    Dado que convertí una receta en vegetariana
    Cuando pido "hazla con menos ingredientes"
    Entonces la nueva versión sigue siendo vegetariana

  Escenario: CA-10 Servidor MCP
    Cuando la app inicia
    Entonces se conecta al servidor MCP "recetia-kb" y /api/health lista sus 5 tools
```
