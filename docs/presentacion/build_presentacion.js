const pptxgen = require("pptxgenjs");
const path = require("path");
const fs = require("fs");
const { applyTheme } = require("C:/Users/einar/.claude/skills/synced/1a5c14d7-e194-4ac7-b65e-13d614c0ecd3_4ed903fe-530c-402b-a4d8-639d37ae5f85/pptx/scripts/apply_theme.js");

const REPO = "C:/Users/einar/OneDrive/Documentos/Topicos_Regis/Semestral/recetia";
const D = JSON.parse(fs.readFileSync(path.join(__dirname, "data.json"), "utf8"));
const OUT = path.join(REPO, "docs/presentacion/RecetIA-presentacion.pptx");

const THEME = {
  name: "RecetIA",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "2B2420", lt1: "FFFFFF", dk2: "7A3218", lt2: "FBF3EE",
    accent1: "C4532D", accent2: "2F7D4F", accent3: "D9A400", accent4: "5B7896",
    accent5: "E8B9A6", accent6: "7A6E66", hlink: "C4532D", folHlink: "7A3218",
  },
};
const HEX = { brand: "C4532D", dark: "2B2420", soft: "FBE9E1", ok: "2F7D4F", muted: "7A6E66", line: "ECE3DA" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.title = "RecetIA — Proyecto final Tópicos Especiales II";
pres.author = "Einar Delgado";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "PORTADA",
  background: { color: HEX.dark },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.5, w: 6.3, h: 1.3, fontSize: 54, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENIDO",
  background: { color: "FFFFFF" },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.8, fontSize: 32, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.4, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: HEX.muted },
});

const txt = (slide, text, o) => slide.addText(text, { isTextBox: true, margin: 0, fontSize: 14, color: C.text1, ...o });
const card = (slide, x, y, w, h, name, fill = "lt2") =>
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: C[fill === "lt2" ? "background2" : fill] }, line: { color: HEX.line, width: 0.75 }, objectName: name });

// ------------------------------------------------------------------ 1. Portada
{
  pres.addSection({ title: "Introducción" });
  const s = pres.addSlide({ masterName: "PORTADA", sectionTitle: "Introducción" });
  s.addText("RecetIA", { placeholder: "title" });
  txt(s, "Recetas con lo que tienes en casa: IA generativa multiagente + MCP", { x: 0.6, y: 2.95, w: 6.3, h: 0.8, fontSize: 20, color: HEX.soft, italic: true });
  const rows = [
    ["Problema", "No sé qué cocinar con lo que tengo; las recetas de internet piden ingredientes que me faltan."],
    ["Solución", "5 agentes de IA sugieren recetas con mis ingredientes y las ajustan por chat (vegetariana, menos ingredientes, sin X)."],
    ["Alcance", "Sin compras en línea, sin nutrición detallada, sin registro de usuarios."],
  ];
  rows.forEach(([k, v], i) => {
    const y = 4.05 + i * 0.85;
    s.addShape(pres.shapes.OVAL, { x: 0.6, y: y + 0.05, w: 0.22, h: 0.22, fill: { color: C.accent1 }, line: { type: "none" }, objectName: `punto-${i}` });
    txt(s, [{ text: k + "  ", options: { bold: true, color: "FFFFFF" } }, { text: v, options: { color: "E9DED6" } }], { x: 1.0, y, w: 5.9, h: 0.75, fontSize: 14, valign: "top" });
  });
  txt(s, "Einar Delgado · Tópicos Especiales II · UTP FISC 1GS-242 · Prof. Regis Rivera · Dic. 2026", { x: 0.6, y: 6.85, w: 7, h: 0.35, fontSize: 11, color: "B8ABA2" });
  s.addImage({ path: path.join(REPO, "docs/presentacion/demo-ui.jpg"), x: 7.25, y: 1.2, w: 5.6, h: 5.6 * 751 / 1568, rounding: false, altText: "Captura de la interfaz de RecetIA con recetas y chat", objectName: "captura-app" });
  txt(s, "Demo en vivo: Ollama qwen2.5:3b local (GTX 1070) + servidor MCP", { x: 7.25, y: 4.0, w: 5.6, h: 0.4, fontSize: 12, color: "B8ABA2", italic: true });
  s.addNotes("Problema, solución y alcance acordado. Mostrar la captura y anunciar la demo al final.");
}

