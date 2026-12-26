// The search of wholetext.py, for speed only: the same steps in the same order, so the same numbers to the last bit.
// lashon-wholetext IN OUT: IN = "P back_stem back_unexplained back_end warm sweeps chains first_seed threads", then per verse "V held", "S lex class more"..., "W stem end fixed|-1"...
// OUT = for every open word (read verses first, then held ones), its shares averaged over the chains, as f64 little-endian.
use std::collections::HashMap;
use std::hash::{BuildHasherDefault, Hasher};
#[derive(Default)] struct Mix(u64);
impl Hasher for Mix { fn finish(&self) -> u64 { self.0 } fn write(&mut self, _: &[u8]) { unreachable!() } fn write_u64(&mut self, x: u64) { let y = x.wrapping_mul(0x9E3779B97F4A7C15); self.0 = y ^ (y >> 29); } }
type Map = HashMap<u64, i64, BuildHasherDefault<Mix>>;
struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 { self.0 = self.0.wrapping_add(0x9E3779B97F4A7C15); let mut z = self.0; z = (z ^ (z >> 30)).wrapping_mul(0xBF58476D1CE4E5B9); z = (z ^ (z >> 27)).wrapping_mul(0x94D049BB133111EB); z ^ (z >> 31) }
    fn unit(&mut self) -> f64 { (self.next() >> 11) as f64 * (1.0 / 9007199254740992.0) }
}
fn sum(v: &[f64]) -> f64 { let (mut s, mut c) = (0.0f64, 0.0f64); for &x in v { let t = s + x; if s.abs() >= x.abs() { c += (s - t) + x } else { c += (x - t) + s } s = t; } s + c } // as Python's sum of floats
#[derive(Clone)] struct Verse { held: bool, src: Vec<(usize, usize, i64)>, words: Vec<(usize, usize, i64)> }
struct Par { a_stem: f64, a_null: f64, a_end: f64, warm: usize, sweeps: usize }
fn bucket(d: f64) -> usize { let a = d.abs(); let b = if a == 0.0 { 0 } else if a == 1.0 { 1 } else if a == 2.0 { 2 } else if a <= 4.0 { 3 } else if a <= 8.0 { 4 } else { 5 }; if d >= 0.0 { 5 + b } else { 5 - b } }
fn expected(v: &Verse) -> Vec<f64> {
    let (nw, ns) = (v.words.len() as i64, v.src.len() as i64); let fx: Vec<(i64, i64)> = v.words.iter().enumerate().filter(|(_, w)| w.2 >= 0).map(|(i, w)| (i as i64, w.2)).collect();
    (0..nw).map(|i| { let l = fx.iter().filter(|t| t.0 < i).max().copied().unwrap_or((-1, -1)); let r = fx.iter().filter(|t| t.0 > i).min().copied().unwrap_or((nw, ns)); l.1 as f64 + ((r.1 - l.1) * (i - l.0)) as f64 / (r.0 - l.0) as f64 }).collect()
}
struct Text<'a> { v: &'a [Verse], p: &'a Par, exp: Vec<Vec<f64>>, at: Vec<Vec<i64>>, us: Vec<Vec<i64>>, bare: Vec<i64>, nb: i64, types: i64, ends: Vec<i64>, nends: i64, occ: Vec<i64>, cs: Map, cl: Vec<i64>, ce: Vec<i64>, cc: Vec<i64>, un: Vec<i64>, nu: i64, ue: Vec<i64>, dist: [i64; 11], tied: i64, again: i64, ne: usize }
impl<'a> Text<'a> {
    fn new(v: &'a [Verse], p: &'a Par) -> Self {
        let m = |f: &dyn Fn(&Verse) -> usize| v.iter().map(|x| f(x)).max().unwrap_or(0) + 1;
        let (nl, nc, nst, ne) = (m(&|x| x.src.iter().map(|s| s.0).max().unwrap_or(0)), m(&|x| x.src.iter().map(|s| s.1).max().unwrap_or(0)), m(&|x| x.words.iter().map(|w| w.0).max().unwrap_or(0)), m(&|x| x.words.iter().map(|w| w.1).max().unwrap_or(0)));
        let mut t = Text { v, p, exp: v.iter().map(expected).collect(), at: v.iter().map(|x| x.words.iter().map(|w| w.2).collect()).collect(), us: vec![], bare: vec![0; nst], nb: 0, types: 0, ends: vec![0; ne], nends: 0, occ: vec![0; nl], cs: Map::default(), cl: vec![0; nl], ce: vec![0; nc * ne], cc: vec![0; nc], un: vec![0; nst], nu: 0, ue: vec![0; ne], dist: [1; 11], tied: 0, again: 0, ne };
        for x in v { let mut u = vec![0; x.src.len()]; for w in &x.words { if w.2 >= 0 { u[w.2 as usize] += 1 } } t.us.push(u); if !x.held { for w in &x.words { t.bare[w.0] += 1; t.ends[w.1] += 1; t.nb += 1 } for s in &x.src { t.occ[s.0] += 1 } } }
        t.types = t.bare.iter().filter(|&&c| c > 0).count() as i64 + 1; t.nends = t.ends.iter().filter(|&&c| c > 0).count() as i64;
        for k in 0..v.len() { if !v[k].held { for i in 0..v[k].words.len() { let a = t.at[k][i]; t.mv(k, i, a, 1) } } }
        for (k, x) in v.iter().enumerate() { for (j, s) in x.src.iter().enumerate() { t.us[k][j] += s.2 } }
        t
    }
    fn mv(&mut self, k: usize, i: usize, a: i64, d: i64) {
        let (s, e, _) = self.v[k].words[i]; if a < 0 { self.un[s] += d; self.nu += d; self.ue[e] += d; return }
        let (x, c, _) = self.v[k].src[a as usize]; *self.cs.entry(((x as u64) << 32) | s as u64).or_insert(0) += d; self.cl[x] += d; self.ce[c * self.ne + e] += d; self.cc[c] += d; self.dist[bucket(a as f64 - self.exp[k][i])] += d; self.tied += d;
        if self.us[k][a as usize] > (if self.at[k][i] == a { 1 } else { 0 }) { self.again += d }
    }
    fn options(&self, k: usize, i: usize, ws: &mut Vec<f64>, out: &mut Vec<f64>) {
        let (s, e, _) = self.v[k].words[i]; let p = self.p; let n = self.nu + self.tied; let q = (self.nu + 1) as f64 / (n + 2) as f64;
        let b = (self.bare[s] as f64 + 0.5) / (self.nb as f64 + 0.5 * self.types as f64); let be = (self.ends[e] as f64 + 0.5) / (self.nb as f64 + 0.5 * self.nends as f64 + 0.5); let nu = self.nu as f64;
        out.clear(); out.push(q * (self.un[s] as f64 + p.a_null * b) / (nu + p.a_null) * (self.ue[e] as f64 + p.a_end * be) / (nu + p.a_end));
        let rho = (self.again + 1) as f64 / (self.tied + 20) as f64; let nd = self.dist.iter().sum::<i64>() as f64; ws.clear();
        for (a, &(x, _, _)) in self.v[k].src.iter().enumerate() {
            let taken = self.us[k][a] - (self.at[k][i] == a as i64) as i64;
            ws.push((1.0f64).min((self.cl[x] as f64 + 0.5) / (self.occ[x] + 1) as f64) * self.dist[bucket(a as f64 - self.exp[k][i])] as f64 / nd * (if taken > 0 { rho } else { 1.0 }));
        }
        let mut z = sum(ws); if z == 0.0 { z = 1.0 }
        for (a, &(x, c, _)) in self.v[k].src.iter().enumerate() {
            let cs = *self.cs.get(&(((x as u64) << 32) | s as u64)).unwrap_or(&0) as f64;
            out.push((1.0 - q) * ws[a] / z * (cs + p.a_stem * b) / (self.cl[x] as f64 + p.a_stem) * (self.ce[c * self.ne + e] as f64 + p.a_end * be) / (self.cc[c] as f64 + p.a_end));
        }
    }
}
fn chain(v: &[Verse], p: &Par, seed: u64) -> Vec<Vec<f64>> {
    let mut t = Text::new(v, p); let mut rng = Rng(seed); let (mut ws, mut o) = (vec![], vec![]);
    let mut spots: Vec<(usize, usize, usize)> = vec![]; for (k, x) in v.iter().enumerate() { if !x.held { for (i, w) in x.words.iter().enumerate() { if w.2 < 0 { let n = spots.len(); spots.push((k, i, n)) } } } }
    let mut mean: Vec<Vec<f64>> = spots.iter().map(|s| vec![0.0; v[s.0].src.len() + 1]).collect();
    for step in 0..p.warm + p.sweeps {
        for i in (1..spots.len()).rev() { let j = (rng.next() % (i as u64 + 1)) as usize; spots.swap(i, j) }
        for &(k, i, n) in &spots {
            let a = t.at[k][i]; t.mv(k, i, a, -1); if a >= 0 { t.us[k][a as usize] -= 1 } t.at[k][i] = -1;
            t.options(k, i, &mut ws, &mut o); let z = sum(&o); let mut r = rng.unit() * z; let mut c = 0; while c < o.len() - 1 && r >= o[c] { r -= o[c]; c += 1 }
            let a = c as i64 - 1; if a >= 0 { t.us[k][a as usize] += 1 } t.at[k][i] = a; t.mv(k, i, a, 1);
            if step >= p.warm { for (m, x) in mean[n].iter_mut().zip(&o) { *m += x / z / p.sweeps as f64 } }
        }
    }
    for (k, x) in v.iter().enumerate() { if x.held { for (i, w) in x.words.iter().enumerate() { if w.2 < 0 { t.options(k, i, &mut ws, &mut o); let z = sum(&o); mean.push(o.iter().map(|x| x / z).collect()) } } } }
    mean
}
fn main() {
    let a: Vec<String> = std::env::args().collect(); let s = std::fs::read_to_string(&a[1]).expect("input"); let mut l = s.lines(); let h: Vec<&str> = l.next().unwrap().split(' ').collect(); let f = |i: usize| h[i].parse::<f64>().unwrap();
    let p = Par { a_stem: f(1), a_null: f(2), a_end: f(3), warm: f(4) as usize, sweeps: f(5) as usize }; let (chains, first, threads) = (f(6) as usize, f(7) as u64, (f(8) as usize).max(1)); let mut v: Vec<Verse> = vec![];
    for x in l { let z: Vec<i64> = x[2..].split(' ').map(|y| y.parse().unwrap()).collect(); match x.as_bytes()[0] { b'V' => v.push(Verse { held: z[0] == 1, src: vec![], words: vec![] }), b'S' => v.last_mut().unwrap().src.push((z[0] as usize, z[1] as usize, z[2])), _ => v.last_mut().unwrap().words.push((z[0] as usize, z[1] as usize, z[2])) } }
    let mut got: Vec<Vec<Vec<f64>>> = vec![]; let ids: Vec<usize> = (0..chains).collect();
    for part in ids.chunks(threads) { std::thread::scope(|sc| { let hs: Vec<_> = part.iter().map(|&c| { let (v, p) = (&v, &p); sc.spawn(move || chain(v, p, first + c as u64)) }).collect(); for h in hs { got.push(h.join().unwrap()) } }) }
    let mut out: Vec<u8> = vec![]; for n in 0..got[0].len() { for j in 0..got[0][n].len() { let mut m: Vec<f64> = vec![]; for g in &got { m.push(g[n][j]) } out.extend_from_slice(&(sum(&m) / chains as f64).to_le_bytes()) } }
    std::fs::write(&a[2], out).expect("output");
}
