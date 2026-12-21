// SPDX-License-Identifier: MIT
//! The inner part of the loop, as a process that lashon/loop/fast.py talks to over lines of text.
//! It tries out one changed state (settle), reads one state in detail (read), and finds new rows (rows); which change to try and
//! whether to keep it is run.py's affair. model.py and run.py hold the same thing in Python; they are the reference, and for the
//! same input both give the same output, floats included: so sums are made in the same order and in the same way.
use std::collections::BTreeMap;
use std::hash::{BuildHasherDefault, Hasher};
use std::io::{self, BufRead, BufWriter, Write};
use std::sync::Mutex;

/// A quick hash: nothing here hangs on the order of a table.
#[derive(Default, Clone, Copy)]
struct Quick(u64);
impl Quick { fn add(&mut self, n: u64) { self.0 = (self.0.rotate_left(5) ^ n).wrapping_mul(0x517c_c1b7_2722_0a95); } }
impl Hasher for Quick {
    fn finish(&self) -> u64 { self.0 ^ self.0 >> 29 }
    fn write(&mut self, b: &[u8]) { for c in b.chunks(8) { let mut n = [0; 8]; n[..c.len()].copy_from_slice(c); self.add(u64::from_le_bytes(n)); } }
    fn write_u8(&mut self, n: u8) { self.add(n as u64); }
    fn write_u32(&mut self, n: u32) { self.add(n as u64); }
    fn write_u64(&mut self, n: u64) { self.add(n); }
    fn write_usize(&mut self, n: usize) { self.add(n as u64); }
}
type HashMap<K, V> = std::collections::HashMap<K, V, BuildHasherDefault<Quick>>;
type HashSet<K> = std::collections::HashSet<K, BuildHasherDefault<Quick>>;

const REST: usize = 6;
const LEAST_STEM: usize = 2;
const WAYS: [&str; 4] = ["whole", "front", "end", "both"];
const NAME: f64 = 5.0;
const ALONE: f64 = 5.0;         // of model.py
const LINK: f64 = 2.5;
const RIVALS: usize = 3;
type Mask = u128;
type Table = BTreeMap<String, BTreeMap<String, u64>>;

fn letter() -> f64 { 27f64.log2() }
/// Python's sum() of floats: with a second number for what rounding loses.
fn sum(all: impl Iterator<Item = f64>) -> f64 {
    let (mut total, mut lost) = (0.0f64, 0.0f64);
    for x in all {
        let t = total + x;
        lost += if total.abs() >= x.abs() { (total - t) + x } else { (x - t) + total };
        total = t;
    }
    if lost != 0.0 && lost.is_finite() { total + lost } else { total }
}

#[derive(Default)]
struct Names { ids: HashMap<String, u32>, all: Vec<String> }
impl Names {
    fn id(&mut self, s: &str) -> u32 {
        if let Some(&i) = self.ids.get(s) { return i; }
        let i = self.all.len() as u32;
        self.ids.insert(s.to_string(), i);
        self.all.push(s.to_string());
        i
    }
}

struct Src { x: u32, cat: u32, cell: u32, clause: String, part: String, owners: Vec<usize>, owned: i32, named: Vec<(usize, String)>, place: u32, told: u32, of: Option<usize> }
struct Word { id: u32, chars: usize, price: f64 }
/// `groups[p]`: what may follow place p (the last entry: the start), as (event, source words), in the order they are met.
/// `kin[p]`: the owners among them and the owned ones; `at[p][i]`: the place in groups[p] where source word i is.
struct Verse { src: Vec<Src>, tgt: Vec<Word>, groups: Vec<Vec<(u32, Mask)>>, near: Vec<(Mask, Mask, Mask, Mask)>, kin: Vec<(Mask, Mask)>, at: Vec<Vec<u8>>, words: Vec<Mask> }

/// `may_carry` of model.py
fn may(p: &Prices, v: &Verse, i: usize, used: Mask, all: bool) -> Mask {
    let near = &v.near[i];
    let mut out = if used & near.2 == 0 { near.0 | near.1 } else { near.0 };
    let mut more = if all || p.any_wide { near.3 } else { 0 };
    while more != 0 { let j = more.trailing_zeros() as usize; more &= more - 1; if all || p.wide[v.src[j].x as usize] { out |= 1 << j; } }
    out
}
/// `carried` of model.py: for each place the small words and pronouns its word may carry as a piece, those it may carry as the first word of its clause, what ends this, and those that belong to another word.
fn carried(src: &[Src], t: &Text) -> Vec<(Mask, Mask, Mask, Mask)> {
    let (cat, cell) = (|w: &Src| t.cats.all[w.cat as usize].as_str(), |w: &Src| t.cells.all[w.cell as usize].as_str());
    let small: Vec<bool> = src.iter().map(|w| matches!(cat(w), "c" | "P") || cell(w).starts_with("pron:")).collect();
    let content: HashSet<&str> = src.iter().filter(|w| cat(w) != "c").map(|w| w.part.as_str()).collect();
    let joins: Vec<bool> = src.iter().map(|w| cat(w) == "c" && !content.contains(w.part.as_str())).collect();
    let all = |keep: &dyn Fn(usize, &Src) -> bool| src.iter().enumerate().filter(|(j, u)| keep(*j, u)).fold(0, |m: Mask, (j, _)| m | 1 << j);
    let partners: Vec<Mask> = src.iter().map(|w| w.named.iter().filter(|n| matches!(n.1.as_str(), "3<" | "6<" | "6>")).fold(0, |m: Mask, n| m | 1 << n.0)).collect();
    src.iter().enumerate().map(|(i, w)| { let around = src.iter().enumerate().filter(|&(j, u)| j != i && small[j]
        && (w.named.iter().any(|n| n.0 == j) || u.part == w.part || matches!(cat(w), "V" | "W") && u.clause == w.clause && cat(u) != "c")).fold(0, |m: Mask, (j, _)| m | 1 << j);
        let near = (0..src.len()).filter(|j| around >> j & 1 == 1 && (partners[*j] == 0 || partners[*j] >> i & 1 == 1)).fold(0, |m: Mask, j| m | 1 << j);
        (near, all(&|j, u| j != i && joins[j] && u.clause == w.clause && around >> j & 1 == 0), all(&|j, u| j != i && !joins[j] && u.clause == w.clause), around & !near) }).collect()
}

struct Text {
    lexemes: Names, cats: Names, cells: Names, events: Names, words: Names, pieces: Names,
    of_word: Vec<Vec<(u32, u8)>>,
    family: Vec<String>, parts: HashSet<String>, inside: HashSet<String>, near: HashMap<String, HashMap<String, f64>>, habits: [Table; 2], alike: HashMap<String, Vec<String>>, seen: Vec<u64>,
    owner: u32, owned: u32, none: u32, link: u32, with: u32, more: u32, places: Names, tolds: Names, holds: bool,
    verses: Vec<Verse>,
    families: Names, family_of: Vec<u32>, notes: Vec<Mutex<Notes>>,
}

/// Where a stem stands in a word of a verse: the word, the source word it is a stem of, which of that word's stems, and the letters before it (bytes, letters).
#[derive(Clone, Copy)]
struct Hit { k: u16, i: u8, stem: u32, at: u16, front: u16 }
/// What one share of the verses remembers from reading to reading: every stem a source word has had, and where it stands. Letters never change, so this stays
/// true whatever the prices; stems the state no longer has are passed over, and forgotten when they are too many.
#[derive(Default)]
struct Notes { known: Vec<HashMap<String, u32>>, stands: Vec<Vec<(u32, u8)>>, hits: Vec<Vec<Hit>>, live: usize }
impl Notes {
    fn new(t: &Text, part: usize, parts: usize) -> Notes {
        let mut n = Notes { known: vec![HashMap::default(); t.lexemes.all.len()], stands: vec![vec![]; t.lexemes.all.len()], hits: vec![], live: 0 };
        for (h, v) in t.verses.iter().skip(part).step_by(parts).enumerate() { n.hits.push(vec![]); for (i, w) in v.src.iter().enumerate() { n.stands[w.x as usize].push((h as u32, i as u8)); } }
        n
    }
    /// Takes in the stems of this state; gives for each source word the place of each known stem in its rows (or MAX).
    fn take(&mut self, t: &Text, p: &Prices, part: usize, parts: usize) -> Vec<Vec<u32>> {
        if self.hits.iter().map(Vec::len).sum::<usize>() > 4 * self.live.max(20_000) {
            for own in &mut self.known { own.clear(); }
            for own in &mut self.hits { own.clear(); }
            self.live = 0;
        }
        let fresh = self.live == 0;
        let mut touched: Vec<bool> = vec![false; self.hits.len()];
        let now = p.rows.iter().enumerate().map(|(x, rows)| {
            let mut new = vec![];
            for (stem, size, _) in rows { if !self.known[x].contains_key(stem) { let id = self.known[x].len() as u32; self.known[x].insert(stem.clone(), id); new.push((stem.as_str(), *size, id)); } }
            if !new.is_empty() {
                for &(h, i) in &self.stands[x] {
                    for (k, w) in t.verses[part + h as usize * parts].tgt.iter().enumerate() {
                        let word = t.words.all[w.id as usize].as_str();
                        for &(stem, size, id) in &new {
                            if size > w.chars || stem.is_empty() { continue; }
                            let (a, b) = (word.as_bytes(), stem.as_bytes());
                            for at in 0..=a.len() - b.len().min(a.len()) {
                                if a[at] == b[0] && a[at..].starts_with(b) { self.hits[h as usize].push(Hit { k: k as u16, i, stem: id, at: at as u16, front: word[..at].chars().count() as u16 }); touched[h as usize] = true; }
                            }
                        }
                    }
                }
            }
            let mut place = vec![u32::MAX; self.known[x].len()];
            for (n, (stem, _, _)) in rows.iter().enumerate() { place[self.known[x][stem] as usize] = n as u32; }
            place
        }).collect();
        for (own, _) in self.hits.iter_mut().zip(touched).filter(|h| h.1) { own.sort_unstable_by_key(|h| (h.k, h.i, h.stem, h.at)); }
        if fresh { self.live = self.hits.iter().map(Vec::len).sum::<usize>().max(1); }
        now
    }
}

fn family(cell: &str) -> String {
    if let Some(k) = cell.find(':') { cell[..k].to_string() } else if cell.is_empty() { "-".into() } else { "v".into() }
}

/// The word itself, and what is left of it without letters at one end or at both: (piece, ends cut).
fn pieces(word: &str) -> Vec<(String, u8)> {
    let at: Vec<usize> = word.char_indices().map(|c| c.0).chain([word.len()]).collect();
    let n = at.len() - 1;
    let longest = REST.min(n.saturating_sub(3));
    let mut out = vec![(word.to_string(), 0)];
    for cut in 1..=longest {
        out.push((word[at[cut]..].to_string(), 1));
        out.push((word[..at[n - cut]].to_string(), 1));
    }
    for a in 1..=longest { for b in 1..=REST.min((n - a).saturating_sub(3)) { out.push((word[at[a]..at[n - b]].to_string(), 2)); } }
    out
}

