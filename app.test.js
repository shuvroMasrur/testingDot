'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { once } = require('node:events');
const { createApp, requestDecision, recommendation, MODEL } = require('./app');

const origin = 'https://hros.flyntox.com';
const access = 'fake-local-test-password';
const env = { GEMINI_API_KEY: 'fake-key', HROS_DEMO_PASSWORD: access };
async function server(t, opts) {
  const s = createApp(opts).listen(0, '127.0.0.1');
  await once(s, 'listening');
  t.after(() => { s.closeAllConnections(); s.close(); });
  return 'http://127.0.0.1:' + s.address().port;
}
function post(base, form, requestOrigin = origin) {
  return fetch(base, { method: 'POST', body: new URLSearchParams(form), headers: { Origin: requestOrigin } });
}

test('offline example is labeled and live mode fails closed without settings', async t => {
  const base = await server(t, { env: {} });
  const r = await fetch(base + '/?example=support');
  assert.equal(r.status, 200);
  assert.equal(r.headers.get('cache-control'), 'no-store');
  const output = await r.text();
  assert.match(output, /Offline example, not a model result/);
  assert.match(output, /<h2>Support<\/h2>/);
  assert.equal((await post(base, { example: 'demo', access })).status, 503);
});

test('rejects wrong password, foreign origin, and non-sample input', async t => {
  const base = await server(t, { env, decide: () => assert.fail('model must not run') });
  assert.equal((await post(base, { example: 'demo', access: 'bad' })).status, 403);
  assert.equal((await post(base, { example: 'demo', access }, 'https://other.invalid')).status, 403);
  assert.equal((await post(base, { example: 'free-form', access })).status, 400);
});

test('authorized fixture-only request returns a labeled live result using mock Gemini', async t => {
  const base = await server(t, { env, decide: async (input, key) => {
    assert.match(input, /receipt printer/);
    assert.equal(key, 'fake-key');
    return { queue: 'support', confidence: 0.94 };
  } });
  const r = await post(base, { example: 'support', access });
  assert.equal(r.status, 200);
  const output = await r.text();
  assert.match(output, /Live Gemini result/);
  assert.match(output, /94%/);
  assert.doesNotMatch(output, /fake-key|fake-local-test-password/);
  assert.equal((await post(base, { example: 'support', access })).status, 429);
});

test('sends the verified Decisions choice schema and handles uncertainty', async () => {
  const ai = { decisions: { create: async request => {
    assert.equal(request.model, MODEL);
    assert.equal(request.input, 'Sample');
    assert.equal(request.questions.queue.type, 'choice');
    assert.ok(request.questions.queue.criteria.manual_review);
    return { answers: { queue: { choice: 'support', confidence: 0.62 } } };
  } } };
  assert.equal((await requestDecision(ai, 'Sample')).queue, 'manual_review');
  assert.equal(recommendation('unknown', 0.99).queue, 'manual_review');
  assert.equal(recommendation('support', NaN).queue, 'manual_review');
});

test('upstream error does not pretend to be a model answer or a fixture', async t => {
  const base = await server(t, { env, decide: async () => { throw Error('fake-key'); } });
  const r = await post(base, { example: 'demo', access });
  assert.equal(r.status, 502);
  const output = await r.text();
  assert.match(output, /did not complete/);
  assert.doesNotMatch(output, /fake-key|Live Gemini result|Offline example, not a model result/);
});

test('Passenger startup loads the module and listens', () => {
  const { execFileSync } = require('node:child_process');
  execFileSync(process.execPath, ['-e', [
    'const { Server } = require("node:http");',
    'let invoked = false;',
    'Server.prototype.listen = function () { invoked = true; return this; };',
    'global.PhusionPassenger = {};',
    'require("./start.js");',
    'if (!invoked) process.exit(1);',
  ].join(' ')], { cwd: __dirname, timeout: 3000 });
});
