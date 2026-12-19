// Run: node --test kit/worker/test/activate.test.mjs
// Node 22.13 or later: node:sqlite needs no flag from that version on.
// The real SQL of the service runs here. An in-memory SQLite loads
// schema.sql and a shim gives it the shape of a D1 binding.

import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import { test } from 'node:test';

import { activate } from '../src/activate.js';
import worker from '../src/index.js';

const SCHEMA = readFileSync(new URL('../schema.sql', import.meta.url), 'utf8');
const URL_ACTIVATE = 'https://kit.acme.example/activate';

// Fixtures follow the formats of the contract and belong to no kit.
const KIT_A = 'a'.repeat(32);
const KIT_B = 'b'.repeat(32);
const KEY_A = '0a'.repeat(32);
const KEY_B = '0b'.repeat(32);
const CODE_1 = 'ABCDE-FGHJK-LMNPQ-RSTUV';
const CODE_2 = 'WXYZ2-34567-89ABC-DEFGH';
const T0 = 1_700_000_000_000;

const plain = (code) => code.replaceAll('-', '');
// node:crypto computes the fixture hashes, so a wrong digest in the
// service cannot agree with its own test.
const sha256 = (text) => createHash('sha256').update(text).digest('hex');

// The shape of D1's prepare().bind().first() / .run() / .all() over
// node:sqlite. Every statement waits one turn of the event loop before
// it runs, so pending requests interleave statement by statement. A
// read-then-write lock fails under this shim (the last test shows it).
function d1Shim(sqlite, { failOn } = {}) {
  const rows = async (sql, params) => {
    await new Promise((resolve) => setImmediate(resolve));
    if (failOn?.test(sql)) throw new Error('D1_ERROR: the shim refuses this statement');
    return sqlite.prepare(sql).all(...params).map((row) => ({ ...row }));
  };
  const statement = (sql, params) => ({
    bind: (...values) => statement(sql, values),
    first: async () => (await rows(sql, params))[0] ?? null,
    all: async () => ({ success: true, results: await rows(sql, params) }),
    run: async () => ({ success: true, results: await rows(sql, params) }),
  });
  return { prepare: (sql) => statement(sql, []) };
}

function service(options) {
  const sqlite = new DatabaseSync(':memory:');
  sqlite.exec(SCHEMA);
  const select = (sql, ...params) => sqlite.prepare(sql).all(...params).map((row) => ({ ...row }));
  return {
    db: d1Shim(sqlite, options),
    select,
    addKit: (id, key) =>
      sqlite.prepare('INSERT INTO kits (id, key, label, created_at) VALUES (?, ?, ?, ?)').run(id, key, 'acme', T0),
    addCode: (code, kit) =>
      sqlite.prepare('INSERT INTO codes (code_hash, kit, created_at) VALUES (?, ?, ?)').run(sha256(plain(code)), kit, T0),
    dump: () => JSON.stringify(['kits', 'codes', 'installs'].map((table) => select(`SELECT * FROM ${table}`))),
  };
}

const ok = (key, how) => ({ status: 200, body: { ok: true, key, how } });
const refused = (status, error) => ({ status, body: { ok: false, error } });

function post(body, headers = {}) {
  return new Request(URL_ACTIVATE, { method: 'POST', headers: { 'content-type': 'application/json', ...headers }, body });
}

// ---- activate(): every row of the contract table ----

test('a kit nobody installed gives its key once, free', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  const answer = await activate(s.db, { kit: KIT_A }, T0 + 1);
  assert.deepEqual(answer, ok(KEY_A, 'free'));
  assert.match(answer.body.key, /^[0-9a-f]{64}$/);
  assert.deepEqual(s.select('SELECT free_used_at FROM kits WHERE id = ?', KIT_A), [{ free_used_at: T0 + 1 }]);
});

test('an installed kit gives its key for a valid unused code', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  s.addCode(CODE_1, KIT_A);
  await activate(s.db, { kit: KIT_A }, T0 + 1);
  assert.deepEqual(await activate(s.db, { kit: KIT_A, code: CODE_1 }, T0 + 2), ok(KEY_A, 'code'));
  assert.deepEqual(s.select('SELECT used_at FROM codes'), [{ used_at: T0 + 2 }]);
});

