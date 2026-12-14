# Spec: UX/UI

## Flujo principal (una sola pantalla, 3 pasos)
```mermaid
flowchart LR
    A[1. Escribo mis ingredientes<br/>chips + autocompletado] --> B[2. Sugerir recetas]
    B --> C[Tarjetas de recetas<br/>selecciono una]
    C --> D[3. Pido ajuste por chat<br/>o acceso rápido]
    D --> C
```

## Wireframe
```
┌──────────────────────────────────────────────────────────────────────────────┐
│ 🍳 RecetIA  Recetas con lo que tienes en casa          [IA: ollama · KB: mcp] │
├───────────────────┬──────────────────────────────────────┬───────────────────┤
│ 1. TUS INGREDIENTES│ 2. RECETAS SUGERIDAS                │ 3. AJUSTA POR CHAT │
│ [arroz, huevo…][+] │ ┌──────────────┐ ┌──────────────┐    │ Ajustando: «…»     │
│ (huevo×)(arroz×)   │ │ Título       │ │ Título       │    │ 💬 mensajes        │
│ Recetas [2] [Sugerir]│ ⏱ 20 min 🍽 2│ │ …            │    │ [Vegetariana][Menos│
│ ▼ Traza de agentes │ │ ingredientes │ │              │    │  ingredientes]…    │
│  Despensa — 7 ms   │ │ (no lo tienes)│ │              │    │ [mensaje…][Enviar] │
│  Chef — 40 s       │ │ pasos 1..n   │ │              │    │                    │
│  Calidad — aprobada│ │ ⚠️ advertencias│ └──────────────┘    │                    │
└───────────────────┴──────────────────────────────────────┴───────────────────┘
```

## Decisiones de diseño
| Decisión | Motivo |
|----------|--------|
| Una sola pantalla con 3 columnas numeradas | El usuario entiende el flujo sin instrucciones; en móvil se apilan. |
| Ingredientes como *chips* | Permite corregir la lista antes de enviar (quitar con ×). |
| Ingredientes faltantes en color ámbar con "· no lo tienes" | Transparencia de RN-02/RN-10. |
| Accesos rápidos de ajuste | Los ajustes más comunes del alcance a un clic (demo fluida). |
| Traza de agentes visible | Explica qué hizo cada agente y cuánto tardó (confianza + evaluación académica). |
| Mensajes "Los agentes están preparando…" | El modelo local tarda 30–60 s; se comunica el estado. |
| Paleta cálida (terracota) y tipografía del sistema | Asociación con cocina; sin dependencias externas. |

## Accesibilidad
Etiquetas `<label>` (ocultas visualmente), `aria-live` en chips y chat, tarjetas navegables con
teclado (`tabindex` + Enter), contraste AA en textos principales, `lang="es"`.