// ------------------------------------------------------------- 2. Arquitectura
{
  pres.addSection({ title: "Arquitectura" });
  const s = pres.addSlide({ masterName: "CONTENIDO", sectionTitle: "Arquitectura" });
  s.addText("Arquitectura: de 1 agente a 5 agentes + servidor MCP", { placeholder: "title" });
  card(s, 0.6, 1.4, 3.3, 2.3, "card-original");
  txt(s, "ORIGINAL", { x: 0.85, y: 1.55, w: 2.8, h: 0.3, fontSize: 12, bold: true, color: HEX.muted });
  s.addImage({ path: path.join(REPO, "docs/diagrams/arquitectura-original.png"), x: 0.8, y: 2.05, w: 2.9, h: 2.9 * 0.28, altText: "Arquitectura original con un solo agente", objectName: "diag-original" });
  txt(s, "Un agente conversacional y un LLM", { x: 0.85, y: 3.15, w: 2.8, h: 0.4, fontSize: 12, color: HEX.muted });
  const changes = [
    ["5 agentes especializados", "un modelo de 3B rinde mejor con tareas acotadas"],
    ["Bucle de reflexión", "Calidad revisa y devuelve feedback al Chef y al Ajustador"],
    ["MCP recetia-kb", "102 ingredientes, dietas y sustitutos (5 tools)"],
    ["LLM intercambiable", "local (Ollama) o nube (API compatible con OpenAI)"],
  ];
  changes.forEach(([k, v], i) => {
    const y = 4.0 + i * 0.75;
    s.addShape(pres.shapes.OVAL, { x: 0.6, y: y + 0.04, w: 0.22, h: 0.22, fill: { color: C.accent1 }, line: { type: "none" }, objectName: `cambio-${i}` });
    txt(s, [{ text: k, options: { bold: true, breakLine: true } }, { text: v, options: { color: HEX.muted, fontSize: 12 } }], { x: 0.95, y, w: 3.0, h: 0.7, fontSize: 14, valign: "top" });
  });
  txt(s, "FINAL (implementada)", { x: 4.4, y: 1.45, w: 4, h: 0.3, fontSize: 12, bold: true, color: HEX.brand });
  const fw = 8.4, fh = fw * 349 / 1568;
  s.addImage({ path: path.join(REPO, "docs/diagrams/arquitectura-final.png"), x: 4.4, y: 1.9, w: fw, h: fh, altText: "Arquitectura final multiagente con orquestador, cinco agentes, LLM, servidor MCP y SQLite", objectName: "diag-final" });
  // Stack chips
  const stack = ["FastAPI", "Pydantic v2", "Ollama qwen2.5:3b", "MCP SDK (stdio)", "SQLite", "HTML/JS", "pytest + CI"];
  let x = 4.4;
  stack.forEach((t, i) => {
    const w = 0.3 + t.length * 0.075;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 4.25, w, h: 0.4, rectRadius: 0.2, fill: { color: HEX.soft }, line: { type: "none" }, objectName: `chip-${i}` });
    txt(s, t, { x, y: 4.25, w, h: 0.4, fontSize: 12, color: HEX.brand, align: "center", valign: "middle", bold: true });
    x += w + 0.1;
  });
  card(s, 4.4, 4.95, 8.4, 1.9, "card-flujo");
  txt(s, "Flujo de una sugerencia", { x: 4.65, y: 5.1, w: 8, h: 0.35, fontSize: 14, bold: true });
  const flow = ["Despensa normaliza (MCP)", "Chef genera (JSON Schema)", "Calidad revisa las reglas", "Chef corrige con feedback", "Recetas + traza"];
  flow.forEach((t, i) => {
    const fx = 4.65 + i * 1.62;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: fx, y: 5.6, w: 1.42, h: 0.95, rectRadius: 0.1, fill: { color: i === 2 ? C.accent2 : C.accent1 }, line: { type: "none" }, objectName: `paso-${i}` });
    txt(s, t, { x: fx + 0.06, y: 5.6, w: 1.3, h: 0.95, fontSize: 12, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
  });
  s.addNotes("Cambios respecto al diagrama original enviado al profesor. Explicar el bucle de reflexión y por qué MCP.");
}