struct Lines<R: BufRead> { from: R }
impl<R: BufRead> Lines<R> {
    fn next(&mut self) -> Option<String> {
        let mut s = String::new();
        if self.from.read_line(&mut s).expect("reading") == 0 { return None; }
        if s.ends_with('\n') { s.pop(); }
        Some(s)
    }
    fn fields(&mut self) -> Vec<String> { self.next().expect("the input ended early").split('\t').map(String::from).collect() }
    fn count(&mut self) -> usize { self.next().expect("a count").parse().expect("a count") }
}
fn num(s: &str) -> f64 { s.parse().expect("a number") }
fn places(s: &str) -> Vec<usize> { if s.is_empty() { vec![] } else { s.split(',').map(|k| k.parse().expect("a place")).collect() } }

/// "3:2>,5:2<": places with the name of the link that leads there
fn links(s: &str) -> Vec<(usize, String)> { if s.is_empty() { vec![] } else { s.split(',').map(|k| { let (i, name) = k.split_once(':').expect("a named link"); (i.parse().expect("a place"), name.to_string()) }).collect() } }

fn groups(src: &[Src], cats: &Names, events: &mut Names) -> Vec<Vec<(u32, Mask)>> {
    let mut number: HashMap<&str, i64> = HashMap::default();
    for w in src { let k = number.len() as i64; number.entry(&w.clause).or_insert(k); }
    (0..=src.len()).map(|p| {
        let mut g: Vec<(u32, Mask)> = vec![];
        for (i, w) in src.iter().enumerate() {
            if i == p { continue; }
            let from = if p < src.len() { number[src[p].clause.as_str()] } else { -1 };
            let step = number[w.clause.as_str()] - from;
            let rel = if p == src.len() { if step == 1 { "next" } else { "further" } }
                else if src[p].owners.contains(&i) { "owner" }
                else if src[p].owned == i as i32 { "owned" }
                else if step != 0 { match step { 1 => "next", -1 => "before", _ => "further" } }
                else if w.part == src[p].part { "part" } else { "clause" };
            let name = if p < src.len() { src[p].named.iter().rev().find(|n| n.0 == i).map(|n| n.1.as_str()) } else { None };
            let e = if rel == "owner" || rel == "owned" { events.id(rel) } else if let Some(name) = name { events.id(name) } else { events.id(&format!("{rel}:{}", cats.all[w.cat as usize])) };
            match g.iter_mut().find(|r| r.0 == e) { Some(r) => r.1 |= 1 << i, None => g.push((e, 1 << i)) }
        }
        g
    }).collect()
}

fn load<R: BufRead>(from: &mut Lines<R>) -> Text {
    let mut t = Text { lexemes: Names::default(), cats: Names::default(), cells: Names::default(), events: Names::default(), words: Names::default(), pieces: Names::default(),
        of_word: vec![], family: vec![], parts: HashSet::default(), inside: HashSet::default(), near: HashMap::default(), habits: Default::default(), alike: HashMap::default(), seen: vec![], owner: 0, owned: 0, none: 0, link: 0, with: 0, more: 0, places: Names::default(), tolds: Names::default(), holds: false, verses: vec![], families: Names::default(), family_of: vec![], notes: vec![] };
    t.owner = t.events.id("owner"); t.owned = t.events.id("owned"); t.none = t.events.id("U"); t.link = t.events.id("K"); t.with = t.events.id("C"); t.more = t.events.id("W");
    for _ in 0..from.count() {
        let size = from.fields();
        let (a, b): (usize, usize) = (size[0].parse().unwrap(), size[1].parse().unwrap());
        if a > Mask::BITS as usize { eprintln!("a verse with more than {} source words", Mask::BITS); std::process::exit(3); }
        let src: Vec<Src> = (0..a).map(|_| { let f = from.fields();
            Src { x: t.lexemes.id(&f[0]), cat: t.cats.id(&f[1]), cell: t.cells.id(&f[2]), clause: f[3].clone(), part: f[4].clone(), owners: places(&f[5]), owned: f[6].parse().unwrap(), named: f.get(7).map_or(vec![], |s| links(s)), place: t.places.id(if f[1] == "V" { &f[2] } else { &f[1] }), told: t.tolds.id(f.get(8).map_or("", |s| if s.starts_with("of:") { "" } else { s })), of: f.get(8).and_then(|s| s.strip_prefix("of:")).map(|s| s.parse().expect("a place")) } }).collect();
        let tgt = (0..b).map(|_| { let f = from.fields(); Word { id: t.words.id(&f[0]), chars: f[0].chars().count(), price: num(&f[1]) } }).collect();
        let g = groups(&src, &t.cats, &mut t.events);
        let near = carried(&src, &t);
        let kin = g.iter().map(|g| { let of = |e: u32| g.iter().find(|r| r.0 == e).map_or(0, |r| r.1); (of(t.owner), of(t.owned)) }).collect();
        let at = g.iter().map(|g| (0..src.len()).map(|i| g.iter().position(|r| r.1 >> i & 1 == 1).unwrap_or(255) as u8).collect()).collect();
        let mut words: Vec<Mask> = vec![];         // the form words of each verb (`holding` of model.py); empty: none in this verse
        for (i, w) in src.iter().enumerate() { if let Some(verb) = w.of { words.resize(src.len(), 0); words[verb] |= 1 << i; } }
        t.verses.push(Verse { src, tgt, groups: g, near, kin, at, words });
    }
    for _ in 0..from.count() { let f = from.fields(); t.near.entry(f[0].clone()).or_default().insert(f[1].clone(), num(&f[2])); }
    t.habits = [table(from), table(from)];
    for _ in 0..from.count() { let f = from.fields(); t.alike.insert(f[0].clone(), f[1..].to_vec()); }
    t.family = t.cells.all.iter().map(|c| family(c)).collect();
    t.family_of = t.family.clone().iter().map(|f| t.families.id(f)).collect();
    t.seen = vec![0; t.lexemes.all.len()];
    for v in &t.verses { for w in &v.src { t.seen[w.x as usize] += 1; } }
    for w in &t.words.all {
        let at: Vec<usize> = w.char_indices().map(|c| c.0).chain([w.len()]).collect();
        let n = at.len() - 1;
        for k in 1..=REST.min(n.saturating_sub(LEAST_STEM)) { t.parts.insert(w[at[k]..].to_string()); t.parts.insert(w[..at[n - k]].to_string()); }
    }
    for k in 0..t.words.all.len() {
        let mut own: Vec<(u32, u8)> = vec![];
        for (p, cut) in pieces(&t.words.all[k]) { if cut == 2 { t.inside.insert(p.clone()); } let id = t.pieces.id(&p); if !own.iter().any(|o| o.0 == id) { own.push((id, cut)); } }
        t.of_word.push(own);
    }
    t
}

/// A state as model.py has it: counts.
#[derive(Default, Clone)]
struct State { rows: Table, events: Table, hows: Table, edges: Table, mids: Table, linkers: BTreeMap<String, u64>, given: BTreeMap<String, u64>, company: Table, joined: Table, told: Table }
const TABLES: [&str; 2] = ["events", "hows"];

fn table<R: BufRead>(from: &mut Lines<R>) -> Table {
    let mut t = Table::default();
    for _ in 0..from.count() { let f = from.fields(); let own = t.entry(f[0].clone()).or_default(); if f.len() > 1 { own.insert(f[1].clone(), f[2].parse().expect("a count")); } }
    t
}

fn state<R: BufRead>(from: &mut Lines<R>) -> State {
    let mut s = State::default();
    for t in [&mut s.rows, &mut s.events, &mut s.hows, &mut s.edges, &mut s.mids, &mut s.company, &mut s.joined, &mut s.told] { *t = table(from); }
    for _ in 0..from.count() { let f = from.fields(); s.linkers.insert(f[0].clone(), f[1].parse().expect("a count")); }
    for _ in 0..from.count() { let f = from.fields(); s.given.insert(f[0].clone(), f[1].parse().expect("a weight")); }
    s
}

#[derive(Clone, Copy, PartialEq)]
enum Mode { True, Soft(f64), StrictRows, Strict }

/// The words said for one source word beside its own: tables of `company` by that source word (see model.py).
const FURTHER: char = '=';
const OPENER: char = '<';
const INSIDE: u8 = 3;
const ASIDE: char = 'a';           // written "=~" and "<~": beside the word, whatever the kit says of it now
const AHEAD: char = 'b';
const LEAVE: f64 = 6.0;
const NO_WORD: u32 = u32::MAX;
fn stay() -> f64 { -(1.0 - 2f64.powf(-LEAVE)).log2() }
/// The counts turned into prices: `Prices` of model.py.
struct Prices {
    soft: f64, letter: f64,
    rows: Vec<Vec<(String, usize, f64)>>, rate: Vec<f64>,
    hows: Vec<[f64; 4]>, company: Vec<HashMap<u32, f64>>, further: Vec<HashMap<u32, f64>>, opener: Vec<Option<(HashMap<u32, f64>, f64)>>, opens: bool, joined: Vec<Option<(Vec<(usize, String, f64)>, f64)>>, joins: bool, wide: Vec<bool>, any_wide: bool,      // joined: pieces (side, letters, bits) and the bits of carrying none
    edges: HashMap<(usize, u32), Vec<(String, f64)>>,
    mids: HashMap<(usize, String), (HashMap<String, f64>, f64)>,
    told: HashMap<(usize, String, u32), Middles>, telling: HashSet<(usize, String)>,        // the middles as each tense uses them
    linkers: HashMap<u32, f64>,
    weight: Vec<f64>, events: usize, broken: u8,
}
/// `copied` of model.py: the place of a stem among those of the source words of like meaning; 0: not there.
fn copied(s: &str, t: &Text, x: &str, rows: &Table) -> usize {
    t.alike.get(x).and_then(|near| near.iter().filter_map(|y| rows.get(y)).flat_map(|own| own.keys()).position(|stem| stem == s)).map_or(0, |k| k + 1)
}
fn spell(s: &str, t: &Text, x: &str, rows: &Table) -> f64 {
    let way = (s.chars().count() + 1) as f64 * letter();
    let n = (t.words.all.len() as f64).log2();
    let way = if t.words.ids.contains_key(s) { way.min(n) } else if t.parts.contains(s) { way.min(n + 1.0 + (REST as f64).log2()) } else if t.inside.contains(s) { way.min(n + 2.0 + 2.0 * (REST as f64).log2()) } else { way };
    let way = t.near.get(x).and_then(|o| o.get(s)).map_or(way, |b| way.min(*b));
    let k = copied(s, t, x, rows);
    1.0 + if k > 0 { way.min(3.0 + 2.0 * k.ilog2() as f64) } else { way }
}
fn chars(s: &str) -> f64 { s.chars().count() as f64 }
fn uses(t: &BTreeMap<String, u64>) -> u64 { t.values().sum() }
/// `shares` of model.py; `with`: entries that are there even with no use.
fn shares(t: &BTreeMap<String, u64>, with: &[&str], weight: f64) -> Vec<(String, f64)> {
    let n = uses(t) as f64 + weight;
    let more = with.iter().filter(|w| !t.contains_key(**w)).map(|w| (w.to_string(), 0));
    let all: Vec<(String, u64)> = t.iter().map(|(k, c)| (k.clone(), *c)).chain(more).collect();
    let each = 1.0 / (all.len() + 1) as f64;
    all.into_iter().map(|(k, c)| (k, -((c as f64 + weight * each) / n).log2())).collect()
}
const LEAN: f64 = 10.0;
/// `leaning` of model.py: (middle, share, uses, the common share).
fn leaning(own: &BTreeMap<String, u64>, common: &BTreeMap<String, u64>) -> Vec<(String, f64, u64, f64)> {
    let n = uses(common) as f64 + 1.0;
    let each = 1.0 / (common.len() + !common.contains_key("") as usize + 1) as f64;
    let mut all: Vec<&str> = common.keys().map(|m| m.as_str()).collect();
    if !common.contains_key("") { all.insert(0, ""); }
    let whole = own.iter().filter(|(m, _)| m.is_empty() || common.contains_key(*m)).map(|e| e.1).sum::<u64>() as f64;
    all.into_iter().map(|m| { let q = (common.get(m).copied().unwrap_or(0) as f64 + each) / n; let k = own.get(m).copied().unwrap_or(0); (m.to_string(), (k as f64 + LEAN * q) / (whole + LEAN), k, q) }).collect()
}
/// `told_cost` of model.py.
fn told_cost(own: &BTreeMap<String, u64>, common: &BTreeMap<String, u64>) -> f64 {
    let (mut out, mut k) = (1.0, 0u64);
    for (_, share, n, q) in leaning(own, common) { for i in 0..n { out += (LEAN + k as f64).log2() - (LEAN * q + i as f64).log2() + share.log2(); k += 1; } }
    out
}
fn way(s: &str) -> usize { WAYS.iter().position(|w| *w == s).expect("whole, front, end or both") }
fn context(cat: u32, mode: usize, linker: bool) -> usize { 1 + cat as usize * 6 + mode * 2 + linker as usize }

