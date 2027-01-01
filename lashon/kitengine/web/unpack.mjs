// SPDX-License-Identifier: MIT
// The unpacker of part-alignments-sparse/0.3 and 0.4 for the web, one verse at a time; written from docs/sparse-alignment-format.md alone. No dependencies.
const tsv = (t) => t.split("\n").slice(1).filter(Boolean).map((l) => l.split("\t"));
const cps = (s) => Array.from(s);
export const parse = (line) => {
  const out = new Map();
  for (const t of (line || "").split(" ").filter(Boolean)) {
    const i = t.indexOf(":"), P = [];
    if (t.slice(i + 1) !== "_") for (const x of t.slice(i + 1).split(",")) { const [a, b] = x.split("-").map(Number); for (let p = a; p <= (b ?? a); p++) P.push(p); }
    out.set(Number(t.slice(0, i)), { places: [...new Set(P)].sort((a, b) => a - b), text: t });
  }
  return out;
};
export const span = (P) => P.length === 1 ? `${P[0]}` : P.at(-1) - P[0] === P.length - 1 ? `${P[0]}-${P.at(-1)}` : P.join(",");
export function loadKit({ sparse, forms, ties, places, parts }) {
  const F = tsv(forms), letters = new Map(F.map(([i, , l]) => [i, l])), common = new Set(F.filter((r) => r[1] === "1").map((r) => r[2]));
  const byForm = new Map(), byPiece = new Map(), add = (m, k, v) => m.has(k) ? m.get(k).push(v) : m.set(k, [v]);
  const number = (w) => { if (w[0] === "~") return -(900 + sparse.kinds.indexOf(w.slice(1))); const h = w[0] === "H" && /^H\d/.test(w), m = /^[A-Za-z]?(\d+)([a-z]?)$/.exec(h ? w.slice(1) : w); return m ? Number(m[1]) * 100 + (m[2] ? m[2].charCodeAt(0) - 96 : 0) + (h ? 1e7 : 0) : 1e9; };
  for (const [f, c, word, n, of] of tsv(ties)) {
    const l = cps(letters.get(f)), cut = Number(c), line = { word, share: n / of, n: Number(n), num: number(word) };
    if (cut === 0) add(byForm, l.join(""), line); else add(byPiece, cut > 0 ? "<" + l.slice(0, cut).join("") : ">" + l.slice(cut).join(""), line);
  }
  return { kinds: sparse.kinds, family: sparse.settings.family.letters, common, byForm, byPiece, places: new Map(tsv(places).map((r) => [r.slice(0, 5).join("\t"), r[5]])), parts: parts ? new Map(tsv(parts).map((r) => [r.slice(0, 4).join("\t"), r[4]])) : null };
}
const sha256 = async (t) => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t)))].map((x) => x.toString(16).padStart(2, "0")).join("");
// 0.4: the lines lie in the language's own kit. sparse: the edition's sparse.json, parsed; kit, forms, ...: the texts of the kit's files. Any other kit than the one the edition names is refused.
export async function loadLanguageKit({ sparse, kit, forms, ties, places, parts }) {
  if (sparse.format !== "part-alignments-sparse/0.4") throw new Error(`not an edition with a language kit: ${sparse.format}`);
  if (await sha256(kit) !== sparse.kit.sha256) throw new Error(`another kit: this edition needs ${sparse.kit.name}`);
  const top = JSON.parse(kit), texts = { "forms.tsv": forms, "ties.tsv": ties, "places.tsv": places, "parts.tsv": parts };
  for (const [f, x] of Object.entries(top.files)) if (texts[f] === undefined ? f !== "parts.tsv" || sparse.parts : await sha256(texts[f]) !== x) throw new Error(`${f} is not the file this kit was made with`);
  return loadKit({ sparse: top, forms, ties, places, parts: sparse.parts ? parts : undefined });
}
const best = (c) => c.reduce((a, b) => b.share !== a.share ? (b.share > a.share ? b : a) : b.n !== a.n ? (b.n > a.n ? b : a) : b.num > a.num ? b : a);
export function unpackVerse(kit, index, units, tree, words, line, partsLine, cut) {
  const W = words.map((w) => w.toLowerCase()), nw = W.length, T = index.tokens, UT = index.unit_token, nu = UT.length, entries = parse(line);
  const name = [], key = [], cls = [], head = [], isCar = [], carOf = new Map();
  UT.forEach((t, u) => { if (T[t][3] === u) carOf.set(T[t][0].split("+")[0], u); });
  UT.forEach((t, u) => {
    const k0 = T[t][0].split("+")[0], car = T[t][3] === u; isCar.push(car);
    if (car) { const nm = (k0.length > 11 ? "H" : "") + T[t][1]; name.push(nm); key.push(nm); cls.push(tree[t][0]); const h = tree[t][1] < 0 ? undefined : carOf.get(T[tree[t][1]][0].split("+")[0]); head.push(h === undefined || h === u ? null : h); }
    else { const [kd, x] = units[u]; name.push(`~${kd}:${x.toLowerCase()}`); key.push("~" + kd); cls.push(900 + kit.kinds.indexOf(kd)); head.push(carOf.get(k0) ?? null); }
  });
  const at = new Map(); key.forEach((k, u) => at.has(k) ? at.get(k).push(u) : at.set(k, [u]));
  const claims = [];
  W.forEach((w, j) => {
    let c = (kit.byForm.get(w) || []).filter((r) => at.has(r.word)), depth = 0;
    if (!c.length) { const l = cps(w); depth = 1; for (let k = l.length - 1; k >= kit.family && !c.length; k--) for (const p of ["<" + l.slice(0, k).join(""), ">" + l.slice(-k).join("")]) { c = (kit.byPiece.get(p) || []).filter((r) => at.has(r.word)); if (c.length) break; } }
    if (c.length) claims.push({ depth, j, r: best(c) });
  });
  claims.sort((a, b) => a.depth - b.depth || b.r.share - a.r.share || b.r.n - a.r.n || a.j - b.j);
  const taken = new Set(), first = new Map();
  for (const { j, r } of claims) {
    const pos = j / Math.max(1, nw - 1) * Math.max(1, nu - 1), all = at.get(r.word), free = all.filter((u) => !taken.has(u)); let b = null;
    for (const u of free.length ? free : all) if (b === null || Math.abs(u - pos) < Math.abs(b - pos)) b = u;
    taken.add(b); first.has(b) ? first.get(b).push(j) : first.set(b, [j]);
  }
  const known = new Array(nu).fill(null), used = new Set(), set = (u, P) => { known[u] = P; P.forEach((p) => used.add(p)); };
  for (let u = 0; u < nu; u++) if (first.has(u)) set(u, entries.has(u) ? entries.get(u).places : first.get(u).sort((a, b) => a - b));
  const order = [...Array(nu).keys()].filter((u) => !first.has(u)).sort((a, b) => isCar[b] - isCar[a] || a - b);
  for (const u of order) {
    const h = head[u], H = h === null ? null : known[h], R = {}; let p = null, q = null;
    if (H && H.length) Object.assign(R, { "same-head": H, "before-head": [H[0] - 1], "after-head": [H.at(-1) + 1], "first-head": [H[0]], "last-head": [H.at(-1)] });
    for (let i = u - 1; i >= 0 && !p; i--) if (known[i]?.length) p = known[i];
    for (let i = u + 1; i < nu && !q; i++) if (known[i]?.length) q = known[i];
    const a = p ? p.at(-1) : -1, b = q ? q[0] : nw; R["after-prev"] = [a + 1]; R["before-next"] = [b - 1]; if (p) R["same-prev"] = p; if (q) R["same-next"] = q;
    if (b - a - 1 > 0 && b - a - 1 <= 3) R.gap = Array.from({ length: b - a - 1 }, (_, i) => a + 1 + i);
    for (let j = a + 1; j < Math.min(nw, a + 6); j++) if (!used.has(j)) { R["free-after-prev"] = [j]; break; }
    for (const r of Object.keys(R)) if (R[r].some((j) => j < 0 || j >= nw)) delete R[r];
    const beside = (r) => R[r] ? (kit.common.has(W[R[r][0]]) ? W[R[r][0]] : "0") + (used.has(R[r][0]) ? "*" : "") : "-";
    const A = beside("after-head"), B = beside("before-head"), N = beside("free-after-prev"), st = !H ? "-" : H.length ? "1" : "0", c = cls[u], hc = h === null ? 0 : cls[h], n = name[u];
    const ks = [[1, n, "", A, N], [2, n, "", B, ""], [3, n, "", A, ""], [4, n, "", N, ""], [5, c, hc, A, N], [6, c, hc, B, ""], [7, c, hc, A, ""], [8, c, hc, N, ""], [9, n, hc, st, ""], [10, n, "", st, ""], [11, c, hc, st, ""], [12, c, "", st, ""]];
    let rel = "none"; for (const k of ks) { const g = kit.places.get(k.join("\t")); if (g !== undefined) { rel = g; break; } }
    set(u, entries.has(u) ? entries.get(u).places : R[rel] || []);
  }
  const full = known.map((P, u) => P.length ? (entries.has(u) ? entries.get(u).text : `${u}:${span(P)}`) : null).filter(Boolean).join(" ");
  if (partsLine === undefined || !cut) return { full };
  const on = new Map(), got = new Map(); known.forEach((P, u) => P.forEach((j) => on.has(j) ? on.get(j).push(u) : on.set(j, [u])));
  for (const [j, us] of on) {
    const roles = j < nw ? cut(W[j]) : null; if (!roles || roles.length < 2) continue; const pat = roles.join("+");
    us.forEach((u, i) => { for (const k of [[1, name[u], W[j], ""], [2, name[u], pat, `${i + 1}/${us.length}`], [3, name[u], pat, ""], [4, cls[u], pat, `${i + 1}/${us.length}`], [5, cls[u], pat, ""]]) { const g = kit.parts.get(k.join("\t")); if (g !== undefined) { if (g !== "-") (got.get(u) || got.set(u, new Map()).get(u)).set(j, g.split(",")); break; } } });
  }
  const text = new Map([...got].map(([u, m]) => [u, `${u}:` + known[u].map((j) => m.has(j) ? m.get(j).map((k) => `${j}.${k}`).join(",") : `${j}`).join(",")]));
  for (const t of (partsLine || "").split(" ").filter(Boolean)) text.set(Number(t.split(":")[0]), t);
  return { full, parts: [...text].sort((a, b) => a[0] - b[0]).map((x) => x[1]).filter((t) => !t.endsWith(":_")).join(" ") };
}