// ---------------------------------------------------------------- 3. Agentes
{
  pres.addSection({ title: "Multiagentes" });
  const s = pres.addSlide({ masterName: "CONTENIDO", sectionTitle: "Multiagentes" });
  s.addText("Dos equipos de agentes: uno construye y otro cocina", { placeholder: "title" });
  txt(s, "AGENTES DE DESARROLLO · Claude Code (.claude/agents)", { x: 0.6, y: 1.35, w: 6, h: 0.35, fontSize: 12, bold: true, color: HEX.brand });
  txt(s, "El humano es el director: define el alcance, revisa y hace merge", { x: 0.6, y: 1.7, w: 6, h: 0.35, fontSize: 12, italic: true, color: HEX.muted });
  const dev = [
    ["product-owner", "Idea, requerimientos, backlog, issues"],
    ["architect", "UX/UI, arquitectura, datos, API, ADR"],
    ["developer", "Features en ramas feat/* y fix/*"],
    ["reviewer", "Code review en cada PR"],
    ["qa-tester", "Pruebas, evals, reporte de bugs"],
    ["devops", "CI, Docker, despliegue"],
  ];
  dev.forEach(([k, v], i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = 0.6 + col * 3.05, y = 2.2 + row * 1.15;
    card(s, x, y, 2.9, 1.0, `dev-${k}`);
    txt(s, [{ text: k, options: { bold: true, breakLine: true, color: HEX.dark } }, { text: v, options: { fontSize: 12, color: HEX.muted } }], { x: x + 0.2, y: y + 0.12, w: 2.55, h: 0.8, fontSize: 15, valign: "top" });
  });
  txt(s, "+ 3 skills (prompts, reglas RN, flujo git) · CLAUDE.md · .mcp.json", { x: 0.6, y: 5.75, w: 6, h: 0.35, fontSize: 12, color: HEX.muted });

  txt(s, "AGENTES DE LA APLICACIÓN · runtime (app/agents)", { x: 6.95, y: 1.35, w: 5.8, h: 0.35, fontSize: 12, bold: true, color: HEX.ok });
  txt(s, "Orquestador supervisor + bucle generador/revisor", { x: 6.95, y: 1.7, w: 5.8, h: 0.35, fontSize: 12, italic: true, color: HEX.muted });
  const rt = [
    ["Router", "Clasifica la intención; RN-07 sin gastar tokens", "reglas + LLM"],
    ["Despensa", "Normaliza ingredientes y descarta lo que no es comida", "MCP + LLM"],
    ["Chef", "Genera recetas distintas en JSON estructurado", "LLM"],
    ["Ajustador", "Vegetariana, vegana, menos ingredientes, sin X, porciones", "LLM + MCP"],
    ["Calidad", "12 reglas de negocio, feedback y auto-corrección", "reglas + MCP"],
  ];
  rt.forEach(([k, v, tool], i) => {
    const y = 2.2 + i * 0.8;
    s.addShape(pres.shapes.OVAL, { x: 6.95, y: y + 0.08, w: 0.5, h: 0.5, fill: { color: C.accent2 }, line: { type: "none" }, objectName: `rt-icon-${i}` });
    txt(s, String(i + 1), { x: 6.95, y: y + 0.08, w: 0.5, h: 0.5, fontSize: 16, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
    txt(s, [{ text: k + "  ", options: { bold: true } }, { text: tool, options: { fontSize: 11, color: HEX.ok } }, { text: "", options: { breakLine: true } }, { text: v, options: { fontSize: 12, color: HEX.muted } }], { x: 7.6, y, w: 5.2, h: 0.72, fontSize: 15, valign: "top" });
  });
  card(s, 6.95, 6.3, 5.85, 0.75, "card-mcp", "background2");
  txt(s, [{ text: "MCP recetia-kb: ", options: { bold: true, color: HEX.brand } }, { text: "normalize_ingredients · get_pantry_basics · check_diet · get_substitutions · search_ingredients" }], { x: 7.15, y: 6.3, w: 5.5, h: 0.75, fontSize: 12, valign: "middle" });
  s.addNotes("Nivel 1: agentes que construyeron el software en cada fase del ciclo. Nivel 2: agentes que resuelven el problema del usuario.");
}

// ------------------------------------------------------------- 4. Entregables
{
  pres.addSection({ title: "Entregables" });
  const s = pres.addSlide({ masterName: "CONTENIDO", sectionTitle: "Entregables" });
  s.addText("Entregables: repositorio, pruebas, specs y modelo de datos", { placeholder: "title" });
  const stats = [
    [D.prs, "Pull Requests", "con review del agente y CI"],
    [D.issues, "Issues", "backlog, bug y mejora"],
    [D.commits, "Commits", `[agent:rol] · [human] · merges del director`],
    [D.tests, "Pruebas", `cobertura ${D.coverage} %, CI 3.11/3.12`],
  ];
  stats.forEach(([n, k, v], i) => {
    const x = 0.6 + i * 3.08;
    card(s, x, 1.4, 2.9, 1.65, `stat-${i}`);
    txt(s, String(n), { x: x + 0.25, y: 1.5, w: 2.5, h: 0.8, fontSize: 44, bold: true, color: HEX.brand, fontFace: "Cambria" });
    txt(s, [{ text: k, options: { bold: true, breakLine: true } }, { text: v, options: { fontSize: 12, color: HEX.muted } }], { x: x + 0.25, y: 2.3, w: 2.5, h: 0.7, fontSize: 14, valign: "top" });
  });
  // Specs
  card(s, 0.6, 3.35, 4.0, 3.65, "card-specs");
  txt(s, "Specs (spec-driven)", { x: 0.85, y: 3.5, w: 3.6, h: 0.35, fontSize: 15, bold: true });
  const specs = ["outcome · requirements (backlog)", "architecture (original vs final, 6 ADR)", "business-rules RN-01…RN-12", "api (REST + tools MCP)", "acceptance-criteria CA-01…CA-10", "data-model · ux-ui · testing", "deployment · ai-log · CHANGELOG"];
  txt(s, specs.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < specs.length - 1 } })), { x: 0.85, y: 3.95, w: 3.6, h: 2.9, fontSize: 13, paraSpaceAfter: 6, valign: "top" });
  // Data model
  card(s, 4.8, 3.35, 3.6, 3.65, "card-modelo");
  txt(s, "Modelo de datos (SQLite)", { x: 5.05, y: 3.5, w: 3.2, h: 0.35, fontSize: 15, bold: true });
  s.addImage({ path: path.join(REPO, "docs/diagrams/modelo-datos.png"), x: 5.0, y: 3.95, w: 3.2, h: 2.45, sizing: { type: "contain", w: 3.2, h: 2.45 }, altText: "Diagrama entidad relación con sesiones, ingredientes, recetas, mensajes y ejecuciones de agentes", objectName: "diag-datos" });
  txt(s, "Recetas versionadas con parent_id; traza en agent_runs", { x: 5.05, y: 6.45, w: 3.2, h: 0.45, fontSize: 11, color: HEX.muted });
  // Eval chart
  card(s, 8.6, 3.35, 4.2, 3.65, "card-eval");
  txt(s, "Evaluación con el LLM real (%)", { x: 8.85, y: 3.5, w: 3.8, h: 0.35, fontSize: 15, bold: true });
  s.addChart(pres.charts.BAR, [
    { name: "v1.0", labels: ["Recetas OK", "Ajustes OK"], values: D.evalV10 },
    { name: "v1.1", labels: ["Recetas OK", "Ajustes OK"], values: D.evalV11 },
  ], {
    x: 8.75, y: 3.95, w: 3.9, h: 2.95, valAxisMaxVal: 115, barDir: "col", barGapWidthPct: 60,
    chartColors: ["E8B9A6", "C4532D"], showTitle: false,
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 11, dataLabelColor: HEX.dark, dataLabelFontFace: "+mn-lt",
    showLegend: true, legendPos: "b", legendFontSize: 11, legendFontFace: "+mn-lt", legendColor: HEX.muted,
    valAxisMinVal: 0, valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" },
    catAxisLabelColor: HEX.muted, catAxisLabelFontSize: 11, catAxisLabelFontFace: "+mn-lt",
  });
  s.addNotes("4 elementos de la sección Entregar: repositorio Git (PRs, issues, commits humano/agente), pruebas automatizadas, specs y modelo de datos. La evaluación muestra el ciclo de feedback → mejora.");
}