fn split(key: &str) -> (usize, &str) { let (side, rest) = key.split_once('|').expect("side|cell"); (way(side), rest) }

fn prices(s: &State, mode: Mode, t: &Text) -> Prices {
    let (strict, soft) = (matches!(mode, Mode::Strict | Mode::StrictRows), if let Mode::Soft(x) = mode { x } else { 0.0 });
    let mut p = Prices { soft, letter: letter(), rows: (0..t.lexemes.all.len()).map(|_| vec![]).collect(), rate: vec![1.0; t.lexemes.all.len()],
        hows: vec![[0.0; 4]; t.cats.all.len()], edges: HashMap::default(), mids: HashMap::default(), told: HashMap::default(), telling: HashSet::default(), linkers: HashMap::default(), weight: vec![], events: t.events.all.len(), company: (0..t.places.all.len()).map(|_| HashMap::default()).collect(), further: vec![HashMap::default(); t.lexemes.all.len()], opener: vec![None; t.lexemes.all.len()], opens: false, joined: vec![None; t.lexemes.all.len()], joins: false, wide: vec![false; t.lexemes.all.len()], any_wide: false, broken: 0 };
    for (lexeme, own) in &s.rows {
        let Some(&x) = t.lexemes.ids.get(lexeme) else { continue };
        p.rate[x as usize] = ((uses(own) as f64 + 0.5) / (t.seen[x as usize] + 1) as f64).min(1.0);
        p.rows[x as usize] = shares(own, &[], 0.5).into_iter().map(|(stem, mut b)| {
            if mode == Mode::StrictRows { b += (NAME + spell(&stem, t, lexeme, &s.rows)) / own[&stem].max(1) as f64; }
            let n = stem.chars().count();
            (stem, n, b) }).collect();
    }
    for (c, cat) in t.cats.all.iter().enumerate() {
        let own = s.hows.get(cat).map(|o| shares(o, &WAYS, 1.0));
        for h in 0..WAYS.len() {
            let bits = own.as_ref().map_or((WAYS.len() as f64).log2(), |o| o.iter().find(|e| e.0 == WAYS[h]).expect("all the ways").1);
            p.hows[c][h] = if soft > 0.0 { bits.min(2.0) } else { bits };
        }
    }
    for (key, own) in &s.edges {
        let (side, cell) = split(key);
        let Some(&cell) = t.cells.ids.get(cell) else { continue };
        p.edges.insert((side, cell), shares(own, &[""], 1.0).into_iter().map(|(e, mut b)| { if strict && !e.is_empty() { b += (chars(&e) + 4.0) * p.letter / own[&e].max(1) as f64; } (e, b) }).collect());
    }
    for (key, own) in &s.mids {
        let (side, fam) = split(key);
        let table = shares(own, &[""], 1.0).into_iter().map(|(m, mut b)| { if strict && !m.is_empty() { b += (chars(&m) + 1.0) * p.letter / own[&m].max(1) as f64; } (m, b) }).collect();
        p.mids.insert((side, fam.to_string()), (table, ((uses(own) + 2) as f64).log2()));
    }
    for (key, own) in &s.told {
        let (place, value) = key.rsplit_once('|').expect("side|family|told");
        let Some(common) = s.mids.get(place) else { continue };
        let (side, fam) = split(place);
        p.telling.insert((side, fam.to_string()));
        let Some(&value) = t.tolds.ids.get(value) else { continue };
        let table = leaning(own, common).into_iter().map(|(m, share, _, _)| { let more = if strict && !m.is_empty() { (chars(&m) + 1.0) * p.letter / common.get(&m).copied().unwrap_or(0).max(1) as f64 } else { 0.0 }; (m, -share.log2() + more) }).collect();
        p.told.insert((side, fam.to_string(), value), (table, ((uses(common) + 2) as f64).log2()));
    }
    if !s.linkers.is_empty() { for (w, b) in shares(&s.linkers, &[], 0.5) { p.linkers.insert(t.words.ids.get(&w).copied().unwrap_or(u32::MAX), b); } }
    for (k, own) in &s.company {
        let (by, x) = (k.chars().next().unwrap_or(' '), k.get(1..).and_then(|x| t.lexemes.ids.get(x)));
        let table = if by == FURTHER || by == OPENER { None } else { t.places.ids.get(k) };
        if table.is_none() && x.is_none() || table.is_none() && by != FURTHER && by != OPENER { continue; }
        let mut own_word = 0.0;
        let mut words = HashMap::default();
        for (w, mut b) in shares(own, &[], 0.5) {
            if w.is_empty() { own_word = b; continue; }
            if mode == Mode::StrictRows { b += (NAME + (t.words.all.len() as f64).log2()) / own[&w].max(1) as f64; }
            words.insert(t.words.ids.get(&w).copied().unwrap_or(u32::MAX), b);
        }
        match (table, by) {
            (Some(&k), _) => p.company[k as usize] = words,
            (None, FURTHER) => p.further[*x.expect("a source word") as usize] = words,
            _ => { p.opens = true; p.opener[*x.expect("a source word") as usize] = Some((words, own_word)); }
        }
    }
    for (x, own) in &s.joined {
        p.joins = true;
        let Some(&x) = t.lexemes.ids.get(x) else { continue };
        let (mut them, mut alone) = (vec![], 0.0);
        for (piece, b) in shares(own, &[""], 1.0) {
            if piece.is_empty() { alone = b; continue; }
            let (side, letters) = piece.split_once(':').expect("side:letters");
            if side.ends_with('*') { p.wide[x as usize] = true; p.any_wide = true; }
            them.push((way(side.trim_end_matches('*')), letters.to_string(), b + if strict { joined_cost(letters, 0) / own[&piece].max(1) as f64 } else { 0.0 }));
        }
        p.joined[x as usize] = Some((them, alone));
    }
    let mut whole: HashMap<&str, u64> = HashMap::default();
    for own in s.events.values() { for (e, n) in own { *whole.entry(e).or_default() += n; } }
    let n = whole.values().sum::<u64>() as f64;
    let floor: Vec<f64> = t.events.all.iter().map(|e| whole.get(e.as_str()).map_or(0.5 / (n + 20.0), |c| (*c as f64 + 0.5) / (n + 20.0))).collect();
    let none = BTreeMap::new();
    let mut row = |name: &str| {
        let c = s.events.get(name).unwrap_or(&none);
        let n = uses(c) as f64;
        for e in 0..p.events { p.weight.push((1.0 - soft) * (c.get(&t.events.all[e]).copied().unwrap_or(0) as f64 + 2.0 * floor[e]) / (n + 2.0) + soft / 4.0); }
    };
    row("start");
    for c in &t.cats.all { for m in ["owner", "owned", ""] { for l in ["", "linker"] { row(&format!("{c}|{m}|{l}")); } } }
    p.broken = if !s.company.is_empty() { 2 } else { 0 };     // what an open word leaves behind it: 2 (no company any more) where the kit has company words
    p
}

