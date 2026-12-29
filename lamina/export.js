// Local tifxyz export. Global XYZ coordinates are interleaved in row-major order.
function patchZip(xyz, height, width, scale, review) {
  const count = height * width;
  if (![height, width].every(n => Number.isSafeInteger(n) && n > 0) ||
      count > Math.floor((0xffffffff - 2048) / 12) || xyz.length !== 3 * count) {
    throw new RangeError("Invalid mesh shape or too many vertices for a ZIP32 archive");
  }
  const pitch = Array.from(scale);
  if (pitch.length !== 2 || !pitch.every(v => Number.isFinite(v) && v > 0)) {
    throw new RangeError("Expected two positive mesh scales");
  }
  if (!review || typeof review !== "object" || Array.isArray(review)) {
    throw new TypeError("Expected review metadata");
  }
  const encoder = new TextEncoder();
  const json = value => encoder.encode(JSON.stringify(value, null, 2) + "\n");
  const lo = [Infinity, Infinity, Infinity];
  const hi = [-Infinity, -Infinity, -Infinity];
  const entries = [];
  const add = (path, data) => entries.push({name: encoder.encode(path), data});

  // Each channel is a little-endian, one-strip IEEE 754 TIFF with a single IFD.
  function channel(axis) {
    const bytes = 4 * count;
    const start = 160;
    const tiff = new Uint8Array(start + bytes);
    const d = new DataView(tiff.buffer);
    const u16 = (off, v) => d.setUint16(off, v, true);
    const u32 = (off, v) => d.setUint32(off, v, true);
    const tags = [
      [256, 4, width], [257, 4, height], [258, 3, 32], [259, 3, 1],
      [262, 3, 1], [273, 4, start], [274, 3, 1], [277, 3, 1],
      [278, 4, height], [279, 4, bytes], [284, 3, 1], [339, 3, 3]
    ];
    u16(0, 0x4949);
    u16(2, 42);
    u32(4, 8);
    u16(8, tags.length);
    tags.forEach(([tag, type, val], i) => {
      const p = 10 + 12 * i;
      u16(p, tag);
      u16(p + 2, type);
      u32(p + 4, 1);
      u32(p + 8, val);
    });
    // The empty next-IFD pointer and alignment bytes are already zero.
    for (let i = 0; i < count; i++) {
      const j = 3 * i;
      const v = Math.fround(xyz[j + axis]);
      if (!Number.isFinite(v)) throw new RangeError("Coordinate outside float32 range");
      d.setFloat32(start + 4 * i, v, true);
      if (xyz[j] === -1 && xyz[j + 1] === -1 && xyz[j + 2] === -1) continue;
      lo[axis] = Math.min(lo[axis], v);
      hi[axis] = Math.max(hi[axis], v);
    }
    return tiff;
  }
  for (let a = 0; a < 3; a++) add("proposal.tifxyz/" + "xyz"[a] + ".tif", channel(a));
  if (!Number.isFinite(lo[0])) throw new RangeError("The mesh has no valid vertices");
  add("proposal.tifxyz/meta.json", json({
    format: "tifxyz", type: "seg", scale: pitch, bbox: [lo, hi]
  }));
  // Compact large row-major lists to keep the record under the replay limit.
  add("review.json", review.open_indices ?
      encoder.encode(JSON.stringify(review)+"\n") : json(review));

  // ZIP method 0 (stored). Fixed DOS date 1980-01-01 makes exports repeatable.
  const table = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    let r = i;
    for (let b = 0; b < 8; b++) r = (r >>> 1) ^ ((r & 1) ? 0xedb88320 : 0);
    table[i] = r;
  }
  const size = entries.reduce((n, e) => n + 76 + 2 * e.name.length + e.data.length, 22);
  if (size > 0xffffffff) throw new RangeError("ZIP32 archive size exceeded");
  const out = new Uint8Array(size);
  const d = new DataView(out.buffer);
  let p = 0;
  const u16 = v => { d.setUint16(p, v, true); p += 2; };
  const u32 = v => { d.setUint32(p, v, true); p += 4; };
  const copy = a => { out.set(a, p); p += a.length; };
  function common(e) {
    u16(20); u16(0x0800); u16(0); u16(0); u16(33);
    u32(e.crc); u32(e.data.length); u32(e.data.length);
    u16(e.name.length); u16(0);
  }
  for (const e of entries) {
    let r = 0xffffffff;
    for (let i = 0; i < e.data.length; i++) r = table[(r ^ e.data[i]) & 255] ^ (r >>> 8);
    e.crc = (r ^ 0xffffffff) >>> 0;
    e.offset = p;
    u32(0x04034b50); common(e); copy(e.name); copy(e.data);
  }
  const directory = p;
  for (const e of entries) {
    u32(0x02014b50); u16(20); common(e);
    u16(0); u16(0); u16(0); u32(0); u32(e.offset); copy(e.name);
  }
  const length = p - directory;
  u32(0x06054b50); u16(0); u16(0); u16(entries.length); u16(entries.length);
  u32(length); u32(directory); u16(0);
  return out;
}
