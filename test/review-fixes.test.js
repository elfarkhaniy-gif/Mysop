import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { writeFileSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Store } from '../src/store.js';
import { createApp } from '../src/server.js';
import { loadEnv } from '../src/config.js';

let upstream, store, open, keyed, openBase, keyedBase;

before(async () => {
  upstream = createServer(async (req, res) => {
    for await (const _ of req);
    if (req.url.startsWith('/busy')) {
      res.writeHead(429, { 'retry-after': '120', 'content-type': 'application/json' });
      return res.end('{"error":"slow down"}');
    }
    if (req.url.startsWith('/stall')) {
      // Headers arrive at once, then the JSON body never finishes.
      res.writeHead(200, { 'content-type': 'application/json' });
      return res.write('{"choices":');
    }
    res.writeHead(200, { 'content-type': 'application/json' });
    res.end('{"choices":[{"message":{"content":"ok"}}],"usage":{"total_tokens":3}}');
  });
  await new Promise((r) => upstream.listen(0, '127.0.0.1', r));
  const u = `http://127.0.0.1:${upstream.address().port}`;

  store = new Store({ file: null, masterKey: 'test-master-key-123' });
  store.setProvider('busy', { baseUrl: `${u}/busy`, models: [{ id: 'b', type: 'chat', tier: 9, limits: { tpm: 100000 } }] });
  store.setProvider('ok', { baseUrl: `${u}/ok`, models: [{ id: 'o', type: 'chat', tier: 1 }] });
  store.setProvider('stall', { baseUrl: `${u}/stall`, models: [{ id: 's', type: 'chat', tier: 1 }] });
  for (const p of ['busy', 'ok', 'stall']) store.addKey({ provider: p, apiKey: `sk-${p}-secret` });

  open = createApp({ store, adminToken: 'adm', timeoutMs: 150, log: {} });
  keyed = createApp({ store, clientKeys: ['sk-client'], log: {} });
  for (const a of [open, keyed]) await new Promise((r) => a.server.listen(0, '127.0.0.1', r));
  openBase = `http://127.0.0.1:${open.server.address().port}`;
  keyedBase = `http://127.0.0.1:${keyed.server.address().port}`;
});

after(() => { open.server.close(); keyed.server.close(); upstream.closeAllConnections(); upstream.close(); });

const chat = (base, model, headers = {}) => fetch(`${base}/v1/chat/completions`, {
  method: 'POST', headers: { 'content-type': 'application/json', ...headers },
  body: JSON.stringify({ model, max_tokens: 4000, messages: [{ role: 'user', content: 'hi' }] }),
});

test('open /v1 refuses requests from other websites but not from localhost or curl', async () => {
  assert.equal((await chat(openBase, 'ok/o', { origin: 'https://evil.example' })).status, 403);
  assert.equal((await chat(openBase, 'ok/o', { origin: 'null' })).status, 403);
  assert.equal((await chat(openBase, 'ok/o', { origin: 'http://localhost:3000' })).status, 200);
  assert.equal((await chat(openBase, 'ok/o')).status, 200);
});

test('with client keys, a cross-origin request that carries a key still works', async () => {
  const r = await chat(keyedBase, 'ok/o', { origin: 'https://my-app.example', authorization: 'bearer sk-client' });
  assert.equal(r.status, 200); // also checks that "bearer" is case-insensitive
});

test('a request a provider refused does not count tokens against its key', async () => {
  const r = await chat(openBase, 'busy/b');
  assert.equal(r.status, 429);
  const keyId = store.keysFor('busy')[0].id;
  assert.deepEqual(open.usage.window(keyId, 'b', 60_000), { requests: 1, tokens: 0 });
});

test('admin routes answer 400, not 500, to a body that is not a JSON object', async () => {
  const adm = { authorization: 'Bearer adm' };
  assert.equal((await fetch(`${openBase}/admin/keys`, { method: 'POST', headers: adm, body: 'null' })).status, 400);
  const id = store.listKeys()[0].id;
  assert.equal((await fetch(`${openBase}/admin/keys/${id}`, { method: 'PATCH', headers: adm, body: '3' })).status, 400);
});

test('names inherited from Object.prototype are not providers', async () => {
  const adm = { authorization: 'Bearer adm' };
  const r = await fetch(`${openBase}/admin/keys`, { method: 'POST', headers: adm, body: '{"provider":"constructor","key":"k"}' });
  assert.equal(r.status, 400);
  const p = await fetch(`${openBase}/admin/providers/__proto__`, { method: 'PUT', headers: adm, body: '{"baseUrl":"http://x"}' });
  assert.equal(p.status, 400);
});

test('a non-streamed response whose body stalls times out with 504', async () => {
  const r = await chat(openBase, 'stall/s');
  assert.equal(r.status, 504);
});

test('.env values lose surrounding spaces', () => {
  const dir = mkdtempSync(join(tmpdir(), 'freellm-'));
  const file = join(dir, '.env');
  writeFileSync(file, 'FREELLM_TEST_TRIM=abc   \nFREELLM_TEST_QUOTED= "x y" \n');
  loadEnv(file);
  assert.equal(process.env.FREELLM_TEST_TRIM, 'abc');
  assert.equal(process.env.FREELLM_TEST_QUOTED, 'x y');
});