/// What is left of a word at one side of its stem, and the cheapest way to say it: edge and middle.
#[derive(Clone, Copy)]
struct Mark<'a> { side: usize, rest: &'a str, edge: &'a str, mid: &'a str, cuts: u64, bits: f64 }
const BARE: Mark = Mark { side: 0, rest: "", edge: "", mid: "", cuts: 0, bits: 0.0 };
/// One way to say a word: which source word, which of its stems, the marks (front first), and the carried pieces of other source words (word, piece).
#[derive(Clone, Copy)]
struct Form<'a> { i: usize, bits: f64, stem: usize, how: usize, marks: [Mark<'a>; 2], marked: usize, got: [(usize, usize); 2], pieces: f64, sorts: usize, with: Mask }
impl<'a> Form<'a> {
    fn marks(&self) -> &[Mark<'a>] { &self.marks[..self.marked] }
    fn got(&self) -> &[(usize, usize)] { &self.got[..self.sorts] }
    /// For the choice between equally dear forms of one source word: the stem, the way, edges first, then middles.
    fn before(&self, o: &Form, rows: &[(String, usize, f64)]) -> bool {
        (rows[self.stem].0.as_str(), WAYS[self.how]).cmp(&(rows[o.stem].0.as_str(), WAYS[o.how]))
            .then_with(|| self.marks().iter().map(|m| m.edge).cmp(o.marks().iter().map(|m| m.edge)))
            .then_with(|| self.marks().iter().map(|m| m.mid).cmp(o.marks().iter().map(|m| m.mid))).is_lt()
    }
}
#[derive(Clone, Copy, PartialEq)]
enum Link { None, Between, With, More, Opens(usize), To(usize) }

/// What may come next at one point of a verse. What a source word costs is worked out only for those that are offered.
#[derive(Clone, Copy)]
struct Steps { p: usize, used: Mask, row: usize, free: Mask, k: f64, with: f64, more: f64, all: f64, none: f64 }
impl Steps {
    fn link(&self) -> Option<f64> { if self.k != 0.0 { Some(-(self.k / self.all).log2()) } else { None } }
    fn more(&self) -> Option<f64> { if self.more != 0.0 { Some(-(self.more / self.all).log2()) } else { None } }
    fn with(&self) -> Option<f64> { if self.with != 0.0 { Some(-(self.with / self.all).log2()) } else { None } }
    fn to(&self, v: &Verse, p: &Prices, i: usize) -> f64 {
        let (e, mask) = v.groups[self.p][v.at[self.p][i] as usize];
        let (mut mask, mut total) = (mask & self.free, 0.0);
        while mask != 0 { total += p.rate[v.src[mask.trailing_zeros() as usize].x as usize]; mask &= mask - 1; }
        let bits = (self.all / (p.weight[self.row + e as usize] / total * p.rate[v.src[i].x as usize])).log2();
        if v.words.is_empty() { return bits; }
        match v.src[i].of {
            Some(verb) if self.free >> verb & 1 == 1 => bits + ALONE,
            Some(_) => bits,
            None => bits - ALONE * (v.words[i] & self.used).count_ones() as f64,
        }
    }
}
#[derive(Clone, Copy)]
struct Place { used: Mask, p: usize, linker: u8, bits: f64, back: usize, steps: usize }

/// A part of a word (bytes from, to; letters cut off before and after it), the pieces taken off, and their bits.
#[derive(Clone, Copy)]
struct Cut { lo: usize, hi: usize, before: usize, after: usize, got: [(usize, usize); 2], sorts: usize, bits: f64 }
type Middles = (HashMap<String, f64>, f64);
/// Bits, edge, middle, and where the middle is cut into known pieces (a bit for each byte at which a piece ends; 0: no table of next pieces here).
type Rest<'a> = (f64, &'a str, &'a str, u64);
const CHAIN: &str = "+";        // of model.py
/// `chained` of model.py: the cheapest way to say a middle in known pieces, without the end.
fn chained(m: &str, first: &HashMap<String, f64>, then: &HashMap<String, f64>) -> Option<(f64, u64)> {
    let at: Vec<usize> = m.char_indices().map(|(k, _)| k).chain([m.len()]).collect();
    if m.is_empty() { return None; }
    let mut best: Vec<Option<(f64, usize)>> = vec![None; at.len()];
    best[0] = Some((0.0, 0));
    for j in 1..at.len() { for i in 0..j {
        if let (Some((b, _)), Some(one)) = (best[i], if i > 0 { then } else { first }.get(&m[at[i]..at[j]])) {
            if best[j].map_or(true, |o| b + one < o.0) { best[j] = Some((b + one, i)); }
        }
    } }
    let (bits, _) = best[at.len() - 1]?;
    let (mut cuts, mut j) = (0, at.len() - 1);
    while j > 0 { cuts |= 1 << at[j]; j = best[j].expect("a way back").1; }
    Some((bits, cuts))
}

struct Reader<'a> {
    t: &'a Text, p: &'a Prices, beam: usize,
    rests: HashMap<(usize, u32, u32, &'a str), Rest<'a>>,
    ends: Vec<(Option<&'a Vec<(String, f64)>>, Option<&'a Middles>, Option<&'a Middles>)>,       // by 2 * cell + side - 1
    forms: Vec<Form<'a>>, from: Vec<usize>,                                 // the offers of a verse: those of word k are forms[from[k]..from[k + 1]]
    steps: Vec<Steps>, trail: Vec<(usize, Link)>, new: Vec<(Place, usize, Link)>, states: Vec<Place>,
}

impl<'a> Reader<'a> {
    fn new(t: &'a Text, p: &'a Prices, beam: usize) -> Self {
        let ends = (0..2 * t.cells.all.len()).map(|n| (p.edges.get(&(n % 2 + 1, n as u32 / 2)), p.mids.get(&(n % 2 + 1, t.family[n / 2].clone())), p.mids.get(&(n % 2 + 1, format!("{}{CHAIN}", t.family[n / 2]))))).collect();
        Reader { t, p, beam, ends, rests: HashMap::default(), forms: vec![], from: vec![], steps: vec![], trail: vec![], new: vec![], states: vec![] }
    }

    fn rest(&mut self, side: usize, cell: u32, told: u32, rest: &'a str) -> Rest<'a> {
        if let Some(r) = self.rests.get(&(side, cell, told, rest)) { return *r; }
        let (edges, mut table, then) = self.ends[2 * cell as usize + side - 1];
        if !self.p.told.is_empty() && !self.t.tolds.all[told as usize].is_empty() { if let Some(own) = self.p.told.get(&(side, self.t.family[cell as usize].clone(), told)) { table = Some(own); } }
        let new = table.map_or(1.0, |m| m.1);
        let mut best: Option<Rest<'a>> = None;
        let mut weigh = |e: &str, bits: f64| {
            let m = match if side == 1 { rest.strip_prefix(e) } else { rest.strip_suffix(e) } { Some(m) => m, None => return };
            let mut mid = match table.and_then(|x| x.0.get(m)) { Some(b) => *b, None if self.p.soft > 0.0 && then.is_none() => 6.0 * (1.0 - self.p.soft), None => new + (m.chars().count() + 1) as f64 * self.p.letter };
            let mut cuts = 0;
            if let (Some((then, _)), false) = (then, m.is_empty()) {
                mid += then[""];
                cuts = 1 << m.len();
                if let Some((b, c)) = table.and_then(|x| chained(m, &x.0, then)) { if b + then[""] <= mid { (mid, cuts) = (b + then[""], c); } }
            }
            let total = bits + mid;
            if best.map_or(true, |b| total < b.0 || total == b.0 && e < b.1) { best = Some((total, if side == 1 { &rest[..e.len()] } else { &rest[rest.len() - e.len()..] }, m, cuts)); }
        };
        match edges { Some(own) => for (e, bits) in own { weigh(e, *bits); }, None => weigh("", 0.0) }
        let best = best.expect("the empty edge is always there");
        self.rests.insert((side, cell, told, rest), best);
        best
    }

    /// Every way to say each word with the pieces of other source words cut off: the plain one per source word first, then those that carry something.
    fn offers(&mut self, v: &Verse, hits: &[Hit], now: &[Vec<u32>]) {
        let (t, p) = (self.t, self.p);
        self.forms.clear();
        self.from.clear();
        let carried: Vec<usize> = if p.joins { (0..v.src.len()).filter(|&j| p.joined[v.src[j].x as usize].is_some()).collect() } else { vec![] };
        let mut more: Vec<Cut> = vec![];
        let (mut inner, mut new): (Vec<Cut>, Vec<Cut>) = (vec![], vec![]);
        let mut h = 0;
        for (k, w) in v.tgt.iter().enumerate() {
            self.from.push(self.forms.len());
            let start = h;
            while h < hits.len() && hits[h].k as usize == k { h += 1; }
            let own = &hits[start..h];
            if own.is_empty() { continue; }         // no stem stands in it, so none in a part of it
            let word = t.words.all[w.id as usize].as_str();
            let whole = Cut { lo: 0, hi: word.len(), before: 0, after: 0, got: [(0, 0); 2], sorts: 0, bits: 0.0 };
            self.plain(v, word, w.chars, &whole, own, now, Mask::MAX);
            if carried.is_empty() { continue; }
            more.clear();
            inner.clear();
            inner.push(whole);
            for _ in 0..2 {              // at most two pieces, the outer one first
                new.clear();
                for c in &inner {
                    let n = w.chars - c.before - c.after;
                    let rest = &word[c.lo..c.hi];
                    for &j in &carried {
                        if c.got[..c.sorts].iter().any(|g| g.0 == j) { continue; }
                        for (q, (side, letters, b)) in p.joined[v.src[j].x as usize].as_ref().expect("a word with pieces").0.iter().enumerate() {
                            if !(if *side == 1 { rest.starts_with(letters.as_str()) } else { rest.ends_with(letters.as_str()) }) { continue; }
                            let size = letters.chars().count();
                            if n < size + LEAST_STEM { continue; }
                            let mut d = Cut { bits: c.bits + b, sorts: c.sorts + 1, ..*c };
                            d.got[c.sorts] = (j, q);
                            if *side == 1 { d.lo += letters.len(); d.before += size; } else { d.hi -= letters.len(); d.after += size; }
                            new.push(d);
                        }
                    }
                }
                for c in &new {
                    let sorted = |c: &Cut| if c.sorts == 2 && c.got[1] < c.got[0] { [c.got[1], c.got[0]] } else { c.got };
                    match more.iter_mut().find(|m| m.sorts == c.sorts && word[m.lo..m.hi] == word[c.lo..c.hi] && sorted(m) == sorted(c)) {
                        Some(m) => if c.bits < m.bits { *m = *c; },
                        None => more.push(*c),
                    }
                }
                std::mem::swap(&mut inner, &mut new);
            }
            for c in &more {
                if !own.iter().any(|h| h.at as usize >= c.lo && (h.at as usize) < c.hi) { continue; }
                let need = c.got[..c.sorts].iter().fold(0, |m: Mask, g| m | 1 << g.0);
                let who = (0..v.src.len()).filter(|&i| (may(p, v, i, 0, false) | v.near[i].1) & need == need).fold(0, |m: Mask, i| m | 1 << i);
                let first = self.forms.len();
                self.plain(v, word, w.chars, c, own, now, who);
                for f in &mut self.forms[first..] { f.bits += c.bits; f.pieces = c.bits; f.got = c.got; f.sorts = c.sorts; f.with = need; }
            }
        }
        self.from.push(self.forms.len());
    }

    /// The cheapest form for each source word that has a stem in this part of the word.
    fn plain(&mut self, v: &Verse, word: &'a str, chars: usize, c: &Cut, hits: &[Hit], now: &[Vec<u32>], who: Mask) {
        let p = self.p;
        let size = chars - c.before - c.after;
        let mut n = 0;
        while n < hits.len() {
            let i = hits[n].i as usize;
            let s = &v.src[i];
            let mut best: Option<Form<'a>> = None;
            while n < hits.len() && hits[n].i as usize == i {
                let h = hits[n];
                n += 1;
                let (stem, at) = (now[s.x as usize][h.stem as usize], h.at as usize);
                if who >> i & 1 == 0 || stem == u32::MAX || at < c.lo { continue; }
                let (letters, count, bits) = &p.rows[s.x as usize][stem as usize];
                let till = at + letters.len();
                if till > c.hi { continue; }
                let hows = &p.hows[s.cat as usize];
                let mut f = Form { i, bits: 0.0, stem: stem as usize, how: 0, marks: [BARE; 2], marked: 0, got: [(0, 0); 2], pieces: 0.0, sorts: 0, with: 0 };
                if at == c.lo && till == c.hi { f.bits = bits + hows[0]; }
                else {
                    let front = h.front as usize - c.before;
                    if *count < LEAST_STEM || front > REST || size - count - front > REST { continue; }
                    f.how = if till == c.hi { 1 } else if at == c.lo { 2 } else { 3 };
                    f.bits = bits + hows[f.how];
                    for (side, rest) in [(1, &word[c.lo..at]), (2, &word[till..c.hi])] {
                        if !rest.is_empty() { let (bits, edge, mid, cuts) = self.rest(side, s.cell, s.told, rest); f.bits += bits; f.marks[f.marked] = Mark { side, rest, edge, mid, cuts, bits }; f.marked += 1; }
                    }
                }
                if best.as_ref().map_or(true, |b| f.bits < b.bits || f.bits == b.bits && f.before(b, &p.rows[s.x as usize])) { best = Some(f); }
            }
            self.forms.extend(best);
        }
    }

    /// The small words that word i could carry and does not: what that costs.
    fn alone(&self, v: &Verse, used: Mask, i: usize, got: Mask, small: Mask) -> f64 {
        let mut free = may(self.p, v, i, used, false) & small & !used & !got;
        let mut bits = 0.0;
        while free != 0 { let j = free.trailing_zeros() as usize; free &= free - 1; if let Some((_, b)) = &self.p.joined[v.src[j].x as usize] { bits += b; } }
        bits
    }

    fn mode(&self, v: &Verse, p: usize, used: Mask) -> (usize, usize) {     // (context without the linker, waiting: 0 owner, 1 owned, 2 nobody)
        if p == v.src.len() { return (0, 2); }
        let m = if v.kin[p].0 & !used != 0 { 0 } else if v.kin[p].1 & !used != 0 { 1 } else { 2 };
        (context(v.src[p].cat, m, false), m)
    }

    fn steps(&self, v: &Verse, p: usize, used: Mask, linker: u8, have: Mask) -> Steps {
        let (c, m) = self.mode(v, p, used);
        let start = (c + (c > 0 && linker == 1) as usize) * self.p.events;
        let row = &self.p.weight[start..start + self.p.events];
        let u = row[self.t.none as usize];
        let k = if !self.p.linkers.is_empty() && m < 2 && linker != 1 { row[self.t.link as usize] } else { 0.0 };
        let with = if p < v.src.len() && linker == 0 && !self.p.company[v.src[p].place as usize].is_empty() { row[self.t.with as usize] } else { 0.0 };
        let more = if p < v.src.len() && linker == 0 && !self.p.further[v.src[p].x as usize].is_empty() { row[self.t.more as usize] } else { 0.0 };
        let mut all = u;
        all += k;
        all += with;
        all += more;
        let free = have & !used;
        for (e, mask) in &v.groups[p] { if mask & free != 0 { all += row[*e as usize]; } }
        Steps { p, used, row: start, free, k, with, more, all, none: -(u / all).log2() }
    }

    fn encode(&mut self, v: &Verse, have: Mask) -> Vec<Link> {
        let start = v.src.len();
        let broken = self.p.broken;
        let small = if self.p.joins { (0..start).filter(|&j| self.p.joined[v.src[j].x as usize].is_some()).fold(0, |m: Mask, j| m | 1 << j) } else { 0 };
        let (mut trail, mut steps, mut new, mut states) = (std::mem::take(&mut self.trail), std::mem::take(&mut self.steps), std::mem::take(&mut self.new), std::mem::take(&mut self.states));
        trail.clear(); steps.clear(); states.clear();
        trail.push((usize::MAX, Link::None));
        states.push(Place { used: 0, p: start, linker: 0, bits: 0.0, back: 0, steps: usize::MAX });
        // dearest first out; the ties as they were: the source words in use, the place, the linker
        let place = |p: usize| if p == start { -1 } else { p as i64 };
        let dear = |a: &(Place, usize, Link), b: &(Place, usize, Link)| a.0.bits.partial_cmp(&b.0.bits).unwrap().then(a.0.used.cmp(&b.0.used)).then(place(a.0.p).cmp(&place(b.0.p))).then(a.0.linker.cmp(&b.0.linker));
        for (k, word) in v.tgt.iter().enumerate() {
            new.clear();
            // once more than `beam` ways are known, what is dearer than the last of the best ones cannot come back: it is not even looked at
            let mut limit = f64::INFINITY;
            let offer = self.from[k]..self.from[k + 1];
            for s in &mut states {
                if s.steps == usize::MAX { s.steps = steps.len(); steps.push(self.steps(v, s.p, s.used, s.linker, have)); }
                let to = steps[s.steps];
                let mut put = |used: Mask, p: usize, linker: u8, bits: f64, link: Link, limit: &mut f64| {
                    if bits > *limit { return; }
                    match new.iter_mut().find(|n| n.0.used == used && n.0.p == p && n.0.linker == linker) {
                        Some(n) => if bits < n.0.bits { n.0.bits = bits; n.1 = s.back; n.2 = link; },
                        None => new.push((Place { used, p, linker, bits, back: 0, steps: if used == s.used && p == s.p && linker == s.linker { s.steps } else { usize::MAX } }, s.back, link)),
                    }
                    if new.len() > 2 * self.beam { new.sort_unstable_by(dear); new.truncate(self.beam); *limit = new[self.beam - 1].0.bits; }
                };
                let inside = s.linker == INSIDE;
                if inside {
                    put(s.used, s.p, broken, s.bits + LEAVE + word.price, Link::None, &mut limit);
                    if let Some(f) = self.p.opener[v.src[s.p].x as usize].as_ref().and_then(|o| o.0.get(&word.id)) { put(s.used, s.p, INSIDE, s.bits + stay() + f, Link::Opens(s.p), &mut limit); }
                } else {
                put(s.used, s.p, broken, s.bits + to.none + word.price, Link::None, &mut limit);
                if to.k != 0.0 { if let Some(f) = self.p.linkers.get(&word.id) { put(s.used, s.p, 1, s.bits + to.link().expect("a linker") + f, Link::Between, &mut limit); } }
                if to.with != 0.0 { if let Some(f) = self.p.company[v.src[s.p].place as usize].get(&word.id) { put(s.used, s.p, 0, s.bits + to.with().expect("company") + f, Link::With, &mut limit); } }
                if to.more != 0.0 { if let Some(f) = self.p.further[v.src[s.p].x as usize].get(&word.id) { put(s.used, s.p, 0, s.bits + to.more().expect("a further word") + f, Link::More, &mut limit); } }
                if self.p.opens {
                    let mut free = have & !s.used;
                    while free != 0 {
                        let i = free.trailing_zeros() as usize; free &= free - 1;
                        if let Some(f) = self.p.opener[v.src[i].x as usize].as_ref().and_then(|o| o.0.get(&word.id)) { put(s.used | 1 << i, i, INSIDE, s.bits + to.to(v, self.p, i) + f, Link::Opens(i), &mut limit); }
                    }
                }
                }
                let mut last = (usize::MAX, 0.0);       // the forms of one source word stand together
                for n in offer.clone() {
                    let f = &self.forms[n];
                    if (if inside { f.i != s.p } else { s.used >> f.i & 1 == 1 }) || s.bits + f.bits - (if v.words.is_empty() { 0.0 } else { ALONE * (v.words[f.i] & s.used).count_ones() as f64 }) > limit + 1e-9 { continue; }
                    let mut now = s.used | 1 << f.i;
                    let mut form = f.bits;
                    if let Some((_, b)) = &self.p.opener[v.src[f.i].x as usize] { form += b; }
                    if self.p.joins {
                        let got = f.with;
                        if now & got != 0 || got != 0 && may(self.p, v, f.i, now, false) & got != got { continue; }
                        form += self.alone(v, now, f.i, got, small);
                        now |= got;
                    }
                    if last.0 != f.i { last = (f.i, if inside { stay() } else { to.to(v, self.p, f.i) }); }
                    put(now, f.i, 0, s.bits + last.1 + form, Link::To(n), &mut limit);
                }
            }
            if new.len() > self.beam || limit < f64::INFINITY {
                new.sort_unstable_by(dear);
                new.truncate(self.beam);
            }
            states.clear();
            for (mut s, back, link) in new.drain(..) { trail.push((back, link)); s.back = trail.len() - 1; states.push(s); }
        }
        let mut best = &states[0];
        for s in &states { if s.bits < best.bits { best = s; } }
        let (mut at, mut out) = (best.back, vec![]);
        while at != 0 { out.push(trail[at].1); at = trail[at].0; }
        out.reverse();
        (self.trail, self.steps, self.new, self.states) = (trail, steps, new, states);
        out
    }
}

/// What one share of the verses counts for. `open` and `events`: by context * events + event.
#[derive(Default)]
struct Counts<'a> {
    open: Vec<f64>, events: Vec<u64>,
    rows: HashMap<(u32, usize), (u64, f64)>, hows: HashMap<(u32, usize), u64>, edges: HashMap<(usize, u32, &'a str), u64>, mids: HashMap<(usize, u32, &'a str), u64>, nexts: HashMap<(usize, u32, &'a str), u64>, told: HashMap<(usize, u32, u32, &'a str), u64>, linkers: HashMap<u32, u64>,
    bits: [f64; 3], left: Vec<(usize, Vec<usize>, Vec<usize>)>, between: HashMap<u32, u64>, forms: HashMap<(u32, u32, u32), u64>, beside: HashMap<(usize, u32, &'a str), u64>,
    company: HashMap<(u32, u32), (u64, f64)>, after: HashMap<(u32, u32), u64>,
    phrase: HashMap<(char, u32, u32), (u64, f64)>, round: HashMap<(char, u32, u32), u64>,
    joined: HashMap<(u32, usize), (u64, f64)>, held: HashMap<Held<'a>, u64>,
}
/// (0: all words of a family, 1: a small source word near by, 2: the same, carried by any word near by; the source word; the family; the side, 0 for none; the letters)
type Held<'a> = (u8, u32, u32, u8, &'a str);
const NOTHING: usize = usize::MAX;       // in `joined`: a small word that was free and not carried

fn pass<'a>(t: &'a Text, p: &'a Prices, beam: usize, part: usize, parts: usize, detail: bool) -> Counts<'a> {
    let mut notes = t.notes[part].lock().expect("the notes of this share");
    let now_at = notes.take(t, p, part, parts);
    let mut r = Reader::new(t, p, beam);
    let mut c = Counts { open: vec![0.0; p.weight.len()], events: vec![0; p.weight.len()], ..Default::default() };
    for (h, n) in (part..t.verses.len()).step_by(parts).enumerate() {
        let v = &t.verses[n];
        let have = v.src.iter().enumerate().filter(|(_, w)| !p.rows[w.x as usize].is_empty()).fold(0, |m: Mask, (i, _)| m | 1 << i);
        r.offers(v, &notes.hits[h], &now_at);
        let links = r.encode(v, have);
        let offers = &r.forms;
        let (mut used, mut at, mut linker, mut beside): (Mask, usize, u8, bool) = (0, v.src.len(), 0, false);
        let (mut plain, mut step, mut form) = (0.0, 0.0, 0.0);
        let (mut owed, mut before) = (0.0, None);
        for (k, (word, link)) in v.tgt.iter().zip(&links).enumerate() {
            let inside = linker == INSIDE;
            let mut s = r.steps(v, at, used, linker, have);
            let cx = s.row;
            if inside { s.none = LEAVE; } else {
            owed = 0.0;
            let share = 1.0 / s.all;
            c.open[cx + t.none as usize] += share;
            if s.k != 0.0 { c.open[cx + t.link as usize] += share; }
            if s.with != 0.0 { c.open[cx + t.with as usize] += share; }
            for (e, mask) in &v.groups[at] { if mask & s.free != 0 { c.open[cx + *e as usize] += share; } }
            if s.more != 0.0 { c.open[cx + t.more as usize] += share; }
            }
            if detail {
                if let (Some(w), Link::Opens(_) | Link::To(_)) = (before, *link) { let i = match *link { Link::Opens(i) => i, Link::To(o) => offers[o].i, _ => unreachable!() }; *c.round.entry((OPENER, v.src[i].x, w)).or_default() += 1; }
                before = if *link == Link::None { Some(word.id) } else { None };
            }
            match *link {
                Link::None => { if detail && beside { *c.after.entry((v.src[at].place, word.id)).or_default() += 1; *c.round.entry((FURTHER, v.src[at].x, word.id)).or_default() += 1; } if !inside { c.events[cx + t.none as usize] += 1; } linker = p.broken; beside = false;
                    plain += word.price; step += s.none; }
                Link::Between => { c.events[cx + t.link as usize] += 1; *c.linkers.entry(word.id).or_default() += 1; linker = 1;
                    step += s.link().expect("a linker that may stand here"); form += p.linkers[&word.id]; }
                Link::With => { let k = v.src[at].place; c.events[cx + t.with as usize] += 1; linker = 0;
                    let (a, b) = (s.with().expect("company that may stand here"), p.company[k as usize][&word.id]);
                    let row = c.company.entry((k, word.id)).or_default(); row.0 += 1; row.1 += s.none + word.price - a - b;
                    step += a; form += b; }
                Link::More => { let x = v.src[at].x; c.events[cx + t.more as usize] += 1; linker = 0;
                    let (a, b) = (s.more().expect("a further word that may stand here"), p.further[x as usize][&word.id]);
                    let row = c.phrase.entry((FURTHER, x, word.id)).or_default(); row.0 += 1; row.1 += s.none + word.price - a - b;
                    step += a; form += b; }
                Link::Opens(i) => { let x = v.src[i].x;
                    let to = if inside { stay() } else { c.events[cx + v.groups[at][v.at[at][i] as usize].0 as usize] += 1; s.to(v, p, i) };
                    let b = p.opener[x as usize].as_ref().expect("a word that opens").0[&word.id];
                    let row = c.phrase.entry((OPENER, x, word.id)).or_default(); row.0 += 1; row.1 += s.none + word.price - if inside { to } else { 0.0 } - b;
                    if !inside { owed = to; }
                    step += to; form += b;
                    used |= 1 << i; at = i; linker = INSIDE; beside = false; }
                Link::To(o) => {
                    let f = &offers[o];
                    let w = &v.src[f.i];
                    if !inside { c.events[cx + v.groups[at][v.at[at][f.i] as usize].0 as usize] += 1; }
                    let to = if inside { stay() } else { s.to(v, p, f.i) };
                    if let Some((_, b)) = &p.opener[w.x as usize] { let e = c.phrase.entry((OPENER, w.x, NO_WORD)).or_default(); e.0 += 1; e.1 -= b; form += b; }
                    let row = c.rows.entry((w.x, f.stem)).or_default();
                    row.0 += 1;
                    // the same sums in the same order as `count` and `price_of` of model.py
                    let stem_how = p.rows[w.x as usize][f.stem].2 + p.hows[w.cat as usize][f.how];
                    let mut whole = stem_how + f.pieces;
                    for m in f.marks() { whole += m.bits; }
                    row.1 += s.none + word.price - to - whole - owed;
                    step += to;
                    form += stem_how;
                    for m in f.marks() { form += m.bits; }
                    if p.joins {
                        let got = f.with;
                        let mut free = may(p, v, f.i, used | 1 << f.i, false) & !(used | 1 << f.i) & !got;
                        while free != 0 {
                            let j = free.trailing_zeros() as usize; free &= free - 1;
                            if let Some((_, b)) = &p.joined[v.src[j].x as usize] { let e = c.joined.entry((v.src[j].x, NOTHING)).or_default(); e.0 += 1; e.1 -= b; form += b; }
                        }
                        form += f.pieces;
                        if f.sorts > 0 {       // against the cheapest way without these pieces
                            let other = offers[r.from[k]..r.from[k + 1]].iter().filter(|o| o.i == f.i && o.sorts == 0).map(|o| to + o.bits).fold(s.none + word.price, f64::min);
                            for (j, q) in f.got() { let e = c.joined.entry((v.src[*j].x, *q)).or_default(); e.0 += 1; e.1 += (other - to - whole) / f.sorts as f64; }
                        }
                        used |= got;
                    }
                    *c.hows.entry((w.cat, f.how)).or_default() += 1;
                    for m in f.marks() {
                        *c.edges.entry((m.side, w.cell, m.edge)).or_default() += 1;
                        let fam = t.family_of[w.cell as usize];
                        if !p.telling.is_empty() && !t.tolds.all[w.told as usize].is_empty() && p.telling.contains(&(m.side, t.family[w.cell as usize].clone())) {
                            let first = if m.cuts > 0 { &m.mid[..m.cuts.trailing_zeros() as usize] } else { m.mid };
                            *c.told.entry((m.side, fam, w.told, first)).or_default() += 1;
                        }
                        let mut from = 0;
                        for k in 1..if m.cuts > 0 { m.mid.len() + 1 } else { 0 } { if m.cuts >> k & 1 == 1 {
                            *if from > 0 { &mut c.nexts } else { &mut c.mids }.entry((m.side, fam, &m.mid[from..k])).or_default() += 1;
                            from = k;
                        } }
                        if m.cuts == 0 { *c.mids.entry((m.side, fam, m.mid)).or_default() += 1; } else { *c.nexts.entry((m.side, fam, "")).or_default() += 1; }
                        if detail { *c.beside.entry((m.side, w.cell, m.rest)).or_default() += 1; }
                    }
                    if detail { *c.forms.entry((w.x, word.id, w.cell)).or_default() += 1; }
                    used |= 1 << f.i; at = f.i; linker = 0; beside = true;
                }
            }
        }
        for (sum, x) in c.bits.iter_mut().zip([plain, step, form]) { *sum += x; }
        if detail {
            let place = |k: usize| if let Link::To(o) = links[k] { Some(offers[o].i) } else { None };
            let open = (0..links.len()).filter(|&k| links[k] == Link::None).collect();
            let mut taken: Vec<usize> = (0..links.len()).filter_map(place).collect();
            for l in &links { if let Link::To(o) = l { taken.extend(offers[*o].got().iter().map(|g| g.0)); } }
            taken.sort();
            if t.holds { held(t, p, v, &links, offers, &taken, &mut c.held); }
            c.left.push((n, open, taken));
            let whose: Vec<Option<u32>> = (0..links.len()).map(|k| place(k).map(|i| v.src[i].x)).collect();
            let own = |k: usize| whose[k].filter(|&x| !t.lexemes.all[x as usize].starts_with('@'));
            let loose = |y: usize| matches!(links[y], Link::None | Link::With | Link::More) || whose[y].is_some() && own(y).is_none();
            for x in 0..links.len() {       // beside the word of a source word stand up to three that no other source word of the text explains
                let Some(of) = own(x) else { continue };
                for y in (x + 1..links.len()).take(3).take_while(|&y| loose(y)) { *c.round.entry((ASIDE, of, v.tgt[y].id)).or_default() += 1; }
                for y in (0..x).rev().take(3).take_while(|&y| loose(y)) { *c.round.entry((AHEAD, of, v.tgt[y].id)).or_default() += 1; }
            }
            for a in 1..links.len().saturating_sub(1) {
                if let (Link::None, Some(x), Some(y)) = (links[a], place(a - 1), place(a + 1)) {
                    if v.src[x].owners.contains(&y) || v.src[x].owned == y as i32 { *c.between.entry(v.tgt[a].id).or_default() += 1; }
                }
            }
        }
    }
    c
}

/// What the kit says of every word: for each verse of this share its number and a line a word, as `encode` of model.py gives its links.
/// "-" not explained, "K" a linker, "C" company, else the place of the source word, its stem, the way, edge and middle of each side, and the carried pieces.
fn told(t: &Text, p: &Prices, beam: usize, part: usize, parts: usize) -> Vec<(usize, String)> {
    let mut notes = t.notes[part].lock().expect("the notes of this share");
    let now_at = notes.take(t, p, part, parts);
    let mut r = Reader::new(t, p, beam);
    let mut all = vec![];
    for (h, n) in (part..t.verses.len()).step_by(parts).enumerate() {
        let v = &t.verses[n];
        let have = v.src.iter().enumerate().filter(|(_, w)| !p.rows[w.x as usize].is_empty()).fold(0, |m: Mask, (i, _)| m | 1 << i);
        r.offers(v, &notes.hits[h], &now_at);
        let links = r.encode(v, have);
        let mut out = format!("verse\t{n}\n");
        for link in &links {
            match *link {
                Link::None => out.push_str("-"), Link::Between => out.push_str("K"), Link::With => out.push_str("C"), Link::More => out.push_str("W"), Link::Opens(i) => out.push_str(&format!("<{i}")),
                Link::To(o) => {
                    let f = &r.forms[o];
                    out.push_str(&format!("{}\t{}\t{}", f.i, p.rows[v.src[f.i].x as usize][f.stem].0, WAYS[f.how]));
                    for m in f.marks() {
                        let (mut mid, mut from) = (String::new(), 0);
                        if m.cuts == 0 { mid.push_str(m.mid); }
                        else { for k in 1..=m.mid.len() { if m.cuts >> k & 1 == 1 { mid.push_str(&m.mid[from..k]); mid.push('+'); from = k; } } }
                        out.push_str(&format!("\tm\t{}\t{}", m.edge, mid));
                    }
                    for (j, q) in f.got() {
                        let (side, letters, _) = &p.joined[v.src[*j].x as usize].as_ref().expect("a word that is carried").0[*q];
                        out.push_str(&format!("\tg\t{}\t{}:{}", j, if *side == 1 { "front" } else { "end" }, letters));
                    }
                }
            }
            out.push('\n');
        }
        all.push((n, out));
    }
    all
}

/// `held` of run.py: the letters at the ends of linked words, for each small source word near by that is free, and for all words of their family.
fn held<'a>(t: &'a Text, p: &Prices, v: &Verse, links: &[Link], offers: &[Form], taken: &[usize], out: &mut HashMap<Held<'a>, u64>) {
    let mut said: Mask = 0;
    for (k, link) in links.iter().enumerate() {
        let Link::To(o) = link else { continue };
        let f = &offers[*o];
        let now = said;
        said |= 1 << f.i | f.with;
        let mut bare = t.words.all[v.tgt[k].id as usize].as_str();
        for (j, q) in f.got() {
            let (side, letters, _) = &p.joined[v.src[*j].x as usize].as_ref().expect("a word that is carried").0[*q];
            bare = if *side == 1 { &bare[letters.len()..] } else { &bare[..bare.len() - letters.len()] };
        }
        let at: Vec<usize> = bare.char_indices().map(|c| c.0).chain([bare.len()]).collect();
        let n = at.len() - 1;
        let most = 3.min(n.saturating_sub(2));
        let ends: Vec<(u8, &str)> = [(0, "")].into_iter().chain((1..=most).map(|a| (1, &bare[..at[a]]))).chain((1..=most).map(|a| (2, &bare[at[n - a]..]))).collect();
        let fam = t.family_of[v.src[f.i].cell as usize];
        for e in &ends { *out.entry((0, 0, fam, e.0, e.1)).or_default() += 1; }
        for (mark, all) in [(1, false), (2, true)] {      // "*x": where any word near by may carry x
            let may = may(p, v, f.i, now, all);
            let mut xs: Vec<u32> = (0..v.src.len()).filter(|j| may >> j & 1 == 1 && !taken.contains(j)).map(|j| v.src[j].x).collect();
            xs.sort(); xs.dedup();
            for x in xs { for e in &ends { *out.entry((mark, x, fam, e.0, e.1)).or_default() += 1; } }
        }
    }
}

fn context_name(t: &Text, c: usize) -> String {
    if c == 0 { return "start".into(); }
    let k = c - 1;
    format!("{}|{}|{}", t.cats.all[k / 6], ["owner", "owned", ""][k % 6 / 2], ["", "linker"][k % 2])
}
fn list(v: &[usize]) -> String { v.iter().map(|k| k.to_string()).collect::<Vec<_>>().join(",") }

/// One reading of the whole text: the state it leads to, what each row saves, and (for Mode::True) the details.
#[derive(Default)]
struct Reading {
    to: State, open: BTreeMap<(String, String), f64>, saved: BTreeMap<(String, String), f64>, bits: [f64; 3],
    left: Vec<(usize, Vec<usize>, Vec<usize>)>, between: HashMap<u32, u64>, forms: HashMap<(u32, u32, u32), u64>, beside: HashMap<(usize, u32, String), u64>, after: HashMap<(u32, u32), u64>, round: HashMap<(char, u32, u32), u64>, held: BTreeMap<(String, String, String), u64>,
}
fn put(t: &mut Table, a: String, b: String, n: u64) { *t.entry(a).or_default().entry(b).or_default() += n; }

/// All the verses, shared out; the shares in order, as the sums of floats hang on it.
fn passes<'a>(t: &'a Text, p: &'a Prices, beam: usize, parts: usize, detail: bool) -> Vec<Counts<'a>> {
    std::thread::scope(|on| { let jobs: Vec<_> = (0..parts).map(|k| on.spawn(move || pass(t, p, beam, k, parts, detail))).collect(); jobs.into_iter().map(|j| j.join().expect("a reader")).collect() })
}

/// The length of kit and text alone: what `read` gives, without its details.
fn length(t: &Text, s: &State, beam: usize, parts: usize) -> ([f64; 7], [f64; 3], f64) {
    let p = prices(s, Mode::True, t);
    let mut bits = [0.0; 3];
    for c in passes(t, &p, beam, parts, false) { for (a, b) in bits.iter_mut().zip(c.bits) { *a += b; } }
    let kit = kit_bits(s, t);
    (kit, bits, sum(kit.iter().chain(&bits).copied()))
}

fn reading(t: &Text, s: &State, mode: Mode, beam: usize, parts: usize, detail: bool) -> Reading {
    let p = prices(s, mode, t);
    let all = passes(t, &p, beam, parts, detail);
    let mut r = Reading::default();
    for c in all {      // in the order of the parts, as the sums of floats hang on it
        for (k, n) in c.events.into_iter().enumerate().filter(|e| e.1 > 0) { put(&mut r.to.events, context_name(t, k / p.events), t.events.all[k % p.events].clone(), n); }
        for (k, b) in c.open.into_iter().enumerate().filter(|e| e.1 > 0.0) { *r.open.entry((context_name(t, k / p.events), t.events.all[k % p.events].clone())).or_default() += b; }
        for ((x, k), (n, saved)) in c.rows {
            let key = (t.lexemes.all[x as usize].clone(), p.rows[x as usize][k].0.clone());
            put(&mut r.to.rows, key.0.clone(), key.1.clone(), n);
            *r.saved.entry(key).or_default() += saved;
        }
        for ((a, h), n) in c.hows { put(&mut r.to.hows, t.cats.all[a as usize].clone(), WAYS[h].into(), n); }
        for ((h, a, e), n) in c.edges { put(&mut r.to.edges, format!("{}|{}", WAYS[h], t.cells.all[a as usize]), e.into(), n); }
        for ((h, f, m), n) in c.mids { put(&mut r.to.mids, format!("{}|{}", WAYS[h], t.families.all[f as usize]), m.into(), n); }
        for ((h, f, v, m), n) in c.told { put(&mut r.to.told, format!("{}|{}|{}", WAYS[h], t.families.all[f as usize], t.tolds.all[v as usize]), m.into(), n); }
        for ((h, f, m), n) in c.nexts { put(&mut r.to.mids, format!("{}|{}{CHAIN}", WAYS[h], t.families.all[f as usize]), m.into(), n); }
        for (w, n) in c.linkers { *r.to.linkers.entry(t.words.all[w as usize].clone()).or_default() += n; }
        for ((k, w), (n, saved)) in c.company {
            let (k, w) = (t.places.all[k as usize].clone(), t.words.all[w as usize].clone());
            put(&mut r.to.company, k.clone(), w.clone(), n);
            *r.saved.entry((format!("@{k}"), w)).or_default() += saved;
        }
        for ((by, x, w), (n, saved)) in c.phrase {
            let (k, w) = (format!("{by}{}", t.lexemes.all[x as usize]), if w == NO_WORD { String::new() } else { t.words.all[w as usize].clone() });
            put(&mut r.to.company, k.clone(), w.clone(), n);
            *r.saved.entry((format!("@{k}"), w)).or_default() += saved;
        }
        for (k, n) in c.round { *r.round.entry(k).or_default() += n; }
        for ((x, q), (n, saved)) in c.joined {
            let (lexeme, piece) = (t.lexemes.all[x as usize].clone(), if q == NOTHING { String::new() } else { let (side, letters, _) = &p.joined[x as usize].as_ref().expect("a piece").0[q]; format!("{}{}:{letters}", WAYS[*side], if p.wide[x as usize] { "*" } else { "" }) });
            put(&mut r.to.joined, lexeme.clone(), piece.clone(), n);
            *r.saved.entry((format!("+{lexeme}"), piece)).or_default() += saved;
        }
        for ((kind, x, f, side, letters), n) in c.held {
            let (who, fam) = match kind { 0 => (format!("~{}", t.families.all[f as usize]), String::new()), 1 => (t.lexemes.all[x as usize].clone(), t.families.all[f as usize].clone()), _ => (format!("*{}", t.lexemes.all[x as usize]), t.families.all[f as usize].clone()) };
            *r.held.entry((who, fam, if side == 0 { String::new() } else { format!("{}:{letters}", WAYS[side as usize]) })).or_default() += n;
        }
        for (k, n) in c.after { *r.after.entry(k).or_default() += n; }
        for (a, b) in r.bits.iter_mut().zip(c.bits) { *a += b; }
        r.left.extend(c.left);
        for (k, n) in c.between { *r.between.entry(k).or_default() += n; }
        for (k, n) in c.forms { *r.forms.entry(k).or_default() += n; }
        for ((h, a, e), n) in c.beside { *r.beside.entry((h, a, e.into())).or_default() += n; }
    }
    r.left.sort();
    r
}

/// The state one trial reading leads to; read strictly, rows that save less than they cost are gone.
fn trial(t: &Text, s: &State, mode: Mode, beam: usize, parts: usize) -> State {
    let Reading { mut to, saved, open, .. } = reading(t, s, mode, beam, parts, false);
    for (c, own) in &mut to.events {      // `state_of` of model.py: what is seldom open weighs more than its uses say
        for (e, n) in own { *n = (*n as f64 * open[&(c.clone(), "U".to_string())] / open[&(c.clone(), e.clone())] + 0.5) as u64; }
    }
    to.given = s.given.clone();       // `with_given` of model.py
    for (key, &weight) in &to.given {
        let (name, place) = key.split_once('|').expect("table|context");
        let k = TABLES.iter().position(|t| *t == name).expect("events or hows");
        let (habit, own) = (&t.habits[k][place], if k == 0 { &mut to.events } else { &mut to.hows }.entry(place.into()).or_default());
        let whole = uses(habit);
        for (e, n) in habit { let more = (2 * weight * n + whole) / (2 * whole); if more > 0 { *own.entry(e.clone()).or_default() += more; } }
    }
    if mode == Mode::Strict {
        let before = to.rows.clone();
        to.rows.retain(|x, own| {
            let n = uses(own);
            own.retain(|stem, _| saved[&(x.clone(), stem.clone())] >= NAME + spell(stem, t, x, &before) + 0.5 * ((n + 1) as f64).log2());
            !own.is_empty()
        });
        to.joined.retain(|x, own| {
            let of = |piece: &str| saved.get(&(format!("+{x}"), piece.to_string())).copied().unwrap_or(0.0);
            own.retain(|piece, n| piece.is_empty() || of(piece) >= joined_cost(piece.split_once(':').expect("side:letters").1, *n));
            own.keys().any(|piece| !piece.is_empty()) && own.keys().map(|piece| of(piece)).sum::<f64>() >= 0.0
        });
        to.company.retain(|k, own| {
            let cost = NAME + (t.words.all.len() as f64).log2() + 0.5 * ((uses(own) + 1) as f64).log2();
            let of = |w: &str| saved[&(format!("@{k}"), w.to_string())];
            own.retain(|w, _| w.is_empty() || of(w) >= cost);
            own.keys().any(|w| !w.is_empty()) && !(k.starts_with(OPENER) && own.keys().map(|w| of(w)).sum::<f64>() < 0.0)
        });
    }
    to
}

/// `joined_cost` of model.py: which source word, the side, who may carry it, its letters, its uses.
fn joined_cost(letters: &str, n: u64) -> f64 { NAME + 2.0 + (chars(letters) + 1.0) * letter() + 0.5 * ((n + 1) as f64).log2() }

/// What writing the state down costs: `kit_bits` of model.py, in its order.
fn kit_bits(s: &State, t: &Text) -> [f64; 7] {
    let size = |n: u64| 0.5 * ((n + 1) as f64).log2();
    let (k, all) = (s.rows.len(), t.lexemes.all.len());
    let which = sum([k, all - k].iter().filter(|n| **n > 0).map(|&n| -(n as f64) * (n as f64 / all as f64).log2())) + 0.5 * (all as f64).log2();
    let cells = (s.edges.len().max(2) as f64).log2();
    let words = (t.words.all.len() as f64).log2();
    let between: u64 = s.linkers.values().sum();
    [which + sum(s.rows.iter().flat_map(|(x, own)| own.keys().map(move |stem| 2.0 + spell(stem, t, x, &s.rows) + size(uses(own))))),
     sum(s.edges.values().flat_map(|own| own.keys().filter(move |e| own.len() > 1 || !e.is_empty()).map(move |e| if e.is_empty() { size(uses(own)) } else { cells + 1.0 + (chars(e) + 1.0) * letter() + size(uses(own)) }))),
     sum(s.mids.values().flat_map(|own| own.keys().filter(|m| !m.is_empty()).map(move |m| (chars(m) + 1.0) * letter() + size(uses(own)))))
        + sum(s.told.iter().filter_map(|(key, own)| s.mids.get(key.rsplit_once('|').expect("side|family|told").0).map(|common| told_cost(own, common)))),
     sum(s.linkers.iter().map(|_| words + size(between))),
     sum(s.events.iter().map(|e| (0, e)).chain(s.hows.iter().map(|h| (1, h))).map(|(k, (c, own))| own.len() as f64 * match s.given.get(&format!("{}|{c}", TABLES[k])) {
         Some(&weight) => 0.5 * (uses(own) as f64 / weight as f64).max(1.0).log2(),
         None => size(uses(own)) + 3.0 })) + (3 * (t.habits[0].len() + t.habits[1].len())) as f64,
     sum(s.company.values().flat_map(|own| own.keys().filter(|w| !w.is_empty()).map(move |_| NAME + words + size(uses(own))))),
     sum(s.joined.values().flat_map(|own| own.iter().filter(|e| !e.0.is_empty()).map(|(piece, n)| joined_cost(piece.split_once(':').expect("side:letters").1, *n))))]
}

struct Read { of: State, kit: [f64; 7], total: f64, got: Reading }
fn read(t: &Text, of: State, beam: usize, parts: usize) -> Read {
    let got = reading(t, &of, Mode::True, beam, parts, true);
    let kit = kit_bits(&of, t);
    Read { total: sum(kit.iter().chain(&got.bits).copied()), of, kit, got }
}

/// `settle` of run.py: flat prices first, then cooler ones, then strict; the best of the last ones, with its length.
fn settle(t: &Text, mut s: State, hot: bool, beam: usize, parts: usize) -> (State, ([f64; 7], [f64; 3], f64)) {
    let way: &[Mode] = if hot { &[Mode::Soft(0.9), Mode::Soft(0.6), Mode::Soft(0.3), Mode::Soft(0.1), Mode::StrictRows, Mode::Strict] } else { &[Mode::Soft(0.3), Mode::Soft(0.1), Mode::Strict] };
    for m in way { s = trial(t, &s, *m, beam, parts); }
    let mut best = (s.clone(), length(t, &s, beam, parts));
    for _ in 0..3 {
        s = trial(t, &s, Mode::Strict, beam, parts);
        let new = length(t, &s, beam, parts);
        if new.2 >= best.1.2 { break; }
        best = (s.clone(), new);
    }
    best
}

fn tell_state(s: &State, name: &str, out: &mut impl Write) -> io::Result<()> {
    for (kind, t) in [("rows", &s.rows), ("events", &s.events), ("hows", &s.hows), ("edges", &s.edges), ("mids", &s.mids), ("company", &s.company), ("joined", &s.joined), ("told", &s.told)] {
        for (a, own) in t { for (b, n) in own { writeln!(out, "{name}\t{kind}\t{a}\t{b}\t{n}")?; } }
    }
    for (w, n) in &s.linkers { writeln!(out, "{name}\tlinkers\t{w}\t{n}")?; }
    for (k, w) in &s.given { writeln!(out, "{name}\tgiven\t{k}\t{w}")?; }
    Ok(())
}

fn tell_length(l: &([f64; 7], [f64; 3], f64), out: &mut impl Write) -> io::Result<()> {
    writeln!(out, "bits\t{}", l.0.iter().chain(&l.1).chain([&l.2]).map(|b| format!("{b:?}")).collect::<Vec<_>>().join("\t"))
}

fn tell(t: &Text, r: &Read, out: &mut impl Write) -> io::Result<()> {
    tell_state(&r.of, "state", out)?;
    tell_state(&r.got.to, "count", out)?;
    for ((x, s), b) in &r.got.saved { writeln!(out, "saved\t{x}\t{s}\t{b:?}")?; }
    for ((a, e), b) in &r.got.open { writeln!(out, "open\t{a}\t{e}\t{b:?}")?; }
    tell_length(&(r.kit, r.got.bits, r.total), out)?;
    for (n, open, used) in &r.got.left { writeln!(out, "left\t{n}\t{}\t{}", list(open), list(used))?; }
    for (w, n) in &r.got.between { writeln!(out, "between\t{}\t{n}", t.words.all[*w as usize])?; }
    for ((x, w, a), n) in &r.got.forms { writeln!(out, "forms\t{}\t{}\t{}\t{n}", t.lexemes.all[*x as usize], t.words.all[*w as usize], t.cells.all[*a as usize])?; }
    for ((k, w), n) in &r.got.after { writeln!(out, "after\t{}\t{}\t{n}", t.places.all[*k as usize], t.words.all[*w as usize])?; }
    for ((by, x, w), n) in &r.got.round { if *n > 2 { let by = match *by { ASIDE => "=~".into(), AHEAD => "<~".into(), c => c.to_string() }; writeln!(out, "after\t{by}{}\t{}\t{n}", t.lexemes.all[*x as usize], t.words.all[*w as usize])?; } }
    for ((x, f, e), n) in &r.got.held { writeln!(out, "held\t{x}\t{f}\t{e}\t{n}")?; }
    for ((h, a, s), n) in &r.got.beside { writeln!(out, "beside\t{}\t{}\t{s}\t{n}", WAYS[*h], t.cells.all[*a as usize])?; }
    Ok(())
}

/// The random factor of a proposal, between .8 and 1.2: from the round's salt and the pair alone, so that no order matters. The same in run.py.
fn luck(salt: &str, x: &str, p: &str) -> f64 {
    let mut h: u64 = 0xcbf29ce484222325;
    for b in format!("{salt}\t{x}\t{p}").bytes() { h = (h ^ b as u64).wrapping_mul(0x100000001b3); }
    h = (h ^ h >> 32).wrapping_mul(0xd6e8feb86659fd93);
    h ^= h >> 32;
    0.8 + 0.4 * (h as f64 / 18446744073709551616.0)
}

/// `propose_rows` of run.py: new rows by their estimated saving, best first, each source word and each piece a few times.
fn rows(t: &Text, salt: &str, least: u32, have: &HashSet<(String, String)>, left: &[(Vec<usize>, Vec<usize>)], parts: usize) -> Vec<(String, String, u32)> {
    let mut of_piece = vec![0u32; t.pieces.all.len()];
    for (v, l) in t.verses.iter().zip(left) { for (p, _, _) in here(t, v, &l.0) { of_piece[p as usize] += 1; } }
    let of_piece = &of_piece;
    let found: Vec<Vec<(f64, u32, u32, u32)>> = std::thread::scope(|on| { let jobs: Vec<_> = (0..parts).map(|k| on.spawn(move || {
        let (seen, pair) = meet(t, least, left, k, parts);
        let mut out = vec![];
        for ((x, p), (n, rest, price)) in pair {
            let (met, of_x, with, verses) = (n as f64, seen[x as usize] as f64, of_piece[p as usize] as f64, t.verses.len() as f64);
            let chance = of_x * with / verses;
            if met - chance < 2.0 * chance.sqrt() { continue; }
            let (lexeme, piece) = (&t.lexemes.all[x as usize], &t.pieces.all[p as usize]);
            let gain = (met - chance) / met * (price - rest) - (met - chance) * (LINK + (of_x / met).log2()) - (NAME + spell(piece, t, lexeme, &Table::new()) + 5.0);
            if gain > 0.0 && !have.contains(&(lexeme.clone(), piece.clone())) { out.push((gain * luck(salt, lexeme, piece), x, p, n)); }
        }
        out
    })).collect(); jobs.into_iter().map(|j| j.join().expect("a counter")).collect() });
    let mut found: Vec<_> = found.into_iter().flatten().collect();
    found.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap().then_with(|| t.lexemes.all[a.1 as usize].cmp(&t.lexemes.all[b.1 as usize])).then_with(|| t.pieces.all[a.2 as usize].cmp(&t.pieces.all[b.2 as usize])));
    let (mut xs, mut ps): (HashMap<u32, usize>, HashMap<u32, usize>) = Default::default();
    let mut out = vec![];
    for (_, x, p, n) in found {
        let (a, b) = (xs.entry(x).or_default(), ps.entry(p).or_default());
        if *a < RIVALS && *b < RIVALS { *a += 1; *b += 1; out.push((t.lexemes.all[x as usize].clone(), t.pieces.all[p as usize].clone(), n)); }
    }
    out
}

