// Builds report/VP8_SBSE_Final_Presentation.pptx from report/deck/deck_data.json and saved figures.
// Run: cd report/deck && python export_deck_data.py && NODE_PATH=$PWD/node_modules node build_deck.js
// Optional: PPTX_SKILL=<dir with scripts/apply_theme.js> writes the theme colours into the file.
const pptxgen = require("pptxgenjs");
const path = require("path");
const fs = require("fs");

const D = JSON.parse(fs.readFileSync(path.join(__dirname, "deck_data.json")));
const ROOT = path.join(__dirname, "..", "..");
const R = (...p) => path.join(ROOT, ...p);
const OUT = path.join(__dirname, "..", "VP8_SBSE_Final_Presentation.pptx");
const pngSize = (f) => { const b = fs.readFileSync(f); return [b.readUInt32BE(16), b.readUInt32BE(20)]; };

const THEME = {
  name: "VP8 Search",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B1F24", lt1: "FFFFFF", dk2: "1F2A44", lt2: "F2F4F7",
    accent1: "245E9B", accent2: "00877D", accent3: "C2524E", accent4: "D19B2C",
    accent5: "66798A", accent6: "A66B21", hlink: "245E9B", folHlink: "00877D",
  },
};
const H = THEME.colors;
const M = ["random_search", "coverage_greedy", "nsga2", "matched_random_seed_nsga2", "llm_seed_nsga2", "interactive_llm_nsga2"];
const LAB = { random_search: "Random search", coverage_greedy: "Coverage-greedy", nsga2: "NSGA-II (baseline)",
  matched_random_seed_nsga2: "NSGA-II + size-matched random seed", llm_seed_nsga2: "NSGA-II + LLM seed",
  interactive_llm_nsga2: "NSGA-II + LLM seed + midpoint preference" };
const SHORT = { random_search: "Random", coverage_greedy: "Greedy", nsga2: "NSGA-II", matched_random_seed_nsga2: "Matched seed",
  llm_seed_nsga2: "LLM seed", interactive_llm_nsga2: "LLM + pref." };
const MHEX = { random_search: H.accent5, coverage_greedy: H.accent4, nsga2: H.accent1, matched_random_seed_nsga2: H.accent6,
  llm_seed_nsga2: H.accent2, interactive_llm_nsga2: H.accent3 };
const S = D.summary;
const f3 = (x) => (x == null ? "–" : x.toFixed(3));
const pct = (x, d = 1) => (100 * x).toFixed(d) + "%";
const C3 = (k) => D.contrasts[k];
const n3 = D.three_d.length;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.author = "Nishanth Patri and Bharath Kamma";
pres.title = "Choosing VP8 configurations to retest: NSGA-II with and without LLM seeding";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.7, w: 11.7, h: 2.1, fontSize: 40, bold: true,
        color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.1, w: 11.7, h: 2.0, fontSize: 18,
        color: "CADCFC", valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.3, w: 12.1, h: 0.85, fontSize: 30, bold: true,
        color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "VP8 regression-test selection with NSGA-II · Patri & Kamma", options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontSize: 10,
        color: C.accent5, margin: 0, fontFace: "Calibri" } } },
  ],
  slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: C.accent5, align: "right", margin: 0 },
});

const T = (slide, text, o) => slide.addText(text, { isTextBox: true, margin: 0, fontSize: 15, color: C.text1, valign: "top", ...o });
function card(slide, { x, y, w, h, head, body, accent = C.accent1, headSize = 16, bodySize = 14, fill = C.background2 }) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.08 });
  slide.addShape(pres.shapes.OVAL, { x: x + 0.25, y: y + 0.25, w: 0.22, h: 0.22, fill: { color: accent }, line: { color: accent } });
  T(slide, head, { x: x + 0.6, y: y + 0.14, w: w - 0.8, h: 0.44, fontSize: headSize, bold: true, color: C.text2, valign: "middle" });
  T(slide, body, { x: x + 0.25, y: y + 0.7, w: w - 0.5, h: h - 0.85, fontSize: bodySize });
}
function stat(slide, { x, y, w, value, label, color = C.accent1, size = 40 }) {
  T(slide, value, { x, y, w, h: 0.8, fontSize: size, bold: true, color, fontFace: "Cambria", valign: "bottom" });
  T(slide, label, { x, y: y + 0.85, w, h: 0.75, fontSize: 13, color: C.accent5 });
}
const bullets = (items, o = {}) => items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, paraSpaceAfter: 6, ...o } }));
const hdr = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: H.dk2 } } });
const AX = { catAxisLabelColor: "4A5568", valAxisLabelColor: "4A5568", catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 11, valGridLine: { color: "E2E8F0", size: 0.75 }, catGridLine: { style: "none" },
  dataLabelFontFace: "+mn-lt", dataLabelFontSize: 11, dataLabelColor: "1B1F24", legendFontFace: "+mn-lt", legendFontSize: 12,
  titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: "1F2A44", valAxisTitleFontFace: "+mn-lt", catAxisTitleFontFace: "+mn-lt",
  valAxisTitleColor: "4A5568", catAxisTitleColor: "4A5568", valAxisTitleFontSize: 12, catAxisTitleFontSize: 12 };
