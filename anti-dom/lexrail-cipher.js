/**
 * Lexrail Cipher — Per-Session Dynamic OpenType `cmap` Obfuscator (DOM/ARIA Obfuscation)
 *
 * Works purely in the browser (zero server required) or Node.js:
 *  1. Parses the source Lexrail Mono TTF's `cmap` (Format 4) to get exact base char -> GID mappings.
 *  2. Generates a cryptographically random permutation (via `crypto.getRandomValues`) mapping every
 *     character (ASCII + full 134 Vietnamese NFC glyphs) to a random Private Use Area codepoint
 *     in U+E000..U+E0FF (preserving U+0020 space for clean line wrapping).
 *  3. Rewrites ONLY the `cmap` table + SFNT checksums (`head.checkSumAdjustment`).
 *  4. Because OpenType `GSUB` runs on Glyph IDs (GIDs) AFTER `cmap`, ALL Lexrail Mono Vietnamese
 *     PII detection, negative-context inhibition, Masking (`████`), and Spoofing continue to run
 *     automatically on the rendered pixels — while naive DOM/innerText/ARIA scrapers see PUA glyphs.
 *
 * SECURITY NOTE: This is client-side obfuscation to deter simple DOM/ARIA scrapers, NOT
 * cryptographic DOM secrecy. Because the font binary is delivered to the browser, a determined
 * attacker can match glyph outlines (`glyf`) against the base font to invert the PUA mapping.
 * Never ship real sensitive production PII to the browser expecting PUA obfuscation to protect it.
 */

const PUA_BASE = 0xE000;

function readU16(bytes, off) {
  return (bytes[off] << 8) | bytes[off + 1];
}

function readI16(bytes, off) {
  const v = readU16(bytes, off);
  return v >= 0x8000 ? v - 0x10000 : v;
}

function readU32(bytes, off) {
  return (
    ((bytes[off] << 24) >>> 0) +
    (bytes[off + 1] << 16) +
    (bytes[off + 2] << 8) +
    bytes[off + 3]
  ) >>> 0;
}

function writeU16(bytes, off, val) {
  bytes[off] = (val >>> 8) & 0xFF;
  bytes[off + 1] = val & 0xFF;
}

function writeU32(bytes, off, val) {
  bytes[off] = (val >>> 24) & 0xFF;
  bytes[off + 1] = (val >>> 16) & 0xFF;
  bytes[off + 2] = (val >>> 8) & 0xFF;
  bytes[off + 3] = val & 0xFF;
}

function calcTableChecksum(bytes, start = 0, len = bytes.length) {
  let sum = 0;
  const nLongs = (len + 3) >>> 2;
  for (let i = 0; i < nLongs; i++) {
    const p = start + i * 4;
    const b0 = p < start + len ? bytes[p] : 0;
    const b1 = p + 1 < start + len ? bytes[p + 1] : 0;
    const b2 = p + 2 < start + len ? bytes[p + 2] : 0;
    const b3 = p + 3 < start + len ? bytes[p + 3] : 0;
    sum = (sum + (((b0 << 24) >>> 0) + (b1 << 16) + (b2 << 8) + b3)) >>> 0;
  }
  return sum;
}

/**
 * Parse SFNT table records from a TrueType font buffer.
 */
function parseSfntTables(ttfBytes) {
  const sfntVersion = readU32(ttfBytes, 0);
  const numTables = readU16(ttfBytes, 4);
  const tables = [];
  for (let i = 0; i < numTables; i++) {
    const rec = 12 + i * 16;
    const tag = String.fromCharCode(
      ttfBytes[rec], ttfBytes[rec + 1], ttfBytes[rec + 2], ttfBytes[rec + 3]
    );
    const offset = readU32(ttfBytes, rec + 8);
    const length = readU32(ttfBytes, rec + 12);
    tables.push({
      tag,
      data: ttfBytes.slice(offset, offset + length),
    });
  }
  return { sfntVersion, tables };
}

/**
 * Extract Unicode BMP codepoint -> GID map from the font's `cmap` Format 4 subtable.
 */