/// Source words and pieces that meet in more verses than chance gives: `left` says which words of each verse are still open.
fn meet(t: &Text, least: u32, left: &[(Vec<usize>, Vec<usize>)], part: usize, parts: usize) -> (Vec<u32>, HashMap<(u32, u32), (u32, f64, f64)>) {
    let mut seen = vec![0u32; t.lexemes.all.len()];
    let mut pair: HashMap<(u32, u32), (u32, f64, f64)> = HashMap::default();
    for (v, (open, used)) in t.verses.iter().zip(left) {
        let mut xs: Vec<u32> = v.src.iter().enumerate().filter(|(i, w)| w.x as usize % parts == part && !used.contains(i)).map(|(_, w)| w.x).collect();
        xs.sort(); xs.dedup();
        for &x in &xs { seen[x as usize] += 1; }
        if xs.is_empty() { continue; }
        for (p, cut, price) in here(t, v, open) {
            for &x in &xs { let r = pair.entry((x, p)).or_default(); r.0 += 1; r.1 += 5.0 * cut as f64; r.2 += price; }
        }
    }
    pair.retain(|_, r| r.0 >= least);
    (seen, pair)
}
fn here(t: &Text, v: &Verse, open: &[usize]) -> Vec<(u32, u8, f64)> {
    let mut out: Vec<(u32, u8, f64)> = vec![];
    let mut at: HashMap<u32, usize> = HashMap::default();
    for &k in open {
        let w = &v.tgt[k];
        for &(p, cut) in &t.of_word[w.id as usize] {
            match at.get(&p) { Some(&o) => if cut < out[o].1 { out[o] = (p, cut, w.price); }, None => { at.insert(p, out.len()); out.push((p, cut, w.price)); } }
        }
    }
    out
}

