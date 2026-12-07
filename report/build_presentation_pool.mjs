import fs from 'node:fs/promises';
import { Presentation, PresentationFile } from 'file:///C:/Program%20Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1205-1369-0_26.1205.1369.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const root=process.cwd();
const deck=Presentation.create({slideSize:{width:1280,height:720}});
const ink='#102638', muted='#4D6373', teal='#007F79', paper='#F8FAFA';
function box(slide,text,left,top,width,height,size,color=ink,bold=false){
 const shape=slide.shapes.add({geometry:'textbox',position:{left,top,width,height},fill:'none',line:{style:'solid',fill:'none',width:0}});
 shape.text=text; shape.text.style={fontFamily:'Aptos',fontSize:`${size}pt`,color,bold}; return shape;
}
function body(title,left,right,notes=''){
 const s=deck.slides.add();s.background.fill=paper;
 box(s,title,70,44,1130,82,29,ink,true);
 s.shapes.add({geometry:'rect',position:{left:70,top:132,width:75,height:5},fill:teal,line:{style:'solid',fill:'none',width:0}});
 box(s,left,80,175,525,460,19);box(s,right,685,175,510,460,19);
 box(s,'VP8 regression-test selection',80,667,900,24,10,muted);s.speakerNotes.text=notes;return s;
}
async function chart(title,path,right,notes){
 const s=deck.slides.add();s.background.fill=paper;box(s,title,70,44,1130,82,29,ink,true);
 s.shapes.add({geometry:'rect',position:{left:70,top:132,width:75,height:5},fill:teal,line:{style:'solid',fill:'none',width:0}});
 const bytes=await fs.readFile(path); const blob=bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength);
 s.images.add({blob,contentType:'image/png',alt:title,fit:'contain',position:{left:45,top:150,width:820,height:470}});
 box(s,right,900,175,300,430,17);box(s,'VP8 regression-test selection',80,667,900,24,10,muted);s.speakerNotes.text=notes;
}
const cover=deck.slides.add();cover.background.fill=ink;
box(cover,'Search-based VP8\nregression testing',85,150,1100,190,39,'#FFFFFF',true);
box(cover,'Budget, seeding, and prospective evaluation',87,380,1000,75,22,'#B8D7D6');
box(cover,'Nishanth Patri  |  Bharath Kamma',87,570,1000,50,16,'#FFFFFF');
body('The regression-test selection task','VP8 configuration options interact\n\nThousands of configurations make full testing expensive','41,040 measurements\n2,736 configurations\n15 releases\n\nAdjacent releases form the benchmark instances','Source: Kaltenecker et al. https://doi.org/10.1007/s10664-023-10338-3. Exclude 480 misexecuted rtQuality/twoPass rows for each affected release.');
body('Encoding and three objectives','Suite S is a nonempty bit vector\n\nMaximize recall\nR = detected / total regressions\n\nMaximize pair coverage\nQ = covered / valid pairs','Minimize test cost\nT = sum of selected runtimes\n\nA Pareto front captures tradeoffs\n\nRecall is undefined when no regressions exist','Retrospective oracle: R = detected regressions / all eligible regressions; Q = observed pair coverage / valid pair coverage; T = sum of runtimes in selected suite. In prospective work the optimizer uses prior-release estimates, then actual target outcomes are evaluated after suite selection.');
body('Search operators and landscape','Tournament selection uses rank and crowding\n\nUniform crossover combines suites\n\nBit-flip mutation explores neighbors','Overlapping feature pairs create plateaus\n\nMore selected tests increase cost\n\nControl and interactive runs share a midpoint checkpoint','Source for NSGA-II: https://doi.org/10.1109/4235.996017. The previous implementation changed generation boundaries in the interactive arm; the revised implementation uses the same checkpoint in both arms.');
body('Compare seeding on matched inputs','GPT-5.6 Luna uses the previous release transition\n\nNo target runtime outcomes in prompt\n\nThree independent responses per pair','Eight suites per response\n\nControls match candidate pools and suite sizes\n\nRandom selection and greedy pair coverage','Matched-seed ablation: 3 release pairs, 3 model responses each, 10 search seeds for each condition, 400 objective evaluations. Candidate pools use target intersection eligibility and the optimizer uses target fitness, so this is a retrospective ablation. It does not prove model superiority or equivalence.');
body('The revised evaluation plan','Budget study\n120, 600, and 3,000 evaluations\n\nNSGA-II, random and greedy methods','Prospective study\n13 transitions and 20 search seeds\n\nPrior release changes estimate risk\n\nTarget outcomes scored after suite selection','Budget study includes three instances and five stochastic seeds. Exhaustive greedy scans all eligible candidates; sampled greedy searches a bounded subset. Prospective study uses previous-transition changes and previous runtime as estimated cost; GPT is not used in the historical-seeded arm.');
await chart('Larger budgets improve the NSGA-II front',`${root}/results/presentation_revised/budget.png`,'v1.3.0 to v1.4.0\n\nNSGA-II median HV\n0.643 at 120\n0.884 at 600\n0.949 at 3,000\n\nFive runs per stochastic method','Retrospective oracle fitness, 5% threshold. Values are median hypervolume, higher is better. Exhaustive greedy takes 2,256 evaluations for its first full pass; its median HV at 3,000 is 0.043. The sampled greedy curve uses a bounded subset of candidates. Results from budget run_metrics.csv, this pair was held out of original tuning.');
await chart('Matched seeding results vary by response',`${root}/results/presentation_revised/seed_comparison.png`,'v1.3.0 to v1.4.0\nOne model response\n\nMedian HV\nLLM 0.757\nRandom 0.758\nCoverage 0.774\n\nLLM vs random\nA12 = 0.56, p = 0.68\n10 searches per group','Three independent responses for each of three pairs, with 10 search seeds each. Across the 18 within-response comparisons all unadjusted Mann–Whitney p-values exceed 0.10. Small samples and multiple exploratory comparisons limit conclusions. Oracle fitness and target intersection eligibility make the result retrospective.');
body('Full-pool pilot yields mixed recall','Held-out median recall, LLM / NSGA-II\n\nv0.9.5 to v0.9.6: 1.000 / 0.000\nv1.3.0 to v1.4.0: 0.077 / 0.077\nv1.5.0 to v1.6.1: 0.037 / 0.019','API response time: 8.6–32.8 seconds\n\nSearch: about 0.21–0.27 seconds\n\nActual suite costs differ\nNo established speedup','Prospective 3 release pairs, 10 search seeds per method and one GPT-5.6 Luna response per pool/pair. First pair has one regression. Full-pool A12 0.85 and Holm p 0.0576 across 27 comparisons. All methods use full genome after partial initialization. API times exclude one discarded preliminary API call and common preprocessing; cold times are lower bounds. Two full-pool responses needed random repair of 1 and 18 of 208 slots. No general accuracy or time improvement established. Source: results/pool_size_study/comparisons.csv.');
body('Live run and interpretation','Review a release pair and progress\n\nSelect a cost target and priorities\n\nInspect candidate suites','One model response per pair and pool\n\nRetrospective and held-out tests differ\n\nReport API overhead alongside search time','Live review is a demonstration; automated preferences are proxies. The user set an abstract preference prior to viewing candidates. Time and accuracy improvements are not established by the exploratory pool pilot.');
await fs.mkdir(`${root}/report/pool_render`,{recursive:true});
for(let i=0;i<deck.slides.items.length;i++){
 const png=await deck.export({slide:deck.slides.items[i],format:'png',scale:1});
 await fs.writeFile(`${root}/report/pool_render/slide-${String(i+1).padStart(2,'0')}.png`,new Uint8Array(await png.arrayBuffer()));
}
await (await PresentationFile.exportPptx(deck)).save(`${root}/report/VP8_Project_Presentation_Pool_Draft.pptx`);