function image(slide, file, { x, y, w, h }) {
  const [iw, ih] = pngSize(file); const r = Math.min(w / iw, h / ih); const ww = iw * r, hh = ih * r;
  slide.addImage({ path: file, x: x + (w - ww) / 2, y: y + (h - hh) / 2, w: ww, h: hh });
}

const L = D.landscape;
const nsga = S.nsga2, rnd = S.random_search, llm = S.llm_seed_nsga2, mat = S.matched_random_seed_nsga2, inter = S.interactive_llm_nsga2, gr = S.coverage_greedy;

// 1 ------------------------------------------------------------------------------------------- Title
pres.addSection({ title: "Intro" });
let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Intro" });
s.addText("Which VP8 configurations should we retest after a release?", { placeholder: "title" });
s.addText([
  { text: "Multi-objective search with NSGA-II, and a separate comparison with LLM-seeded starting suites", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 10 } },
  { text: "Nishanth Patri · Bharath Kamma", options: { fontSize: 16, color: "FFFFFF" } },
], { placeholder: "body" });
s.addNotes(`Hi, we're Nishanth and Bharath. Our project asks a practical regression-testing question: after a new release of the VP8 video encoder, which of its configurations should we re-run if we can only afford a small subset?
Our main method is standard NSGA-II. Following our professor's feedback, the LLM appears only as a separate comparative run, where it suggests a starting suite.`);

// 2 ------------------------------------------------------------------------------------------- Task
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Intro" });
s.addText("The SE task: regression-test selection", { placeholder: "title" });
T(s, bullets([
  "A release can slow down only some configurations, so testing one default configuration misses regressions.",
  "Running all configurations after every release is expensive.",
  "Task: pick a small suite of configurations that catches slowdowns, exercises many option combinations, and is cheap to run.",
  "Data: Kaltenecker et al.'s VP8 performance-evolution dataset, with 15 releases (v0.9.1 to v1.8.0) and 2,736 measured configurations each.",
]), { x: 0.6, y: 1.45, w: 6.6, h: 4.6, fontSize: 17 });
stat(s, { x: 7.7, y: 1.4, w: 4.9, value: "2,256", label: "eligible configurations per release after removing the documented invalid rtQuality + twoPass rows" });
stat(s, { x: 7.7, y: 3.15, w: 4.9, value: "2^2256", label: "possible suites, about 10^679, so manual or exhaustive choice is impossible", color: C.accent3 });
stat(s, { x: 7.7, y: 4.9, w: 4.9, value: "0–12%", label: "of configurations regress (>5% slower) in a given release transition, so regressions are rare targets", color: C.accent2 });
s.addNotes(`The software-engineering task is regression-test selection for a configurable system.
VP8 has many options, such as quality mode, threads and two-pass encoding, and a release can slow down some combinations but not others. The dataset measures 2,736 configurations across 15 releases. After removing rows the dataset authors document as invalid, 2,256 configurations remain in every release.
A suite is any subset, so there are 2 to the power 2,256 possible suites. Nobody can pick among those by hand, and regressions are rare: between 0 and 12 percent of configurations get more than 5 percent slower in a transition.`);