fn main() -> io::Result<()> {
    let args: Vec<usize> = std::env::args().skip(1).map(|a| a.parse().expect("lashon-loop BEAM PARTS")).collect();
    let (beam, parts) = (args[0], args[1]);
    let mut from = Lines { from: io::stdin().lock() };
    let mut out = BufWriter::new(io::stdout().lock());
    let mut t = load(&mut from);
    t.notes = (0..parts).map(|k| Mutex::new(Notes::new(&t, k, parts))).collect();
    t.holds = args.get(2) == Some(&1);      // a third argument 1: also tell `held`
    writeln!(out, "ready\t{}", t.verses.len())?;
    out.flush()?;
    while let Some(job) = from.next() {
        let job: Vec<&str> = job.split('\t').collect();
        match job[0] {
            "trial" => {
                let mode = match job[1] { "rows" => Mode::StrictRows, "strict" => Mode::Strict, soft => Mode::Soft(num(soft)) };
                tell_state(&trial(&t, &state(&mut from), mode, beam, parts), "state", &mut out)?;
            }
            "links" => {        // links, how many lines of "source word, how often it stands in the text the kit was learned from", those lines, the state: the reading of each verse
                let s = state(&mut from);
                let own: HashMap<String, u64> = (0..from.count()).map(|_| { let f = from.fields(); (f[0].clone(), f[1].parse().expect("a count")) }).collect();
                let here = t.seen.clone();
                if !own.is_empty() { for (n, x) in t.seen.iter_mut().zip(&t.lexemes.all) { *n = own.get(x).copied().unwrap_or(0); } }
                {
                    let (t, p) = (&t, prices(&s, Mode::True, &t));
                    let p = &p;
                    let mut all: Vec<_> = std::thread::scope(|on| { let jobs: Vec<_> = (0..parts).map(|k| on.spawn(move || told(t, p, beam, k, parts))).collect(); jobs.into_iter().flat_map(|j| j.join().expect("a reader")).collect() });
                    all.sort_by_key(|v: &(usize, String)| v.0);
                    for (_, said) in &all { out.write_all(said.as_bytes())?; }
                }
                t.seen = here;
            }
            "worth" => {        // what each row and piece is used for and saves, no more
                let s = state(&mut from);
                let got = reading(&t, &s, Mode::True, beam, parts, false);
                for (x, own) in &got.to.rows { for (stem, n) in own { writeln!(out, "count\trows\t{x}\t{stem}\t{n}")?; } }
                for ((x, s), b) in &got.saved { writeln!(out, "saved\t{x}\t{s}\t{b:?}")?; }
            }
            "read" => tell(&t, &read(&t, state(&mut from), beam, parts), &mut out)?,
            "settle" => {       // settle, hot or cool, all or state, a limit or "-": at the limit or above it only the length is told; "state": state and length
                let (s, l) = settle(&t, state(&mut from), job[1] == "hot", beam, parts);
                if job[3] != "-" && l.2 >= num(job[3]) { tell_length(&l, &mut out)?; }
                else if job[2] == "state" { tell_state(&s, "state", &mut out)?; tell_length(&l, &mut out)?; }
                else { tell(&t, &read(&t, s, beam, parts), &mut out)?; }
            }
            "rows" => {
                let have = (0..from.count()).map(|_| { let f = from.fields(); (f[0].clone(), f[1].clone()) }).collect();
                let left: Vec<_> = t.verses.iter().map(|v| { let f = from.fields(); (if f[0] == "*" { (0..v.tgt.len()).collect() } else { places(&f[0]) }, places(&f[1])) }).collect();
                for (x, p, n) in rows(&t, job[1], job[2].parse().expect("a count"), &have, &left, parts) { writeln!(out, "row\t{x}\t{p}\t{n}")?; }
            }
            other => { eprintln!("unknown job: {other}"); std::process::exit(2); }
        }
        writeln!(out, "end")?;
        out.flush()?;
    }
    Ok(())
}
