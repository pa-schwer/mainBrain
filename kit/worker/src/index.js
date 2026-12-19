// The Worker in front of activate(): one route, POST /activate.
// It reads the method, the path and the JSON body, and nothing else of
// the request, so the service stores no IP address and no user agent.

import { activate } from './activate.js';

// A request holds a kit id and a code, under 100 bytes. The cap keeps a
// large upload out of memory.
const MAX_BODY_BYTES = 4096;

const BAD_BODY = Symbol('bad body');

// An answer can hold a key: no cache may keep it.
function json(status, body, headers = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json', 'cache-control': 'no-store', ...headers },
  });
}

const refuse = (status, error, headers) => json(status, { ok: false, error }, headers);

// Parse failures stop here and reach no log: the engine's JSON error
// message quotes the body, and the body can hold a code.
async function readJson(request) {
  if (Number(request.headers.get('content-length')) > MAX_BODY_BYTES || !request.body) {
    return BAD_BODY;
  }
  // The length header can be absent or false, so the reader counts.
  const reader = request.body.getReader();
  const bytes = new Uint8Array(MAX_BODY_BYTES);
  let size = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    if (size + value.byteLength > MAX_BODY_BYTES) {
      await reader.cancel();
      return BAD_BODY;
    }
    bytes.set(value, size);
    size += value.byteLength;
  }
  try {
    return JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes.subarray(0, size)));
  } catch {
    return BAD_BODY;
  }
}

export default {
  async fetch(request, env) {
    try {
      if (new URL(request.url).pathname !== '/activate') {
        return refuse(404, 'not_found');
      }
      if (request.method !== 'POST') {
        return refuse(405, 'method_not_allowed', { allow: 'POST' });
      }
      const body = await readJson(request);
      if (body === BAD_BODY) {
        return refuse(400, 'bad_request');
      }
      const result = await activate(env.DB, body, Date.now());
      return json(result.status, result.body);
    } catch (err) {
      // activate() binds a kit id, a time and a hash. No statement binds
      // the key or the code, so a database error message holds neither.
      console.error(JSON.stringify({ event: 'activate_failed', message: String(err?.message ?? err) }));
      return refuse(500, 'server_error');
    }
  },
};