test('an installed kit refuses a request without a code', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  await activate(s.db, { kit: KIT_A }, T0 + 1);
  assert.deepEqual(await activate(s.db, { kit: KIT_A }, T0 + 2), refused(403, 'code_required'));
  assert.deepEqual(s.select('SELECT free_used_at FROM kits'), [{ free_used_at: T0 + 1 }]);
});

test('an installed kit refuses a wrong code', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  s.addCode(CODE_1, KIT_A);
  await activate(s.db, { kit: KIT_A }, T0 + 1);
  for (const code of [CODE_2, 'nope', '']) {
    assert.deepEqual(await activate(s.db, { kit: KIT_A, code }, T0 + 2), refused(403, 'bad_code'));
  }
  assert.deepEqual(s.select('SELECT used_at FROM codes'), [{ used_at: null }]);
});

test('a code opens the lock once', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  s.addCode(CODE_1, KIT_A);
  await activate(s.db, { kit: KIT_A }, T0 + 1);
  assert.deepEqual(await activate(s.db, { kit: KIT_A, code: CODE_1 }, T0 + 2), ok(KEY_A, 'code'));
  assert.deepEqual(await activate(s.db, { kit: KIT_A, code: CODE_1 }, T0 + 3), refused(403, 'bad_code'));
  assert.deepEqual(s.select('SELECT used_at FROM codes'), [{ used_at: T0 + 2 }]);
});

test('a code for one kit opens no other kit and stays unused', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  s.addKit(KIT_B, KEY_B);
  s.addCode(CODE_1, KIT_A);
  await activate(s.db, { kit: KIT_A }, T0 + 1);
  await activate(s.db, { kit: KIT_B }, T0 + 1);
  assert.deepEqual(await activate(s.db, { kit: KIT_B, code: CODE_1 }, T0 + 2), refused(403, 'bad_code'));
  assert.deepEqual(await activate(s.db, { kit: KIT_A, code: CODE_1 }, T0 + 3), ok(KEY_A, 'code'));
});

test('an unknown kit answers 404, with or without a code', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  s.addCode(CODE_1, KIT_A);
  assert.deepEqual(await activate(s.db, { kit: KIT_B }, T0 + 1), refused(404, 'unknown_kit'));
  assert.deepEqual(await activate(s.db, { kit: KIT_B, code: CODE_1 }, T0 + 1), refused(404, 'unknown_kit'));
  assert.deepEqual(await activate(s.db, { kit: '' }, T0 + 1), refused(404, 'unknown_kit'));
  assert.deepEqual(s.select('SELECT used_at FROM codes'), [{ used_at: null }]);
});

test('a malformed body answers 400 and uses nothing', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  const bodies = [
    null, undefined, 'text', 42, [], {}, { kit: 7 }, { kit: null }, { kit: [KIT_A] },
    { kit: KIT_A, code: 7 }, { kit: KIT_A, code: null }, { kit: KIT_A, code: [CODE_1] },
  ];
  for (const body of bodies) {
    assert.deepEqual(await activate(s.db, body, T0 + 1), refused(400, 'bad_request'), JSON.stringify(body));
  }
  assert.deepEqual(s.select('SELECT free_used_at FROM kits'), [{ free_used_at: null }]);
  assert.deepEqual(s.select('SELECT * FROM installs'), []);
});

// ---- activate(): the rules under the table ----

test('a code sent with a kit nobody installed stays unused', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  s.addCode(CODE_1, KIT_A);
  assert.deepEqual(await activate(s.db, { kit: KIT_A, code: CODE_1 }, T0 + 1), ok(KEY_A, 'free'));
  assert.deepEqual(s.select('SELECT used_at FROM codes'), [{ used_at: null }]);
  assert.deepEqual(await activate(s.db, { kit: KIT_A, code: CODE_1 }, T0 + 2), ok(KEY_A, 'code'));
});

