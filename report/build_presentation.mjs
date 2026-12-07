import fs from 'node:fs/promises';
import { Presentation, PresentationFile } from 'file:///C:/Program%20Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1205-1369-0_26.1205.1369.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';

const root = process.cwd();
const deck = Presentation.create({slideSize: {width: 1280, height: 720}});
const ink = '#102638', muted = '#4D6373', teal = '#007F79', paper = '#F8FAFA';
function box(slide, text, left, top, width, height, size, color = ink, bold = false) {
  const shape = slide.shapes.add({geometry: 'textbox', position: {left, top, width, height}, fill: 'none', line: {style: 'solid', fill: 'none', width: 0}});
  shape.text = text;
  shape.text.style = {fontFamily: 'Aptos', fontSize: `${size}pt`, color, bold};
  return shape;
}
function body(title, left, right, notes = '') {
  const slide = deck.slides.add();
  slide.background.fill = paper;
  box(slide, title, 70, 44, 1130, 82, 30, ink, true);
  slide.shapes.add({geometry: 'rect', position: {left: 70, top: 132, width: 75, height: 5}, fill: teal, line: {style: 'solid', fill: 'none', width: 0}});
  box(slide, left, 80, 185, 525, 430, 20);
  box(slide, right, 685, 185, 510, 430, 20);
  box(slide, 'VP8 regression-test selection', 80, 667, 900, 24, 10, muted);
  slide.speakerNotes.text = notes;
  return slide;
}
const cover = deck.slides.add();
cover.background.fill = ink;
box(cover, 'Search-based VP8\nregression testing', 85, 150, 1100, 190, 39, '#FFFFFF', true);
box(cover, 'Multi-objective test suite selection', 87, 380, 1000, 75, 22, '#B8D7D6');
box(cover, 'Nishanth Patri  |  Bharath Kamma', 87, 570, 1000, 50, 16, '#FFFFFF');
body('Regression testing across VP8 releases', 'Encoder options interact in thousands of configurations\n\nFull regression testing can be costly', '41,040 measurements\n2,736 configurations\n15 revisions', 'Source: Kaltenecker et al., https://doi.org/10.1007/s10664-023-10338-3. Measured workload is the Sintel 480p trailer.');
body('A test suite is a searchable bit vector', 'One bit per eligible configuration\n\n1 includes a configuration\n0 omits it\n\nEmpty suites are excluded', 'Match configurations across adjacent releases\n\nExclude documented execution mismatches in later revisions', 'The number of eligible configurations is 2,736 before exclusions and 2,256 when the later release is v1.4.0 or newer.');
body('Three objectives describe the tradeoff', 'Maximize recall\nR(S) = detected / known regressions\n\nMaximize coverage\nQ(S) = covered / observed pairs', 'Minimize test cost\nT(S) = sum of test runtimes\n\nThreshold 5%\nSensitivity at 2% and 10%', 'For suite S, R(S) = sum(x_i r_i) / sum(r_i), where r_i = 1 if the relative measured runtime increase exceeds the threshold. Q(S) = |P(S)| / |P(C)|. T(S) = sum(x_i t_new(i)). Recall uses measured future-release outcomes and is therefore a retrospective oracle. Four release pairs have undefined recall at the 5% threshold.');
body('NSGA-II explores a Pareto landscape', 'Tournament selection by rank and crowding\n\nUniform crossover combines suites\n\nBit-flip mutation explores neighbors', 'More tests can improve recall and coverage while increasing cost\n\nOverlapping coverage creates plateaus and competing tradeoffs', 'Source: Deb et al., https://doi.org/10.1109/4235.996017.');
body('Initialization and review add two interventions', 'GPT-5.6 Luna suggests candidate suites\n\nValidate and save prompts and responses\n\nOther slots start randomly', 'Halfway through the search, review tradeoffs and set a cost target and priorities\n\nPreference guides selection within a Pareto rank', 'The 30 seeded runs per pair reuse one LLM response. The automated preference profile is a proxy, not a human study.');
body('Equal-budget comparison', 'Random search\nCoverage-greedy selection\nStandard NSGA-II\nLLM-seeded NSGA-II\nPreference-guided seeded NSGA-II', '14 adjacent release pairs\n30 random seeds per stochastic method\n120 objective evaluations\n\nMann–Whitney U, A12, hypervolume, IGD', 'Greedy is deterministic and runs once. With budget 120, it exhausts its budget during the first candidate scan; interpret that baseline cautiously.');
const summary = JSON.parse(await fs.readFile(`${root}/results/slide_findings.json`, 'utf8'));
async function chartSlide(title, file, right, notes) {
  const slide = deck.slides.add();
  slide.background.fill = paper;
  box(slide, title, 70, 44, 1130, 82, 30, ink, true);
  slide.shapes.add({geometry: 'rect', position: {left: 70, top: 132, width: 75, height: 5}, fill: teal, line: {style: 'solid', fill: 'none', width: 0}});
  const bytes = await fs.readFile(file);
  const blob = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  slide.images.add({blob, contentType: 'image/png', alt: title, fit: 'contain', position: {left: 45, top: 150, width: 820, height: 470}});
  box(slide, right, 900, 176, 300, 400, 17);
  box(slide, 'VP8 regression-test selection', 80, 667, 900, 24, 10, muted);
  slide.speakerNotes.text = notes;
}
await chartSlide('Convergence on a VP8 release pair', `${root}/results/combined_analysis/convergence_v0.9.1__v0.9.2_0.05.png`, summary.convergence, summary.convergence_notes);
await chartSlide('Final search comparison', `${root}/results/combined_analysis/comparison_v0.9.1__v0.9.2_0.05.png`, summary.comparison, summary.comparison_notes);
body('Live search and questions', 'Load a real adjacent release pair\n\nRun the search and inspect progress\n\nReview suites and enter a cost target', 'Questions\n\nEncoding and objectives\nOperators and evaluation budget\nResults, limits and future work', 'Recall in the demonstration is retrospectively computed and would be unavailable for a future release before testing.');
await fs.mkdir(`${root}/report/presentation_render`, {recursive: true});
for (let i = 0; i < deck.slides.items.length; i++) {
  const blob = await deck.export({slide: deck.slides.items[i], format: 'png', scale: 1});
  await fs.writeFile(`${root}/report/presentation_render/slide-${String(i + 1).padStart(2, '0')}.png`, new Uint8Array(await blob.arrayBuffer()));
}
await (await PresentationFile.exportPptx(deck)).save(`${root}/report/VP8_Project_Presentation.pptx`);
