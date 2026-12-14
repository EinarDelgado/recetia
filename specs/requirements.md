# Spec: Requerimientos y Backlog

## Requerimientos funcionales
| ID | Requerimiento | Prioridad | Issue |
|----|---------------|-----------|-------|
| RF-01 | El usuario ingresa de 1 a 20 ingredientes (texto libre, con autocompletado) | Alta | #3 |
| RF-02 | El sistema normaliza los ingredientes (sinónimos, plurales, cantidades) y descarta lo que no es comida | Alta | #3 |
| RF-03 | El sistema sugiere de 1 a 3 recetas con título, descripción, tiempo, porciones, ingredientes y pasos | Alta | #4 |
| RF-04 | Cada ingrediente de la receta indica si el usuario lo tiene o no | Media | #4 |
| RF-05 | El usuario puede pedir por chat una versión vegetariana o vegana | Alta | #5 |
| RF-06 | El usuario puede pedir por chat una versión con menos ingredientes | Alta | #5 |
| RF-07 | El usuario puede pedir quitar un ingrediente ("sin cebolla") o cambiar porciones | Media | #5 |
| RF-08 | El chat reconoce si el mensaje trae ingredientes nuevos, un ajuste, ayuda o algo fuera de alcance | Alta | #5 |
| RF-09 | El sistema rechaza amablemente compras, nutrición detallada y registro de usuarios | Alta | #5 |
| RF-10 | Se conserva el historial de la sesión (ingredientes, recetas, mensajes) | Media | #6 |
| RF-11 | La UI muestra la traza de los agentes que participaron en cada respuesta | Media | #7 |

## Requerimientos no funcionales
| ID | Requerimiento |
|----|---------------|
| RNF-01 | Funciona con un LLM **local** (Ollama, qwen2.5:3b) y opcionalmente con uno en la **nube** (API compatible con OpenAI) |
| RNF-02 | La base de conocimiento culinaria se expone mediante un servidor **MCP** |
| RNF-03 | Las pruebas automatizadas no dependen del LLM (FakeLLM) y corren en CI (GitHub Actions) |
| RNF-04 | Interfaz en español, responsiva y accesible (etiquetas ARIA, navegación por teclado) |
| RNF-05 | Sin registro de usuarios: sesiones anónimas por identificador |
| RNF-06 | Configuración por variables de entorno (12-factor) |

## Backlog (historias de usuario)
| # | Historia | Puntos | Estado |
|---|----------|--------|--------|
| HU-01 | Como usuario quiero escribir mis ingredientes para que la app sepa qué tengo | 3 | ✅ |
| HU-02 | Como usuario quiero recibir varias recetas distintas con pasos claros | 5 | ✅ |
| HU-03 | Como usuario quiero saber qué ingredientes de la receta no tengo | 2 | ✅ |
| HU-04 | Como usuario vegetariano quiero convertir una receta a vegetariana | 5 | ✅ |
| HU-05 | Como usuario con prisa quiero una versión con menos ingredientes | 3 | ✅ |
| HU-06 | Como usuario quiero quitar un ingrediente que no me gusta | 2 | ✅ |
| HU-07 | Como usuario quiero que la app me diga cuando pido algo que no puede hacer | 1 | ✅ |
| HU-08 | Como profesor/evaluador quiero ver qué agente hizo qué (traza) | 3 | ✅ |
| HU-09 | Como desarrollador quiero pruebas automáticas en cada PR | 3 | ✅ |
| HU-10 | Como usuario quiero que un ajuste posterior conserve la dieta ya aplicada | 2 | ✅ (issue de bug) |

### Mejoras futuras (feedback)
- Streaming de la respuesta del Chef para reducir la espera percibida.
- Fotos generadas de cada receta (modelo de imágenes vía MCP).
- Guardar recetas favoritas (requeriría registro de usuarios: hoy fuera de alcance).
