// src/range.js: byte ranges for the videos (README, "Video ranges"). The static layer is replaced
// by a fake ASSETS binding that serves one file, once with Content-Length (as Cloudflare does,
// streamed path) and once without (as `wrangler dev` does, buffered path).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { serveWithRanges, parseRange } from '../src/range.js';
const worker = { fetch: serveWithRanges };

const FILE = Uint8Array.from({ length: 1000 }, (_, i) => i % 251);
const ETAG = '"abc"';

function fakeAssets({ withLength }) {
  const seen = [];
  return {
    seen,
    async fetch(request) {
      seen.push(request.headers.get('range'));
      const headers = { 'content-type': 'video/mp4', etag: ETAG };
      if (withLength) headers['content-length'] = String(FILE.byteLength);
      // Split into small chunks so the slicer has to cut across chunk edges.
      let i = 0;
      const body = new ReadableStream({
        pull(c) {
          if (i >= FILE.byteLength) return c.close();
          c.enqueue(FILE.slice(i, i + 64));
          i += 64;
        },
      });
      return new Response(body, { status: 200, headers });
    },
  };
}

async function get(range, { withLength = true, method = 'GET', ifRange } = {}) {
  const env = { ASSETS: fakeAssets({ withLength }) };
  const headers = {};
  if (range !== undefined) headers.range = range;
  if (ifRange !== undefined) headers['if-range'] = ifRange;
  const res = await worker.fetch(new Request('https://renaissance.rodeo/x/reel.mp4', { method, headers }), env);
  const body = method === 'HEAD' ? new Uint8Array() : new Uint8Array(await res.arrayBuffer());
  return { res, body, seen: env.ASSETS.seen };
}

test('parseRange reads single ranges and ignores what it does not answer', () => {
  assert.deepEqual(parseRange('bytes=0-99', 1000), [0, 99]);
  assert.deepEqual(parseRange('bytes=990-', 1000), [990, 999]);
  assert.deepEqual(parseRange('bytes=-10', 1000), [990, 999]);
  assert.deepEqual(parseRange('bytes=-5000', 1000), [0, 999]);
  assert.deepEqual(parseRange('bytes=0-5000', 1000), [0, 999]);
  assert.equal(parseRange('bytes=1000-', 1000), 'unsatisfiable');
  assert.equal(parseRange('bytes=-0', 1000), 'unsatisfiable');
  for (const ignored of ['bytes=5-1', 'bytes=-', 'bytes=0-1,5-6', 'items=0-1', 'bytes=a-b', 'bytes=0-9999999999999999']) {
    assert.equal(parseRange(ignored, 1000), null, ignored);
  }
});

for (const withLength of [true, false]) {
  const how = withLength ? 'streamed' : 'buffered';

  test(`${how}: a range gets 206 with exactly those bytes`, async () => {
    for (const [range, start, end] of [['bytes=0-1', 0, 1], ['bytes=60-200', 60, 200], ['bytes=-7', 993, 999], ['bytes=900-', 900, 999]]) {
      const { res, body, seen } = await get(range, { withLength });
      assert.equal(res.status, 206, range);
      assert.equal(res.headers.get('content-range'), `bytes ${start}-${end}/1000`, range);
      assert.equal(res.headers.get('content-length'), String(end - start + 1), range);
      assert.equal(res.headers.get('accept-ranges'), 'bytes');
      assert.equal(res.headers.get('content-type'), 'video/mp4');
      assert.deepEqual(body, FILE.slice(start, end + 1), range);
      assert.deepEqual(seen, [null], 'the static layer is asked for the whole file, without Range');
    }
  });

  test(`${how}: past the end gets 416, odd ranges and a stale If-Range get the whole file`, async () => {
    const past = await get('bytes=1000-', { withLength });
    assert.equal(past.res.status, 416);
    assert.equal(past.res.headers.get('content-range'), 'bytes */1000');
    for (const opts of [{ range: 'bytes=0-1,5-6' }, { range: 'bytes=5-1' }, { range: 'bytes=0-1', ifRange: '"old"' }]) {
      const { res, body } = await get(opts.range, { withLength, ifRange: opts.ifRange });
      assert.equal(res.status, 200, JSON.stringify(opts));
      assert.deepEqual(body, FILE, JSON.stringify(opts));
    }
    const fresh = await get('bytes=0-1', { withLength, ifRange: ETAG });
    assert.equal(fresh.res.status, 206, 'a matching If-Range still gets the range');
  });
}

test('no Range, or HEAD: the static answer, marked as accepting ranges', async () => {
  const plain = await get(undefined);
  assert.equal(plain.res.status, 200);
  assert.equal(plain.res.headers.get('accept-ranges'), 'bytes');
  assert.deepEqual(plain.body, FILE);
  const head = await get('bytes=0-1', { method: 'HEAD' });
  assert.equal(head.res.status, 200);
  assert.deepEqual(head.seen, ['bytes=0-1'], 'HEAD goes to the static layer as it came');
});

test('a static answer that is not a plain 200 passes through untouched', async () => {
  const env = { ASSETS: { fetch: async () => new Response('nope', { status: 404 }) } };
  const res = await worker.fetch(new Request('https://renaissance.rodeo/missing.mp4', { headers: { range: 'bytes=0-1' } }), env);
  assert.equal(res.status, 404);
  assert.equal(await res.text(), 'nope');
});
