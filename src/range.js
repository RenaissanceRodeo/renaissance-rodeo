/**
 * Byte ranges for the videos, and nothing else (README, "Video ranges").
 *
 * Cloudflare's static-asset layer answers every request with the whole file and ignores a Range
 * header (measured on staging 2026-12-01: `Range: bytes=0-99` on reel.mp4 got 200 and all
 * 11,715,658 bytes). Safari on iPhone and iPad needs byte ranges to play a <video>, so without
 * this the hero loops and the reel show only their posters there. wrangler.jsonc sends .mp4
 * requests to the Worker first (assets.run_worker_first), and src/index.js hands them to
 * serveWithRanges() below; every other file is served by the static layer and never gets here.
 *
 * The file itself still comes from the static layer (env.ASSETS), unchanged. Only one plain range
 * is answered (bytes=a-b, a-, -n); anything else gets the whole file, which RFC 9110 allows.
 */

const RANGE = /^bytes=(\d{0,15})-(\d{0,15})$/;

/** [start, end] inclusive, 'unsatisfiable', or null for "ignore it, send the whole file". */
export function parseRange(header, size) {
  const m = RANGE.exec(header.trim());
  if (!m || (m[1] === '' && m[2] === '')) return null;
  if (m[1] === '') {
    // Suffix range: the last n bytes.
    const n = Number(m[2]);
    if (n === 0 || size === 0) return 'unsatisfiable';
    return [Math.max(size - n, 0), size - 1];
  }
  const start = Number(m[1]);
  const end = m[2] === '' ? size - 1 : Math.min(Number(m[2]), size - 1);
  if (m[2] !== '' && Number(m[2]) < start) return null; // malformed: ignore, per RFC 9110
  if (start >= size) return 'unsatisfiable';
  return [start, end];
}

/** A stream that passes on bytes [start, endExclusive) of what flows through it. */
export function sliceStream(start, endExclusive) {
  let pos = 0;
  return new TransformStream({
    transform(chunk, controller) {
      const bytes = chunk instanceof Uint8Array ? chunk : new Uint8Array(chunk);
      const from = Math.max(start - pos, 0);
      const to = Math.min(endExclusive - pos, bytes.byteLength);
      if (from < to) controller.enqueue(bytes.subarray(from, to));
      pos += bytes.byteLength;
      if (pos >= endExclusive) controller.terminate();
    },
  });
}

function withAcceptRanges(response) {
  const headers = new Headers(response.headers);
  headers.set('accept-ranges', 'bytes');
  return new Response(response.body, { status: response.status, statusText: response.statusText, headers });
}

/** The response for an .mp4 request: the file from env.ASSETS, with byte ranges answered. */
export async function serveWithRanges(request, env) {
  const range = request.headers.get('range');
  if (request.method !== 'GET' || !range) {
    return withAcceptRanges(await env.ASSETS.fetch(request));
  }
  // Ask for the whole file, without Range or conditional headers.
  const full = await env.ASSETS.fetch(new Request(request.url, { method: 'GET' }));
  if (full.status !== 200 || !full.body || full.headers.has('content-encoding')) {
    return full; // nothing we can cut safely: send it as it is
  }
  const ifRange = request.headers.get('if-range');
  if (ifRange && ifRange !== full.headers.get('etag')) return withAcceptRanges(full); // changed since: whole file

  // The size comes from Content-Length when the static layer sends one. Without it (local
  // `wrangler dev` sends none), read the file into memory and cut that, without copying.
  const declared = full.headers.get('content-length');
  let size;
  let cut;
  let whole;
  if (declared !== null && /^\d{1,15}$/.test(declared)) {
    size = Number(declared);
    whole = () => withAcceptRanges(full);
    cut = (start, end) => {
      let body = full.body.pipeThrough(sliceStream(start, end + 1));
      // On Cloudflare a FixedLengthStream keeps Content-Length on a streamed body (else it is chunked).
      if (typeof FixedLengthStream === 'function') {
        const fixed = new FixedLengthStream(end - start + 1);
        body.pipeTo(fixed.writable).catch(() => {});
        body = fixed.readable;
      }
      return body;
    };
  } else {
    const bytes = new Uint8Array(await full.arrayBuffer());
    size = bytes.byteLength;
    whole = () => withAcceptRanges(new Response(bytes, { status: 200, headers: full.headers }));
    cut = (start, end) => bytes.subarray(start, end + 1);
  }

  const r = parseRange(range, size);
  if (r === null) return whole();
  if (r === 'unsatisfiable') {
    if (!full.bodyUsed) full.body.cancel();
    return new Response(null, { status: 416, headers: { 'content-range': `bytes */${size}`, 'accept-ranges': 'bytes' } });
  }
  const [start, end] = r;
  const headers = new Headers(full.headers);
  headers.set('content-range', `bytes ${start}-${end}/${size}`);
  headers.set('content-length', String(end - start + 1));
  headers.set('accept-ranges', 'bytes');
  return new Response(cut(start, end), { status: 206, headers });
}