export function extractCmapFormat4(ttfBytes) {
  const { tables } = parseSfntTables(ttfBytes);
  const cmapTbl = tables.find((t) => t.tag === "cmap");
  if (!cmapTbl) throw new Error("TTF missing cmap table");
  const d = cmapTbl.data;
  const numSubtables = readU16(d, 2);

  let subOff = -1;
  for (let i = 0; i < numSubtables; i++) {
    const rec = 4 + i * 8;
    const pid = readU16(d, rec);
    const eid = readU16(d, rec + 2);
    const off = readU32(d, rec + 4);
    if ((pid === 3 && eid === 1) || (pid === 0 && eid === 3)) {
      if (readU16(d, off) === 4) {
        subOff = off;
        if (pid === 3 && eid === 1) break;
      }
    }
  }
  if (subOff < 0) throw new Error("TTF missing Format 4 Unicode BMP cmap subtable");

  const segCount = readU16(d, subOff + 6) >>> 1;
  const endCodeOff = subOff + 14;
  const startCodeOff = endCodeOff + segCount * 2 + 2;
  const idDeltaOff = startCodeOff + segCount * 2;
  const idRangeOffsetOff = idDeltaOff + segCount * 2;

  const map = new Map();
  for (let i = 0; i < segCount; i++) {
    const end = readU16(d, endCodeOff + i * 2);
    const start = readU16(d, startCodeOff + i * 2);
    if (start === 0xFFFF && end === 0xFFFF) break;
    const delta = readI16(d, idDeltaOff + i * 2);
    const ro = readU16(d, idRangeOffsetOff + i * 2);
    for (let cp = start; cp <= end; cp++) {
      let gid;
      if (ro === 0) {
        gid = (cp + delta) & 0xFFFF;
      } else {
        const addr = idRangeOffsetOff + i * 2 + ro + (cp - start) * 2;
        gid = readU16(d, addr);
        if (gid !== 0) gid = (gid + delta) & 0xFFFF;
      }
      if (gid !== 0) map.set(cp, gid);
    }
  }
  return map;
}

/**
 * Cryptographically unbiased Fisher-Yates shuffle using Web Crypto API.
 */
function cryptoShuffle(arr) {
  const out = arr.slice();
  const rnd = new Uint32Array(out.length);
  globalThis.crypto.getRandomValues(rnd);
  for (let i = out.length - 1; i > 0; i--) {
    const j = rnd[i] % (i + 1);
    const tmp = out[i];
    out[i] = out[j];
    out[j] = tmp;
  }
  return out;
}

/**
 * Create a per-session random PUA permutation key from a base char -> GID map.
 */
export function createSessionKey(baseCharToGid) {
  const spaceGid = baseCharToGid.get(0x20);
  if (spaceGid == null) throw new Error("Base font missing space (U+0020) glyph");

  const codepoints = [];
  for (const cp of baseCharToGid.keys()) {
    if (cp !== 0x20) codepoints.push(cp);
  }
  codepoints.sort((a, b) => a - b);

  // Assign shuffled PUA codepoints U+E000..U+E000+N-1 to each base codepoint
  const indices = codepoints.map((_, i) => i);
  const shuffled = cryptoShuffle(indices);

  const encodeMap = new Map([[0x20, 0x20]]);
  const puaGlyphIds = new Uint16Array(codepoints.length);

  for (let i = 0; i < codepoints.length; i++) {
    const puaOffset = shuffled[i];
    const cp = codepoints[i];
    encodeMap.set(cp, PUA_BASE + puaOffset);
    puaGlyphIds[puaOffset] = baseCharToGid.get(cp);
  }

  // Short hex fingerprint for UI verification (derived from first 4 shuffled slots)
  const fpBytes = new Uint8Array(4);
  for (let i = 0; i < 4; i++) fpBytes[i] = shuffled[i] & 0xFF;
  const fingerprint = Array.from(fpBytes, (b) => b.toString(16).padStart(2, "0")).join("").toUpperCase();

  return {
    spaceGid,
    puaGlyphIds,
    encodeMap,
    alphabetSize: codepoints.length,
    fingerprint,
    /**
     * Encode plaintext string into session-keyed PUA ciphertext (1-to-1 length-preserving).
     * Whitespace (\n, \r, \t, space) is preserved for layout; mapped glyphs become U+E000..U+E0FF.
     */
    encode(text) {
      const normalized = text.normalize("NFC");
      let out = "";
      for (let i = 0; i < normalized.length; i++) {
        const cp = normalized.charCodeAt(i);
        const mapped = encodeMap.get(cp);
        out += mapped !== undefined ? String.fromCharCode(mapped) : normalized[i];
      }
      return out;
    },
  };
}

/**
 * Build a spec-compliant OpenType `cmap` table containing:
 *   - Platform 0 / Encoding 3 (Unicode 2.0 BMP — macOS/iOS CoreText)
 *   - Platform 3 / Encoding 1 (Windows Unicode BMP — Chrome/Firefox/Edge/OTS)
 * both sharing a single Format 4 subtable with 3 segments:
 *   [0] U+0020 -> spaceGid
 *   [1] U+E000..U+E000+N-1 -> glyphIdArray[0..N-1]
 *   [2] U+FFFF sentinel
 */