test('a code passes with dashes, spaces and lower case', async () => {
  const typed = [
    CODE_1,
    plain(CODE_1),
    CODE_1.toLowerCase(),
    `  ${CODE_1.replaceAll('-', ' ')}  `,
    `${plain(CODE_1).toLowerCase().replace(/(.{4})/g, '$1 - ')}\r\n`,
  ];
  for (const code of typed) {
    const s = service();
    s.addKit(KIT_A, KEY_A);
    s.addCode(CODE_1, KIT_A);
    await activate(s.db, { kit: KIT_A }, T0 + 1);
    assert.deepEqual(await activate(s.db, { kit: KIT_A, code }, T0 + 2), ok(KEY_A, 'code'), JSON.stringify(code));
  }
});

// Promise.all over the shim interleaves the 20 requests on one thread.
// Real concurrency is D1's guarantee: it runs the single guarded
// statement of each request one at a time.
test('20 free activations at once yield one key', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  const answers = await Promise.all(Array.from({ length: 20 }, () => activate(s.db, { kit: KIT_A }, T0 + 1)));
  assert.deepEqual(answers.filter((answer) => answer.status === 200), [ok(KEY_A, 'free')]);
  assert.equal(answers.filter((answer) => answer.status === 403 && answer.body.error === 'code_required').length, 19);
  assert.equal(s.select('SELECT * FROM installs').length, 1);
});

test('20 uses of one code at once yield one key', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  s.addCode(CODE_1, KIT_A);
  await activate(s.db, { kit: KIT_A }, T0 + 1);
  const answers = await Promise.all(
    Array.from({ length: 20 }, () => activate(s.db, { kit: KIT_A, code: CODE_1 }, T0 + 2)),
  );
  assert.deepEqual(answers.filter((answer) => answer.status === 200), [ok(KEY_A, 'code')]);
  assert.equal(answers.filter((answer) => answer.status === 403 && answer.body.error === 'bad_code').length, 19);
  assert.equal(s.select('SELECT * FROM installs').length, 2);
});

test('each success appends one row to installs, a refusal none', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  s.addKit(KIT_B, KEY_B);
  s.addCode(CODE_1, KIT_A);
  await activate(s.db, { kit: KIT_A }, T0 + 1);
  await activate(s.db, { kit: KIT_A }, T0 + 2);
  await activate(s.db, { kit: KIT_A, code: CODE_2 }, T0 + 3);
  await activate(s.db, { kit: KIT_A, code: CODE_1 }, T0 + 4);
  await activate(s.db, { kit: KIT_B }, T0 + 5);
  await activate(s.db, { kit: 'c'.repeat(32) }, T0 + 6);
  assert.deepEqual(s.select('SELECT kit, at, how FROM installs ORDER BY id'), [
    { kit: KIT_A, at: T0 + 1, how: 'free' },
    { kit: KIT_A, at: T0 + 4, how: 'code' },
    { kit: KIT_B, at: T0 + 5, how: 'free' },
  ]);
});

test('the service compares hashes and stores no code', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  s.addCode(CODE_2, KIT_A);
  // A row that holds a code in clear opens nothing: the service hashes
  // what it receives before it looks.
  s.select('INSERT INTO codes (code_hash, kit, created_at) VALUES (?, ?, ?)', plain(CODE_1), KIT_A, T0);
  await activate(s.db, { kit: KIT_A }, T0 + 1);
  assert.deepEqual(await activate(s.db, { kit: KIT_A, code: CODE_1 }, T0 + 2), refused(403, 'bad_code'));
  assert.deepEqual(await activate(s.db, { kit: KIT_A, code: CODE_2 }, T0 + 3), ok(KEY_A, 'code'));
  const [used] = s.select('SELECT code_hash FROM codes WHERE used_at IS NOT NULL');
  assert.match(used.code_hash, /^[0-9a-f]{64}$/);
  assert.equal(used.code_hash, sha256(plain(CODE_2)));
  assert.ok(!s.dump().includes(plain(CODE_2)));
  assert.ok(!s.dump().includes(CODE_2));
});

