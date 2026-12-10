import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';

const plugin=new URL('../plugins/diffliquidtwin/',import.meta.url);
const manifest=JSON.parse(readFileSync(new URL('.codex-plugin/plugin.json',plugin),'utf8'));
const listing=manifest.interface;

test('Codex plugin listing contains valid starter prompts and packaged presentation assets',()=>{
  assert.ok(Array.isArray(listing.defaultPrompt));
  assert.ok(listing.defaultPrompt.length>0&&listing.defaultPrompt.length<=3);
  for(const prompt of listing.defaultPrompt){
    assert.equal(typeof prompt,'string');assert.ok(prompt.trim());
    assert.ok(!/[\r\n]/.test(prompt));assert.ok([...prompt].length<=128);
  }
  for(const field of ['logo','logoDark','composerIcon','composerIconDark']){
    const asset=listing[field];assert.ok(asset.startsWith('./assets/'));
    assert.ok(existsSync(new URL(asset,plugin)));
  }
});

test('the packaged skill links to its exploded-view reference section',()=>{
  const skill=new URL('diffliquidtwin/SKILL.md',new URL(manifest.skills,plugin));
  const match=readFileSync(skill,'utf8').match(/\[Exploded view routing and readback\]\(([^)]+)\)/);
  assert.ok(match,'missing link to the exploded-view reference');
  const reference=new URL(match[1],skill);
  assert.equal(reference.pathname,new URL('references/advanced.md',skill).pathname);
  const headings=[...readFileSync(reference,'utf8').matchAll(/^#{1,6} (.+)$/gm)];
  assert.ok(headings.some(([,heading])=>`#${heading.toLowerCase().replaceAll(' ','-')}`===reference.hash),
    `missing section ${reference.hash} in ${reference.pathname}`);
});

test('remote MCP configuration leaves OAuth client discovery to the host',()=>{
  const {mcpServers}=JSON.parse(readFileSync(new URL('.mcp.json',plugin),'utf8'));
  const server=mcpServers.diffliquidtwin;
  assert.equal(server.type,'http');
  assert.equal(new URL(server.url).protocol,'https:');
  assert.deepEqual(Object.keys(server).sort(),['type','url']);
  assert.equal(manifest.mcpServers,'./.mcp.json');
});
