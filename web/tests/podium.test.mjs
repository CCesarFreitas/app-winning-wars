import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { SourceTextModule, createContext } from 'node:vm';
import { test } from 'node:test';
import ts from 'typescript';

test('PNG usa nomes e pontos arquivados nos dois formatos; bloqueia pendências', async () => {
  const calls = []; const canvases = [];
  const context = createContext({
    Image: class { set src(value) { assert.equal(value, '/assets/podio-temporada-v1.png'); this.onload(); } },
    document: { fonts: { ready: Promise.resolve() }, createElement() {
      const ctx = { fillRect() {}, save() {}, translate() {}, scale() {}, drawImage() {}, restore() {},
        measureText(value) { return { width: value.length * 15 }; }, fillText(value) { calls.push(value); } };
      const canvas = { getContext: () => ctx, toBlob: callback => callback({ type: 'image/png' }) };
      canvases.push(canvas); return canvas;
    } },
  });
  const code = ts.transpileModule(await readFile(new URL('../src/podiumExport.ts', import.meta.url), 'utf8'), {
    compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ESNext },
  }).outputText;
  const module = new SourceTextModule(code, { context }); await module.link(() => {}); await module.evaluate();
  const data = { temporada: '2026-10', nome: 'outubro/2026', bloqueio: '', podio: [
    { nome: 'LuiZ ©', total: 86 }, { nome: 'Willian', total: 85 }, { nome: 'LucasFazek', total: 83 },
  ] };
  await module.namespace.podiumImage(data);
  await module.namespace.podiumImage(data, true);
  assert.deepEqual(canvases.map(c => [c.width, c.height]), [[1080,1350],[1080,1920]]);
  for (const value of ['LuiZ ©','86 PONTOS','85 PONTOS','83 PONTOS','OUTUBRO/2026']) assert.ok(calls.includes(value));
  await assert.rejects(() => module.namespace.podiumImage({ ...data, bloqueio: 'Empate' }));
});