test('a failed write to installs still hands over the key', async (t) => {
  const logged = t.mock.method(console, 'error', () => {});
  const s = service({ failOn: /INSERT INTO installs/ });
  s.addKit(KIT_A, KEY_A);
  s.addCode(CODE_1, KIT_A);
  assert.deepEqual(await activate(s.db, { kit: KIT_A }, T0 + 1), ok(KEY_A, 'free'));
  assert.deepEqual(await activate(s.db, { kit: KIT_A, code: CODE_1 }, T0 + 2), ok(KEY_A, 'code'));
  assert.equal(logged.mock.callCount(), 2);
  const lines = JSON.stringify(logged.mock.calls.map((call) => call.arguments));
  assert.ok(!lines.includes(KEY_A) && !lines.includes(plain(CODE_1)) && !lines.includes(CODE_1));
});

// ---- index.js fetch() ----

test('fetch: POST /activate runs the protocol and forbids caching', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  s.addCode(CODE_1, KIT_A);
  const env = { DB: s.db };

  const first = await worker.fetch(post(JSON.stringify({ kit: KIT_A })), env);
  assert.equal(first.status, 200);
  assert.equal(first.headers.get('cache-control'), 'no-store');
  assert.equal(first.headers.get('content-type'), 'application/json');
  assert.deepEqual(await first.json(), { ok: true, key: KEY_A, how: 'free' });

  const second = await worker.fetch(post(JSON.stringify({ kit: KIT_A })), env);
  assert.equal(second.status, 403);
  assert.equal(second.headers.get('cache-control'), 'no-store');
  assert.deepEqual(await second.json(), { ok: false, error: 'code_required' });

  const third = await worker.fetch(post(JSON.stringify({ kit: KIT_A, code: CODE_1 })), env);
  assert.equal(third.status, 200);
  assert.equal(third.headers.get('cache-control'), 'no-store');
  assert.deepEqual(await third.json(), { ok: true, key: KEY_A, how: 'code' });

  const fourth = await worker.fetch(post(JSON.stringify({ kit: KIT_B })), env);
  assert.equal(fourth.status, 404);
  assert.deepEqual(await fourth.json(), { ok: false, error: 'unknown_kit' });
});

test('fetch: a method other than POST answers 405', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  for (const method of ['GET', 'HEAD', 'PUT', 'DELETE', 'OPTIONS']) {
    const response = await worker.fetch(new Request(URL_ACTIVATE, { method }), { DB: s.db });
    assert.equal(response.status, 405, method);
    assert.equal(response.headers.get('allow'), 'POST');
    assert.equal(response.headers.get('cache-control'), 'no-store');
    if (method !== 'HEAD') {
      assert.deepEqual(await response.json(), { ok: false, error: 'method_not_allowed' });
    }
  }
  assert.deepEqual(s.select('SELECT free_used_at FROM kits'), [{ free_used_at: null }]);
});

test('fetch: a path other than /activate answers 404', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  const body = JSON.stringify({ kit: KIT_A });
  for (const path of ['/', '/activate/', '/activate/x', '/Activate', '/kits']) {
    for (const init of [{ method: 'GET' }, { method: 'POST', body }]) {
      const response = await worker.fetch(new Request(new URL(path, URL_ACTIVATE), init), { DB: s.db });
      assert.equal(response.status, 404, `${init.method} ${path}`);
      assert.deepEqual(await response.json(), { ok: false, error: 'not_found' });
    }
  }
  assert.deepEqual(s.select('SELECT free_used_at FROM kits'), [{ free_used_at: null }]);
});

test('fetch: a body that is no JSON object with a kit answers 400', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  const bodies = ['', 'not json', '{"kit": ', 'null', '[]', '"text"', '{}', '{"kit": 7}', `{"kit": "${KIT_A}", "code": 7}`];
  for (const body of [...bodies, new Uint8Array([0x7b, 0xff, 0x7d])]) {
    const response = await worker.fetch(post(body), { DB: s.db });
    assert.equal(response.status, 400, String(body));
    assert.equal(response.headers.get('cache-control'), 'no-store');
    assert.deepEqual(await response.json(), { ok: false, error: 'bad_request' });
  }
  const empty = await worker.fetch(new Request(URL_ACTIVATE, { method: 'POST' }), { DB: s.db });
  assert.equal(empty.status, 400);
  assert.deepEqual(s.select('SELECT free_used_at FROM kits'), [{ free_used_at: null }]);
});

