import { finalizePresentation } from 'file:///C:/Users/Geniu/.codex/plugins/cache/openai-primary-runtime/presentations/26.1205.12249/skills/presentations/container_tools/artifact_tool_utils.mjs';
import path from 'node:path';
const root = process.cwd();
const skill = 'C:/Users/Geniu/.codex/plugins/cache/openai-primary-runtime/presentations/26.1205.12249/skills/presentations';
const python = 'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1205-1369-0_26.1205.1369.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe';
const result = await finalizePresentation({
  workspaceDir: root,
  candidatePath: path.join(root, 'report/VP8_Project_Presentation_Revised_Draft.pptx'),
  finalPath: path.join(root, 'report/VP8_Project_Presentation_Revised_Final.pptx'),
  pythonExecutable: python,
  integrityValidatorPath: path.join(skill, 'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath: path.join(skill, 'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs: ['--expected-slide-size-emu', '12192000,6858000', '--validate-bullet-geometry'],
  explicitTotalSlideCount: 10,
  fontPolicy: {basis: 'design', families: ['Arial']},
  requiredNativeTableOwnerSlides: [],
  verifyArtifactToolImport: true,
  receiptPath: path.join(root, '.presentation-validate/revised-validation.json')
});
console.log(JSON.stringify(result));



