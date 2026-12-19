// The lock of a kit: the first installation is free, each later one burns
// a code the founder issued. This module holds the whole decision and
// needs a D1 database plus crypto.subtle, so Node runs it in the tests.

// Each state change is one guarded statement. D1 runs one statement at a
// time, so two requests at the same instant cannot both get a row back.
const USE_FREE_INSTALL =
  'UPDATE kits SET free_used_at = ?1 WHERE id = ?2 AND free_used_at IS NULL RETURNING key';
const USE_CODE =
  'UPDATE codes SET used_at = ?1 WHERE code_hash = ?2 AND kit = ?3 AND used_at IS NULL RETURNING kit';
const FIND_KIT = 'SELECT key FROM kits WHERE id = ?1';
const LOG_INSTALL = 'INSERT INTO installs (kit, at, how) VALUES (?1, ?2, ?3)';

const refuse = (status, error) => ({ status, body: { ok: false, error } });

// A person types the code as the founder sent it: dashes, spaces, lower
// case, a stray tab or line end from a paste. All of them name one code.
export function normaliseCode(code) {
  return code.replace(/[\s-]/g, '').toUpperCase();
}

export async function sha256Hex(text) {
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
  return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, '0')).join('');
}

// By this point the guarded statement has spent the installation. A failed
// log write must not cost the person the key, so the answer stays 200 and
// the failure goes to the Worker's logs.
async function grant(db, kit, key, how, now) {
  try {
    await db.prepare(LOG_INSTALL).bind(kit, now, how).run();
  } catch (err) {
    console.error(JSON.stringify({ event: 'install_log_failed', how, message: String(err?.message ?? err) }));
  }
  return { status: 200, body: { ok: true, key, how } };
}

export async function activate(db, body, now) {
  if (body === null || typeof body !== 'object' || typeof body.kit !== 'string') {
    return refuse(400, 'bad_request');
  }
  const { kit, code } = body;
  if (code !== undefined && typeof code !== 'string') {
    return refuse(400, 'bad_request');
  }

  // The free installation goes first, so a code sent with a kit that
  // nobody has installed stays unused.
  const free = await db.prepare(USE_FREE_INSTALL).bind(now, kit).first();
  if (free) {
    return grant(db, kit, free.key, 'free', now);
  }

  // No row came back: the kit is unknown or its free installation is
  // gone. This read picks the refusal and changes no state.
  const known = await db.prepare(FIND_KIT).bind(kit).first();
  if (!known) {
    return refuse(404, 'unknown_kit');
  }
  if (code === undefined) {
    return refuse(403, 'code_required');
  }

  const used = await db.prepare(USE_CODE).bind(now, await sha256Hex(normaliseCode(code)), kit).first();
  if (!used) {
    return refuse(403, 'bad_code');
  }
  return grant(db, kit, known.key, 'code', now);
}