// 3 ------------------------------------------------------------------------------------------- Formulation
pres.addSection({ title: "Formulation" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Formulation" });
s.addText("Problem formulation: genotype and fitness", { placeholder: "title" });
card(s, { x: 0.6, y: 1.4, w: 5.7, h: 2.2, head: "Representation (genotype)", accent: C.accent1, body: [
  { text: "x ∈ {0,1}^2256: bit i = 1 means run configuration i.", options: { breakLine: true } },
  { text: "Constraint: at least one bit set (empty children are repaired).", options: { breakLine: true } },
  { text: "Example: 0001000…0100 is a 2-configuration suite.", options: { italic: true, color: H.accent5 } }] });
card(s, { x: 0.6, y: 3.8, w: 5.7, h: 2.9, head: "Evaluation protocol (no peeking)", accent: C.accent3, body: bullets([
  "Search uses only the previous transition A→B (e.g. v1.6.1→v1.7.0).",
  "One suite is chosen from the final front and locked.",
  "Only then is the next transition B→C opened and the suite scored.",
  `13 chronological A→B→C cases; ${D.heldout_targets.length} have regressions in B→C.`], { fontSize: 14 }) });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.6, y: 1.4, w: 6.1, h: 5.3, fill: { color: C.background2 }, line: { color: C.background2 }, rectRadius: 0.08 });
T(s, "Three objectives on the training transition", { x: 6.9, y: 1.55, w: 5.6, h: 0.45, fontSize: 16, bold: true, color: C.text2 });
T(s, [
  { text: "maximize  D(S) = ½·R(S) + ½·SR(S)", options: { bold: true, breakLine: true, fontFace: "Cambria" } },
  { text: "R = detected regressions / all regressions (runtime up by more than 5%); SR = the same, weighted by slowdown size", options: { fontSize: 13, color: H.accent5, breakLine: true } },
  { text: " ", options: { fontSize: 8, breakLine: true } },
  { text: "maximize  Q(S) = |∪ pairs(i), i ∈ S| / |all pairs|", options: { bold: true, breakLine: true, fontFace: "Cambria" } },
  { text: "pairwise coverage of feature-value combinations (1,077 pairs over 27 encoded columns)", options: { fontSize: 13, color: H.accent5, breakLine: true } },
  { text: " ", options: { fontSize: 8, breakLine: true } },
  { text: "minimize  C(S) = Σ t_new(i), i ∈ S", options: { bold: true, breakLine: true, fontFace: "Cambria" } },
  { text: "total measured runtime of the chosen configurations in the newer release", options: { fontSize: 13, color: H.accent5 } },
], { x: 6.9, y: 2.15, w: 5.6, h: 4.4, fontSize: 17 });
s.addNotes(`A solution is a bit string with one bit per eligible configuration: a 1 means we run that configuration. Children that come out empty are repaired.
There are three objectives. D is a detection score: half recall of regressions, meaning configurations more than 5 percent slower, and half severity-weighted recall, so bigger slowdowns count more. Q is pairwise coverage: the fraction of feature-value pairs that at least one chosen configuration exercises. C is cost: the summed measured runtime.
The key point is the protocol. The search only sees the previous transition. We lock one suite, then open the next transition and score it. This mimics real use, where you choose tests before you know which configurations regressed.`);

// 4 ------------------------------------------------------------------------------------------- Operators
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Formulation" });
s.addText("Search operators and settings", { placeholder: "title" });
s.addTable([
  [hdr("Component"), hdr("Choice"), hdr("Why")],
  ["Initial population", "40 random suites, log-uniform size 1…2,256", "covers tiny cheap suites and large high-recall suites"],
  ["Selection", "binary tournament on (Pareto rank, crowding distance)", "prefers better fronts, then less crowded trade-offs"],
  ["Crossover", "uniform: each bit from either parent", "positions are independent configurations, with no order to preserve"],
  ["Mutation", "bit-flip, p = 0.0004 per bit (≈ 0.9 flips per child)", "suites are sparse, and a larger p would add hundreds of tests"],
  ["Replacement", "elitist (μ+λ): non-dominated sorting + crowding", "keeps the best trade-offs found so far"],
  ["Budget", "640 evaluations = 16 generations, same for every method", "initial population counted; equal budget makes comparisons fair"],
  ["Tuning", "population {10, 20, 40} × mutation {0.0002, 0.0004, 0.0008}", "40 and 0.0004 had the best mean hypervolume"],
], { x: 0.6, y: 1.4, w: 12.1, colW: [2.2, 4.6, 5.3], fontSize: 14, fontFace: "Calibri", color: "1B1F24",
     border: { type: "solid", pt: 0.75, color: "E2E8F0" }, rowH: 0.56, valign: "middle" });