function buildPuaCmapTable(spaceGid, puaGlyphIds) {
  const n = puaGlyphIds.length;
  const subLen = 40 + 2 * n;
  const totalLen = 20 + subLen;
  const buf = new Uint8Array(totalLen);

  // cmap header (20 bytes)
  writeU16(buf, 0, 0);   // version = 0
  writeU16(buf, 2, 2);   // numTables = 2
  // Record 0: Unicode BMP (0, 3) -> offset 20
  writeU16(buf, 4, 0);
  writeU16(buf, 6, 3);
  writeU32(buf, 8, 20);
  // Record 1: Windows Unicode BMP (3, 1) -> offset 20
  writeU16(buf, 12, 3);
  writeU16(buf, 14, 1);
  writeU32(buf, 16, 20);

  // Format 4 subtable at offset 20
  const s = 20;
  writeU16(buf, s + 0, 4);        // format = 4
  writeU16(buf, s + 2, subLen);   // length
  writeU16(buf, s + 4, 0);        // language = 0
  writeU16(buf, s + 6, 6);        // segCountX2 = 3 * 2 = 6
  writeU16(buf, s + 8, 4);        // searchRange = 2 * 2^1 = 4
  writeU16(buf, s + 10, 1);       // entrySelector = 1
  writeU16(buf, s + 12, 2);       // rangeShift = 6 - 4 = 2

  // endCode[3] at s+14
  writeU16(buf, s + 14, 0x0020);
  writeU16(buf, s + 16, PUA_BASE + n - 1);
  writeU16(buf, s + 18, 0xFFFF);

  // reservedPad at s+20
  writeU16(buf, s + 20, 0);

  // startCode[3] at s+22
  writeU16(buf, s + 22, 0x0020);
  writeU16(buf, s + 24, PUA_BASE);
  writeU16(buf, s + 26, 0xFFFF);

  // idDelta[3] at s+28
  writeU16(buf, s + 28, (spaceGid - 0x0020) & 0xFFFF);
  writeU16(buf, s + 30, 0);
  writeU16(buf, s + 32, 1);

  // idRangeOffset[3] at s+34
  // Distance in bytes from &idRangeOffset[1] (s+36) to glyphIdArray[0] (s+40) is 4 bytes!
  writeU16(buf, s + 34, 0);
  writeU16(buf, s + 36, 4);
  writeU16(buf, s + 38, 0);

  // glyphIdArray[n] at s+40
  for (let i = 0; i < n; i++) {
    writeU16(buf, s + 40 + i * 2, puaGlyphIds[i]);
  }

  return buf;
}

/**
 * Rewrite a TrueType font's `cmap` table with the per-session PUA cipher key
 * and recompute all SFNT table checksums + `head.checkSumAdjustment`.
 */
export function buildCipherFontBytes(ttfBytes, sessionKey) {
  const { sfntVersion, tables } = parseSfntTables(ttfBytes);
  const newCmap = buildPuaCmapTable(sessionKey.spaceGid, sessionKey.puaGlyphIds);

  const updated = tables
    .map((t) => {
      if (t.tag === "cmap") return { tag: "cmap", data: newCmap };
      if (t.tag === "head") {
        const copy = t.data.slice();
        writeU32(copy, 8, 0); // zero checkSumAdjustment prior to summing
        return { tag: "head", data: copy };
      }
      return t;
    })
    .sort((a, b) => (a.tag < b.tag ? -1 : a.tag > b.tag ? 1 : 0));

  const numTables = updated.length;
  let maxPow2 = 1;
  let entrySelector = 0;
  while ((maxPow2 << 1) <= numTables) {
    maxPow2 <<= 1;
    entrySelector++;
  }
  const searchRange = maxPow2 * 16;
  const rangeShift = numTables * 16 - searchRange;

  const headerSize = 12 + numTables * 16;
  let totalSize = headerSize;
  const offsets = [];
  for (const t of updated) {
    offsets.push(totalSize);
    totalSize += (t.data.length + 3) & ~3;
  }

  const out = new Uint8Array(totalSize);
  writeU32(out, 0, sfntVersion);
  writeU16(out, 4, numTables);
  writeU16(out, 6, searchRange);
  writeU16(out, 8, entrySelector);
  writeU16(out, 10, rangeShift);

  let headOffset = -1;
  for (let i = 0; i < numTables; i++) {
    const t = updated[i];
    const off = offsets[i];
    if (t.tag === "head") headOffset = off;
    const csum = calcTableChecksum(t.data);
    const rec = 12 + i * 16;
    out[rec] = t.tag.charCodeAt(0);
    out[rec + 1] = t.tag.charCodeAt(1);
    out[rec + 2] = t.tag.charCodeAt(2);
    out[rec + 3] = t.tag.charCodeAt(3);
    writeU32(out, rec + 4, csum);
    writeU32(out, rec + 8, off);
    writeU32(out, rec + 12, t.data.length);
    out.set(t.data, off);
  }

  if (headOffset >= 0) {
    const wholeSum = calcTableChecksum(out);
    const adjustment = (0xB1B0AFBA - wholeSum) >>> 0;
    writeU32(out, headOffset + 8, adjustment);
  }

  return out;
}