test('fetch: a body over 4 KB answers 400 and uses nothing', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  const env = { DB: s.db };
  const json = JSON.stringify({ kit: KIT_A });
  const padded = (size) => json + ' '.repeat(size - json.length);

  // Valid JSON, so the size alone refuses it.
  const over = await worker.fetch(post(padded(4097)), env);
  assert.equal(over.status, 400);
  assert.deepEqual(await over.json(), { ok: false, error: 'bad_request' });

  // No length header: the Worker counts the chunks.
  const chunks = [json, ' '.repeat(3000), ' '.repeat(3000)].map((chunk) => new TextEncoder().encode(chunk));
  const stream = new ReadableStream({
    pull(controller) {
      const chunk = chunks.shift();
      if (chunk) controller.enqueue(chunk);
      else controller.close();
    },
  });
  const streamed = await worker.fetch(new Request(URL_ACTIVATE, { method: 'POST', body: stream, duplex: 'half' }), env);
  assert.equal(streamed.status, 400);

  // A declared length over the cap refuses a small body unread.
  const declared = await worker.fetch(post(json, { 'content-length': '5000' }), env);
  assert.equal(declared.status, 400);

  assert.deepEqual(s.select('SELECT free_used_at FROM kits'), [{ free_used_at: null }]);

  const atLimit = await worker.fetch(post(padded(4096)), env);
  assert.equal(atLimit.status, 200);
});

test('fetch: a database failure answers 500 and logs no key and no code', async (t) => {
  const logged = t.mock.method(console, 'error', () => {});
  const s = service({ failOn: /UPDATE kits/ });
  s.addKit(KIT_A, KEY_A);
  const response = await worker.fetch(post(JSON.stringify({ kit: KIT_A, code: CODE_1 })), { DB: s.db });
  assert.equal(response.status, 500);
  assert.equal(response.headers.get('cache-control'), 'no-store');
  assert.deepEqual(await response.json(), { ok: false, error: 'server_error' });
  assert.equal(logged.mock.callCount(), 1);
  const lines = JSON.stringify(logged.mock.calls.map((call) => call.arguments));
  assert.match(lines, /the shim refuses this statement/);
  assert.ok(!lines.includes(KEY_A) && !lines.includes(CODE_1) && !lines.includes(plain(CODE_1)));
});

test('fetch: the service stores no IP address and no user agent', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  const headers = { 'cf-connecting-ip': '203.0.113.7', 'x-forwarded-for': '203.0.113.7', 'user-agent': 'acme-installer/1' };
  const response = await worker.fetch(post(JSON.stringify({ kit: KIT_A }), headers), { DB: s.db });
  assert.equal(response.status, 200);
  assert.ok(!s.dump().includes('203.0.113.7') && !s.dump().includes('acme-installer'));
});

// ---- the shim itself ----

// A lock that reads and then writes lets every pending request through
// under this shim. So the one key out of 20 in the tests above comes
// from the guarded statement.
test('the shim interleaves: a read-then-write lock gives 20 keys', async () => {
  const s = service();
  s.addKit(KIT_A, KEY_A);
  const naive = async () => {
    const kit = await s.db.prepare('SELECT key, free_used_at FROM kits WHERE id = ?1').bind(KIT_A).first();
    if (kit.free_used_at !== null) return null;
    await s.db.prepare('UPDATE kits SET free_used_at = ?1 WHERE id = ?2').bind(T0 + 1, KIT_A).run();
    return kit.key;
  };
  const keys = await Promise.all(Array.from({ length: 20 }, naive));
  assert.equal(keys.filter(Boolean).length, 20);
});