T(s, "Baselines use the same evaluator and budget: random search (independent random suites) and coverage-greedy (sampled greedy additions, every trial charged).",
  { x: 0.6, y: 6.15, w: 12.1, h: 0.6, fontSize: 14, italic: true, color: C.accent5 });
s.addNotes(`We use NSGA-II with standard binary operators. The initial suites have log-uniform sizes, so we start with both tiny and large suites. Selection is a binary tournament on Pareto rank and then crowding distance. Crossover is uniform because the bits are independent configurations. Mutation is a per-bit flip with probability 0.0004, which is about one flip per child. With 2,256 bits, a textbook rate would add hundreds of configurations at once.
Every method gets exactly 640 objective evaluations, including the initial population. We picked population 40 and mutation 0.0004 from a small tuning grid.
The two baselines, random search and a coverage-greedy method, use the same evaluator and the same budget.`);

// 5 ------------------------------------------------------------------------------------------- Landscape
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Formulation" });
s.addText("Fitness landscape and why NSGA-II", { placeholder: "title" });
image(s, R("results/abstract_aligned_study/figures_extra/landscape_random_suites.png"), { x: 0.5, y: 1.3, w: 8.3, h: 3.6 });
T(s, `${L.suites.toLocaleString()} random suites on ${L.pair.replace("__", " → ")} (${L.regressions} regressions). Small suites (≤ 20 configurations) already reach a median coverage of ${f3(L.median_coverage_size_le_20)}, but a median recall of only ${f3(L.median_recall_size_le_20)}.`,
  { x: 0.6, y: 5.0, w: 8.1, h: 0.9, fontSize: 13, italic: true, color: C.accent5 });
card(s, { x: 9.0, y: 1.35, w: 3.75, h: 1.75, head: "Plateaus", accent: C.accent2, bodySize: 13,
  body: "Coverage saturates after a handful of tests, and recall is flat at 0 until a suite hits a rare regression." });
card(s, { x: 9.0, y: 3.25, w: 3.75, h: 1.75, head: "Conflicting objectives", accent: C.accent3, bodySize: 13,
  body: "Recall grows roughly linearly with cost. There is no single best suite, only trade-offs." });
card(s, { x: 9.0, y: 5.15, w: 3.75, h: 1.6, head: "So: NSGA-II", accent: C.accent1, bodySize: 13,
  body: "It returns a whole Pareto front with no weights to tune, and crowding keeps the front spread out." });
s.addNotes(`To understand the landscape, we sampled 4,000 random suites. Coverage climbs very fast: twenty configurations already cover most feature-value pairs, so coverage is a plateau. Recall stays at zero until a suite happens to include one of the rare regressing configurations, which is another plateau, then grows roughly in proportion to cost.
So the objectives conflict and the landscape is flat in places. That's why we use a Pareto-based algorithm: NSGA-II gives the tester a whole set of trade-offs instead of one weighted answer, and crowding distance keeps that set spread out.`);