// --------------------------------------------------------------- 5. AI log
{
  pres.addSection({ title: "AI Development Log" });
  const s = pres.addSlide({ masterName: "CONTENIDO", sectionTitle: "AI Development Log" });
  s.addText("AI Development Log: la IA en cada fase del ciclo", { placeholder: "title" });
  const phases = [
    ["Idea y requisitos", "product-owner"], ["UX/UI y arquitectura", "architect"], ["Desarrollo", "developer"],
    ["Code review", "reviewer"], ["Testing y evals", "qa-tester"], ["Deploy y mejoras", "devops"],
  ];
  phases.forEach(([k, a], i) => {
    const x = 0.6 + i * 2.05;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.4, w: 1.9, h: 0.95, rectRadius: 0.1, fill: { color: i % 2 ? HEX.soft : "F3E1D7" }, line: { type: "none" }, objectName: `fase-${i}` });
    txt(s, [{ text: k, options: { bold: true, breakLine: true } }, { text: a, options: { fontSize: 11, color: HEX.brand } }], { x: x + 0.12, y: 1.4, w: 1.7, h: 0.95, fontSize: 13, valign: "middle", align: "center" });
  });
  // prompt example
  card(s, 0.6, 2.65, 6.1, 2.55, "card-prompt");
  txt(s, "Ejemplo de prompt (S-10, agente qa-tester)", { x: 0.85, y: 2.8, w: 5.6, h: 0.35, fontSize: 13, bold: true, color: HEX.brand });
  txt(s, "«Encontré un bug: si hago una receta vegetariana y después pido menos ingredientes, vuelve a salir el pollo. Crea el issue con los pasos para reproducirlo, escribe primero una prueba que falle y luego corrígelo en una rama fix.»", { x: 0.85, y: 3.2, w: 5.6, h: 1.4, fontSize: 14, italic: true, valign: "top" });
  txt(s, "Resultado: issue #16 → prueba en rojo → fix RN-11 → PR #20", { x: 0.85, y: 4.65, w: 5.6, h: 0.4, fontSize: 12, color: HEX.ok, bold: true });
  // errors caught
  card(s, 6.9, 2.65, 5.9, 2.55, "card-errores");
  txt(s, "Errores de la IA detectados y corregidos", { x: 7.15, y: 2.8, w: 5.5, h: 0.35, fontSize: 13, bold: true, color: HEX.brand });
  const errs = [
    "3 variantes de «Pollo al ajillo» (sin ajo) → regla RN-03 de variedad",
    "«caldo de pollo» se resolvía como «pollo» → índice de alias en MCP",
    "Ajuste posterior perdía la dieta vegetariana → RN-11",
    `Ajustes que cumplían las reglas: ${D.evalV10[1]} % → auto-corrección → ${D.evalV11[1]} %`,
  ];
  txt(s, errs.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < errs.length - 1 } })), { x: 7.15, y: 3.2, w: 5.5, h: 1.95, fontSize: 13, paraSpaceAfter: 6, valign: "top" });
  // lessons
  const lessons = [
    ["Salida estructurada + reglas", "con un modelo de 3B, el JSON Schema y las reglas deterministas valen más que un prompt largo"],
    ["Conocimiento en MCP", "se prueba aparte y lo reutilizan la app y Claude Code"],
    ["Humano al mando", "los agentes proponen; el director decide el alcance y hace merge de cada PR"],
  ];
  lessons.forEach(([k, v], i) => {
    const x = 0.6 + i * 4.1;
    s.addShape(pres.shapes.OVAL, { x, y: 5.55, w: 0.45, h: 0.45, fill: { color: C.accent1 }, line: { type: "none" }, objectName: `leccion-${i}` });
    txt(s, String(i + 1), { x, y: 5.55, w: 0.45, h: 0.45, fontSize: 15, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
    txt(s, [{ text: k, options: { bold: true, breakLine: true } }, { text: v, options: { fontSize: 12, color: HEX.muted } }], { x: x + 0.6, y: 5.5, w: 3.3, h: 1.2, fontSize: 14, valign: "top" });
  });
  s.addNotes("Registro completo en specs/ai-log.md (12 sesiones). Cerrar con la DEMO: ingredientes → recetas → 'Hazla vegetariana' → 'con menos ingredientes' → pregunta fuera de alcance.");
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("ok", OUT);
})();