// 6 ------------------------------------------------------------------------------------------- Novelty
pres.addSection({ title: "Novelty" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Novelty" });
s.addText("Novelty: a controlled LLM-seeding comparison", { placeholder: "title" });
T(s, bullets([
  "Prior SBSE work on product-line testing uses random or heuristic starting populations (Henard et al. 2013, Hierons et al. 2020).",
  `Our variation: one suite proposed by ${D.llm.model} goes into slot 1 of NSGA-II's population; the other 39 stay random.`,
  `The model saw only the release names and the features of ${D.llm.candidates} sampled configurations: no runtimes, no regression labels. Its first suite has ${Math.min(...D.llm.suite1_sizes)}–${Math.max(...D.llm.suite1_sizes)} configurations.`,
  "Control: the same engine with a random suite of the same size, drawn from the same 128 candidates. This separates the LLM's choice from simply injecting one small suite.",
  "Extension: a midpoint preference (cost ≤ 10% of the full suite; equal weight on coverage and cost saving) that steers the second half of the search.",
]), { x: 0.6, y: 1.4, w: 7.2, h: 5.3, fontSize: 16 });
const rowsM = M.map((m) => [{ text: SHORT[m], options: { bold: true, color: MHEX[m] } },
  { text: { random_search: "40 random, independent", coverage_greedy: "greedy additions", nsga2: "40 random", matched_random_seed_nsga2: "1 matched random + 39 random",
    llm_seed_nsga2: "1 LLM + 39 random", interactive_llm_nsga2: "1 LLM + 39 random, preference at eval 320" }[m] }]);
s.addTable([[hdr("Method"), hdr("Start / variation")], ...rowsM], { x: 8.1, y: 1.45, w: 4.6, colW: [1.5, 3.1], fontSize: 13,
  fontFace: "Calibri", color: "1B1F24", border: { type: "solid", pt: 0.75, color: "E2E8F0" }, rowH: 0.62, valign: "middle" });
T(s, "All six: same fitness, same 640-evaluation budget, 30 seeds × 13 transitions.", { x: 8.1, y: 5.9, w: 4.6, h: 0.8, fontSize: 13, italic: true, color: C.accent5 });
s.addNotes(`What's new? Earlier search-based work on product-line testing starts from random or heuristic populations. Our variation puts one suite proposed by a language model into the starting population.
The model never saw runtimes or regression labels, only the release names and the feature values of 128 sampled configurations.
We care a lot about the control. If the LLM seed helps, is that because the model chose well, or just because we injected one small, cheap suite? So we also run the same engine with a random suite of exactly the same size, drawn from the same 128 candidates.
The last variant adds a preference halfway through the search: stay under 10 percent of the full cost, and weigh coverage and cost saving equally.
In total that's six methods, each run with 30 seeds on 13 transitions: 2,340 runs.`);

// 7 ------------------------------------------------------------------------------------------- Live run
pres.addSection({ title: "Live run" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Live run" });
s.addText("Live search run", { placeholder: "title" });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 1.35, w: 12.1, h: 0.62, fill: { color: H.dk2 }, line: { color: H.dk2 }, rectRadius: 0.06 });
T(s, "python -m experiments.live_demo        # about 5 seconds", { x: 0.85, y: 1.43, w: 11.7, h: 0.46, fontSize: 15, fontFace: "Courier New", color: "FFFFFF", valign: "middle" });
const demoLines = D.demo.split("\n");
// Show the NSGA-II block only (the LLM run follows it live): header, every 3rd generation, and the two locked suites.
const end = demoLines.findIndex((l) => l.startsWith("LLM seed suite"));
const keep = [];
for (const l of demoLines.slice(0, end)) {
  if (/^\s+\d+\s+\d+/.test(l)) { if (/^\s+(1|4|7|10|13|16)\s/.test(l)) keep.push(l); continue; }
  if (/rule\s*:/.test(l)) { const [a, b, c] = l.split(" | "); keep.push(a.trimEnd() + " | " + b); keep.push("      -> " + c); continue; }
  if (l.trim()) keep.push(l.replace("Suite locked; now opening", "Locked. Opening"));
}
s.addShape(pres.shapes.RECTANGLE, { x: 0.6, y: 2.1, w: 12.1, h: 4.3, fill: { color: "F7F9FC" }, line: { color: "E2E8F0", width: 0.75 } });
T(s, keep.join("\n"), { x: 0.75, y: 2.2, w: 11.85, h: 4.1, fontSize: 11, fontFace: "Courier New", color: "1B1F24" });
T(s, "Watch the HV column rise each generation. Then the locked suite is scored on the next release: high training detection does not mean high next-release recall.",
  { x: 0.6, y: 6.45, w: 12.1, h: 0.5, fontSize: 13, italic: true, color: C.accent5 });
s.addNotes(`Now we run the search live. [Switch to the terminal and run: python -m experiments.live_demo]
It searches the v1.6.1 to v1.7.0 transition with a population of 40 for 640 evaluations. Each line is one generation: the size of the Pareto front, its hypervolume, and the best recall, coverage and cost on it. Hypervolume rises every generation, so the search is clearly improving the training front.
At the end we lock two suites: one chosen by the coverage-and-cost preference, and one chosen by the best training detection score under the same cost cap. Only then do we open v1.7.0 to v1.8.0. The detection-chosen suite has perfect training detection at about 8 percent cost, but on the next release it catches only 2 of 17 regressions. That's about what a random suite of the same size would catch, and the next slides explain why.
[If the live run fails, this slide shows the saved output of the same command.]`);

// 8 ------------------------------------------------------------------------------------------- Convergence
pres.addSection({ title: "Results" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Convergence: training hypervolume over generations", { placeholder: "title" });
const conv = M.filter((m) => m !== "coverage_greedy").map((m) => ({ name: SHORT[m], labels: D.convergence[m].map((p) => String(p[0])), values: D.convergence[m].map((p) => +p[1].toFixed(4)) }));
s.addChart(pres.charts.LINE, conv, { x: 0.5, y: 1.3, w: 8.4, h: 5.5, ...AX, chartColors: M.filter((m) => m !== "coverage_greedy").map((m) => MHEX[m]),
  lineSize: 2.25, lineDataSymbol: "circle", lineDataSymbolSize: 5, showLegend: true, legendPos: "b",
  valAxisMinVal: 0.45, valAxisMaxVal: 0.95, valAxisLabelFormatCode: "0.00", showValAxisTitle: true, valAxisTitle: "median training hypervolume",
  showCatAxisTitle: true, catAxisTitle: "objective evaluations (40 per generation)", showTitle: false });
stat(s, { x: 9.2, y: 1.35, w: 3.6, value: f3(nsga.hypervolume_3d), label: `NSGA-II final hypervolume (median over the ${n3} transitions with training regressions)`, color: C.accent1, size: 36 });
stat(s, { x: 9.2, y: 3.05, w: 3.6, value: f3(rnd.hypervolume_3d), label: "random search at the same budget", color: C.accent5, size: 36 });
stat(s, { x: 9.2, y: 4.75, w: 3.6, value: f3(gr.hypervolume_3d), label: "coverage-greedy (not plotted): it chases coverage and ignores detection", color: C.accent4, size: 36 });
s.addNotes(`This is convergence of the fitness, measured as hypervolume of the training Pareto front after each generation, the median over the ${n3} transitions that have training regressions.
All NSGA-II variants keep improving through all 16 generations, and they separate from random search after the second generation. At the end, NSGA-II reaches ${f3(nsga.hypervolume_3d)}, against ${f3(rnd.hypervolume_3d)} for random search. Coverage-greedy only reaches ${f3(gr.hypervolume_3d)}, because it builds suites for coverage and never trades for detection.
The seeded variants finish a little higher, about ${f3(llm.hypervolume_3d)}. The next slide shows that the size-matched random seed does just as well. The preference variant is lower by design, because after the midpoint it stops spreading the front and focuses on the cheap region.`);

// 9 ------------------------------------------------------------------------------------------- Comparison
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Comparison with baselines, with statistics", { placeholder: "title" });
const tb = [[hdr("Method"), hdr("Training HV"), hdr("Next-release recall*"), hdr("Chance recall"), hdr("Cost of chosen suite")]];
for (const m of M) {
  const x = S[m];
  tb.push([{ text: LAB[m], options: { bold: m === "nsga2", color: MHEX[m] } }, f3(x.hypervolume_3d), f3(x.det_target_recall), f3(x.chance_recall_det), pct(x.det_target_cost_fraction)]);
}
s.addTable(tb, { x: 0.6, y: 1.35, w: 12.1, colW: [4.6, 1.7, 2.2, 1.7, 1.9], fontSize: 14, fontFace: "Calibri", color: "1B1F24",
  border: { type: "solid", pt: 0.75, color: "E2E8F0" }, rowH: 0.42, align: "center", valign: "middle" });
const c1 = C3("nsga2|random_search|hypervolume"), c2 = C3("llm_seed_nsga2|nsga2|hypervolume"), c3 = C3("llm_seed_nsga2|matched_random_seed_nsga2|hypervolume"),
  c4 = C3("interactive_llm_nsga2|llm_seed_nsga2|hypervolume"), c5 = C3("llm_seed_nsga2|nsga2|det_target_recall");
const sig = (c) => `significantly better on ${c.better}/${c.n}, worse on ${c.worse}/${c.n}; median A12 = ${c.a12.toFixed(2)}`;
T(s, bullets([
  `NSGA-II vs random search (training HV): ${sig(c1)}.`,
  `LLM seed vs NSGA-II (training HV): ${sig(c2)}. LLM seed vs size-matched random seed: ${sig(c3)}.`,
  `Midpoint preference vs LLM seed (training HV): ${sig(c4)}. This is expected, because the preference narrows the front.`,
  `Next-release recall, LLM seed vs NSGA-II: ${sig(c5)}.`,
], { fontSize: 14 }), { x: 0.6, y: 4.5, w: 12.1, h: 1.9 });
T(s, `HV: median over the ${n3} transitions with training regressions. *Recall of the suite chosen by training detection under a 10% cost cap, median over the ${D.heldout_targets.length} next-release transitions with regressions. Chance = expected recall of a random suite of the same size. Tests: two-sided Mann–Whitney U (Wilcoxon signed-rank for the three methods that share a random stream), Holm-corrected across all ${D.holm_family} transition × method-pair tests per metric.`,
  { x: 0.6, y: 6.35, w: 12.1, h: 0.6, fontSize: 10.5, color: C.accent5 });
s.addNotes(`Here's the full comparison. On the training problem, NSGA-II beats random search on every one of the ${n3} transitions after Holm correction, with a median A12 of ${c1.a12.toFixed(2)}. A12 is the probability that a random NSGA-II run beats a random baseline run.
The LLM seed does not significantly change hypervolume on any transition, and neither does the size-matched random seed. Any small edge the seeded runs have comes from injecting one small suite, not from the LLM's choice.
The middle columns are the important ones. When we score the locked suite on the next release, every method catches very little, and below what a random suite of the same size would catch by chance. So the search solves the training problem well, but that success does not carry over to the next release.`);

// 10 ------------------------------------------------------------------------------------------ Why
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Why next-release recall failed: regressions don't repeat", { placeholder: "title" });
image(s, R("results/abstract_aligned_study/figures_extra/regression_persistence.png"), { x: 0.5, y: 1.25, w: 8.6, h: 4.0 });
const P = D.persist_stats;
card(s, { x: 9.3, y: 1.3, w: 3.45, h: 1.7, head: `${P.both_total} overlaps`, accent: C.accent3, bodySize: 13,
  body: `No configuration regressed in two consecutive transitions, in all ${P.n} cases.` });
card(s, { x: 9.3, y: 3.15, w: 3.45, h: 1.7, head: "They bounce back", accent: C.accent1, bodySize: 13,
  body: `A median of ${pct(P.faster_next_median, 0)} of last release's regressors get faster in the next one.` });
card(s, { x: 9.3, y: 5.0, w: 3.45, h: 1.75, head: "Negative correlation", accent: C.accent2, bodySize: 13,
  body: `Runtime change A→B vs B→C is negative in ${P.corr_negative} of ${P.n} transitions: the fitness points at the wrong configurations.` });
T(s, "Succeeded: the optimisation problem itself, where NSGA-II reliably finds better trade-offs (slides 8–9). Failed: transfer, because history-based detection is not a predictor of the next release's regressions in this dataset.",
  { x: 0.6, y: 5.45, w: 8.5, h: 1.3, fontSize: 14, color: C.text2 });
s.addNotes(`So why did the search succeed on training and fail on the next release? This chart is the answer.
For every transition, the grey bar is how many configurations regressed in the training transition and the red bar is how many regressed in the next one. The overlap is zero every time: no configuration regressed twice in a row.
In fact, last release's regressors almost always get faster in the next release, which looks like recovery after a slowdown or measurement noise around the 5 percent threshold. The correlation between consecutive runtime changes is negative in ${P.corr_negative} of ${P.n} transitions.
So a fitness function that rewards catching last release's regressions points the search at configurations that are least likely to regress next. That's why next-release recall is below chance. The search algorithm works. The signal we gave it, regression history, does not predict the future in this dataset.`);

// 11 ------------------------------------------------------------------------------------------ Instances
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Instance by instance: where search helps most", { placeholder: "title" });
const inst = D.three_d;
const lab = inst.map((t) => { const [b, c] = t.split("__"); return `${b.replace("v", "")}→${c.replace("v", "")}`; });
const ser = ["random_search", "nsga2", "llm_seed_nsga2"].map((m) => ({ name: SHORT[m], labels: lab, values: inst.map((t) => +D.per_transition[t][m].hypervolume.toFixed(3)) }));
s.addChart(pres.charts.BAR, ser, { x: 0.5, y: 1.3, w: 8.4, h: 5.5, barDir: "col", barGrouping: "clustered", ...AX,
  chartColors: [MHEX.random_search, MHEX.nsga2, MHEX.llm_seed_nsga2], showLegend: true, legendPos: "b", valAxisMinVal: 0, valAxisMaxVal: 1.05,
  valAxisLabelFormatCode: "0.0", showValAxisTitle: true, valAxisTitle: "median training hypervolume", showCatAxisTitle: true,
  catAxisTitle: "target transition B→C (search ran on the transition before it)", catAxisLabelFontSize: 10, showTitle: false });
const pt = D.per_transition;
const gap = inst.map((t) => [t, pt[t].nsga2.hypervolume - pt[t].random_search.hypervolume, pt[t].training_regressions]).sort((a, b) => b[1] - a[1]);
const big = gap[0];
const sat = gap.filter((g) => g[2] <= 1)[0];
const hard = gap.filter((g) => g[2] >= 100).sort((a, b) => a[1] - b[1])[0];
const nm = (t) => t.split("__").map((v) => v.replace("v", "")).join("→");
const regs = (n) => `${n} training regression${n === 1 ? "" : "s"}`;
card(s, { x: 9.2, y: 1.35, w: 3.55, h: 1.75, head: "Largest gain", accent: C.accent1, bodySize: 12,
  body: `${nm(big[0])}: +${big[1].toFixed(2)} HV. Only ${regs(big[2])}: a small targeted suite catches them, which random sampling rarely finds.` });
card(s, { x: 9.2, y: 3.25, w: 3.55, h: 1.75, head: "Hard case", accent: C.accent3, bodySize: 12,
  body: `${nm(hard[0])}: +${hard[1].toFixed(2)} HV. ${regs(hard[2])} spread everywhere: recall only grows with cost, so every front is a steep trade-off.` });
card(s, { x: 9.2, y: 5.15, w: 3.55, h: 1.6, head: "Saturated case", accent: C.accent4, bodySize: 12,
  body: sat ? `${nm(sat[0])}: ${regs(sat[2])}. One cheap configuration catches it, so all methods reach HV ≈ 1.` : "" });
s.addNotes(`Looking instance by instance, NSGA-II beats random search on every transition, but by very different margins.
The largest gain is on ${nm(big[0])}, where there were only ${regs(big[2])}. A small, targeted suite can catch all of them cheaply. NSGA-II finds that suite, and random sampling almost never does.
The hard case is ${nm(hard[0])}, with ${regs(hard[2])} spread across the configuration space. There, recall can only grow by paying cost, so the front is a steep trade-off for everyone and the gain is small.
${sat ? `On ${nm(sat[0])} there is just one training regression. One cheap configuration catches it, so every method saturates.` : ""}
In the four transitions with no training regressions, the problem collapses to coverage and cost, which every method solves almost perfectly. That's why those four are excluded from the 3-D hypervolume comparison.`);

// 12 ------------------------------------------------------------------------------------------ Conclusions
pres.addSection({ title: "Wrap-up" });
s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Wrap-up" });
T(s, "Conclusions", { x: 0.8, y: 0.55, w: 11.7, h: 0.8, fontSize: 34, bold: true, color: "FFFFFF", fontFace: "Cambria" });
T(s, bullets([
  `NSGA-II solves the formulated problem well: it beats random search and greedy on all ${n3} transitions with a 3-D front.`,
  "LLM seeding (one suggested suite) gives no significant gain over plain NSGA-II, and a size-matched random seed does just as well.",
  "The midpoint preference reliably trades front spread for cheap, high-coverage suites.",
  "Next-release recall is at or below chance for every method: in VP8, last release's regressions never repeat, so history-based detection is the wrong signal.",
  "Next steps: predict regressions from code changes or features rather than history; a real human-in-the-loop study; more systems than VP8.",
], { fontSize: 17, color: "FFFFFF" }), { x: 0.8, y: 1.55, w: 11.7, h: 4.6 });
T(s, "Questions? Code, data and every run: github.com/N-Patri0411/sbse-llm-regression-testing", { x: 0.8, y: 6.4, w: 11.7, h: 0.5, fontSize: 15, color: "CADCFC" });
s.addNotes(`To conclude: NSGA-II works for the problem as we formulated it. It clearly beats random search and greedy.
A single LLM-suggested starting suite does not significantly change the results, and a random suite of the same size does just as well, so we can't attribute any benefit to the model's choice.
The preference variant behaves as designed.
The honest headline is that no method predicts the next release's regressions, and we can show why: in this dataset, regressions never repeat. To do better, the fitness needs a signal that actually predicts future regressions, such as code changes or a learned model, and we'd like to run a real study with testers.
Thanks, and we're happy to take questions.`);

pres.writeFile({ fileName: OUT }).then(async () => {
  if (process.env.PPTX_SKILL) {
    const { applyTheme } = require(path.join(process.env.PPTX_SKILL, "scripts/apply_theme.js"));
    await applyTheme(OUT, THEME);
  }
  console.log("wrote", OUT);
});
