// SPDX-License-Identifier: MIT
//! The inner part of the loop, as a process that lashon/loop/fast.py talks to over lines of text.
//! It tries out one changed state (settle), reads one state in detail (read), and finds new rows (rows); which change to try and
//! whether to keep it is run.py's affair. model.py and run.py hold the same thing in Python; they are the reference, and for the
//! same input both give the same output, floats included: so sums are made in the same order and in the same way.
use std::collections::{BTreeMap, HashMap, HashSet};
use std::io::{self, BufRead, BufWriter, Write};

const REST: usize = 6;
const LEAST_STEM: usize = 2;
const WAYS: [&str; 4] = ["whole", "front", "end", "both"];
const NAME: f64 = 5.0;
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

struct Src { x: u32, cat: u32, cell: u32, clause: String, part: String, owners: Vec<usize>, owned: i32, named: Vec<(usize, String)>, place: u32 }
struct Word { id: u32, chars: usize, price: f64 }
/// `groups[p]`: what may follow place p (the last entry: the start), as (event, source words), in the order they are met.
struct Verse { src: Vec<Src>, tgt: Vec<Word>, groups: Vec<Vec<(u32, Mask)>>, near: Vec<(Mask, Mask, Mask, Mask)> }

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
    owner: u32, owned: u32, none: u32, link: u32, with: u32, places: Names, holds: bool,
    verses: Vec<Verse>,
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
    let mut number: HashMap<&str, i64> = HashMap::new();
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
        of_word: vec![], family: vec![], parts: HashSet::new(), inside: HashSet::new(), near: HashMap::new(), habits: Default::default(), alike: HashMap::new(), seen: vec![], owner: 0, owned: 0, none: 0, link: 0, with: 0, places: Names::default(), holds: false, verses: vec![] };
    t.owner = t.events.id("owner"); t.owned = t.events.id("owned"); t.none = t.events.id("U"); t.link = t.events.id("K"); t.with = t.events.id("C");
    for _ in 0..from.count() {
        let size = from.fields();
        let (a, b): (usize, usize) = (size[0].parse().unwrap(), size[1].parse().unwrap());
        if a > Mask::BITS as usize { eprintln!("a verse with more than {} source words", Mask::BITS); std::process::exit(3); }
        let src: Vec<Src> = (0..a).map(|_| { let f = from.fields();
            Src { x: t.lexemes.id(&f[0]), cat: t.cats.id(&f[1]), cell: t.cells.id(&f[2]), clause: f[3].clone(), part: f[4].clone(), owners: places(&f[5]), owned: f[6].parse().unwrap(), named: f.get(7).map_or(vec![], |s| links(s)), place: t.places.id(if f[1] == "V" { &f[2] } else { &f[1] }) } }).collect();
        let tgt = (0..b).map(|_| { let f = from.fields(); Word { id: t.words.id(&f[0]), chars: f[0].chars().count(), price: num(&f[1]) } }).collect();
        let g = groups(&src, &t.cats, &mut t.events);
        let near = carried(&src, &t);
        t.verses.push(Verse { src, tgt, groups: g, near });
    }
    for _ in 0..from.count() { let f = from.fields(); t.near.entry(f[0].clone()).or_default().insert(f[1].clone(), num(&f[2])); }
    t.habits = [table(from), table(from)];
    for _ in 0..from.count() { let f = from.fields(); t.alike.insert(f[0].clone(), f[1..].to_vec()); }
    t.family = t.cells.all.iter().map(|c| family(c)).collect();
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
struct State { rows: Table, events: Table, hows: Table, edges: Table, mids: Table, linkers: BTreeMap<String, u64>, given: BTreeMap<String, u64>, company: Table, joined: Table }
const TABLES: [&str; 2] = ["events", "hows"];

fn table<R: BufRead>(from: &mut Lines<R>) -> Table {
    let mut t = Table::default();
    for _ in 0..from.count() { let f = from.fields(); let own = t.entry(f[0].clone()).or_default(); if f.len() > 1 { own.insert(f[1].clone(), f[2].parse().expect("a count")); } }
    t
}

fn state<R: BufRead>(from: &mut Lines<R>) -> State {
    let mut s = State::default();
    for t in [&mut s.rows, &mut s.events, &mut s.hows, &mut s.edges, &mut s.mids, &mut s.company, &mut s.joined] { *t = table(from); }
    for _ in 0..from.count() { let f = from.fields(); s.linkers.insert(f[0].clone(), f[1].parse().expect("a count")); }
    for _ in 0..from.count() { let f = from.fields(); s.given.insert(f[0].clone(), f[1].parse().expect("a weight")); }
    s
}

#[derive(Clone, Copy, PartialEq)]
enum Mode { True, Soft(f64), StrictRows, Strict }

/// The counts turned into prices: `Prices` of model.py.
struct Prices {
    soft: f64, letter: f64, mode: Mode,
    rows: Vec<Vec<(String, usize, f64)>>, rate: Vec<f64>,
    hows: Vec<[f64; 4]>, company: Vec<HashMap<u32, f64>>, joined: Vec<Option<(Vec<(usize, String, f64)>, f64)>>, joins: bool, wide: Vec<bool>, any_wide: bool,      // joined: pieces (side, letters, bits) and the bits of carrying none
    edges: HashMap<(usize, u32), Vec<(String, f64)>>,
    mids: HashMap<(usize, String), (HashMap<String, f64>, f64)>,
    linkers: HashMap<u32, f64>,
    weight: Vec<f64>, events: usize,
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
fn way(s: &str) -> usize { WAYS.iter().position(|w| *w == s).expect("whole, front, end or both") }
fn context(cat: u32, mode: usize, linker: bool) -> usize { 1 + cat as usize * 6 + mode * 2 + linker as usize }

fn split(key: &str) -> (usize, &str) { let (side, rest) = key.split_once('|').expect("side|cell"); (way(side), rest) }

fn prices(s: &State, mode: Mode, t: &Text) -> Prices {
    let (strict, soft) = (matches!(mode, Mode::Strict | Mode::StrictRows), if let Mode::Soft(x) = mode { x } else { 0.0 });
    let mut p = Prices { mode, soft, letter: letter(), rows: (0..t.lexemes.all.len()).map(|_| vec![]).collect(), rate: vec![1.0; t.lexemes.all.len()],
        hows: vec![[0.0; 4]; t.cats.all.len()], edges: HashMap::new(), mids: HashMap::new(), linkers: HashMap::new(), weight: vec![], events: t.events.all.len(), company: (0..t.places.all.len()).map(|_| HashMap::new()).collect(), joined: vec![None; t.lexemes.all.len()], joins: false, wide: vec![false; t.lexemes.all.len()], any_wide: false };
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
    if !s.linkers.is_empty() { for (w, b) in shares(&s.linkers, &[], 0.5) { p.linkers.insert(t.words.ids.get(&w).copied().unwrap_or(u32::MAX), b); } }
    for (k, own) in &s.company {
        let Some(&k) = t.places.ids.get(k) else { continue };
        for (w, mut b) in shares(own, &[], 0.5) {
            if mode == Mode::StrictRows { b += (NAME + (t.words.all.len() as f64).log2()) / own[&w].max(1) as f64; }
            p.company[k as usize].insert(t.words.ids.get(&w).copied().unwrap_or(u32::MAX), b);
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
    let mut whole: HashMap<&str, u64> = HashMap::new();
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
    p
}

impl Prices {
    /// What an open word leaves behind it: 2 (no company any more) where the kit has company words, else nothing to tell apart.
    fn broken(&self) -> u8 { if self.company.iter().any(|c| !c.is_empty()) { 2 } else { 0 } }
}

#[derive(Clone)]
struct Form { i: usize, bits: f64, stem: usize, how: usize, marks: Vec<(usize, String, String)>, got: Vec<(usize, usize)>, pieces: f64 }       // marks: (side, edge, middle), front first
fn said(side: usize, edge: &str, mid: &str) -> String { if side == 1 { format!("{edge}{mid}") } else { format!("{mid}{edge}") } }
#[derive(Clone, Copy, PartialEq)]
enum Link { None, Between, With, To(usize) }
type Rests = HashMap<(usize, u32, String), (f64, String, String)>;

struct Steps { none: f64, link: Option<f64>, with: Option<f64>, to: Vec<(usize, f64)>, all: f64, open: Vec<u32> }
impl Steps { fn at(&self, i: usize) -> f64 { self.to.iter().find(|s| s.0 == i).expect("an open source word").1 } }

struct Reader<'a> { t: &'a Text, p: &'a Prices, rests: Rests, beam: usize }
/// For the choice between equally dear forms: edges first, then middles.
fn edges(f: &Form) -> (Vec<&str>, Vec<&str>) { (f.marks.iter().map(|m| m.1.as_str()).collect(), f.marks.iter().map(|m| m.2.as_str()).collect()) }

impl<'a> Reader<'a> {
    fn rest(&mut self, side: usize, cell: u32, rest: &str) -> (f64, String, String) {
        let key = (side, cell, rest.to_string());
        if let Some(r) = self.rests.get(&key) { return r.clone(); }
        let bare = vec![(String::new(), 0.0)];
        let edges = self.p.edges.get(&(side, cell)).unwrap_or(&bare);
        let table = self.p.mids.get(&(side, self.t.family[cell as usize].clone()));
        let new = table.map_or(1.0, |m| m.1);
        let mut best: Option<(f64, String, String)> = None;
        for (e, bits) in edges {
            let m = match if side == 1 { rest.strip_prefix(e.as_str()) } else { rest.strip_suffix(e.as_str()) } { Some(m) => m, None => continue };
            let mid = match table.and_then(|x| x.0.get(m)) { Some(b) => *b, None if self.p.soft > 0.0 => 6.0 * (1.0 - self.p.soft), None => new + (m.chars().count() + 1) as f64 * self.p.letter };
            let total = bits + mid;
            if best.as_ref().map_or(true, |b| total < b.0 || total == b.0 && *e < b.1) { best = Some((total, e.clone(), m.to_string())); }
        }
        let best = best.expect("the empty edge is always there");
        self.rests.insert(key, best.clone());
        best
    }

    /// Every way to say a word with the pieces of other source words cut off: the plain one per source word first, then those that carry something.
    fn offers(&mut self, v: &Verse) -> Vec<Vec<Form>> {
        let t = self.t;
        v.tgt.iter().map(|w| {
            let word = t.words.all[w.id as usize].as_str();
            let mut out = self.plain(v, word, w.chars, Mask::MAX);
            if !self.p.joins { return out; }
            let mut more: Vec<(&str, Vec<(usize, usize)>, f64)> = vec![];
            let mut inner: Vec<(&str, Vec<(usize, usize)>, f64)> = vec![(word, vec![], 0.0)];
            for _ in 0..2 {              // at most two pieces, the outer one first
                let mut new = vec![];
                for (rest, got, bits) in &inner {
                    let n = rest.chars().count();
                    for (j, s) in v.src.iter().enumerate() {
                        let Some((them, _)) = &self.p.joined[s.x as usize] else { continue };
                        if got.iter().any(|g| g.0 == j) { continue; }
                        for (k, (side, letters, b)) in them.iter().enumerate() {
                            if n < letters.chars().count() + LEAST_STEM { continue; }
                            let Some(less) = (if *side == 1 { rest.strip_prefix(letters.as_str()) } else { rest.strip_suffix(letters.as_str()) }) else { continue };
                            let mut all = got.clone();
                            all.push((j, k));
                            new.push((less, all, bits + b));
                        }
                    }
                }
                for (rest, got, bits) in &new {
                    let sorted = |g: &Vec<(usize, usize)>| { let mut g = g.clone(); g.sort(); g };
                    match more.iter_mut().find(|m| m.0 == *rest && sorted(&m.1) == sorted(got)) {
                        Some(m) => if *bits < m.2 { *m = (rest, got.clone(), *bits); },
                        None => more.push((rest, got.clone(), *bits)),
                    }
                }
                inner = new;
            }
            for (rest, got, bits) in more {
                let need = got.iter().fold(0, |m: Mask, g| m | 1 << g.0);
                let who = (0..v.src.len()).filter(|&i| (may(self.p, v, i, 0, false) | v.near[i].1) & need == need).fold(0, |m: Mask, i| m | 1 << i);
                for mut f in self.plain(v, rest, rest.chars().count(), who) { f.bits += bits; f.pieces = bits; f.got = got.clone(); out.push(f); }
            }
            out
        }).collect()
    }

    /// The small words that word i could carry and does not: what that costs.
    fn alone(&self, v: &Verse, used: Mask, i: usize, got: Mask) -> f64 {
        let mut free = may(self.p, v, i, used, false) & !used & !got;
        let mut bits = 0.0;
        while free != 0 { let j = free.trailing_zeros() as usize; free &= free - 1; if let Some((_, b)) = &self.p.joined[v.src[j].x as usize] { bits += b; } }
        bits
    }

    fn plain(&mut self, v: &Verse, word: &str, size: usize, who: Mask) -> Vec<Form> {
            let mut out: Vec<Form> = vec![];
            for (i, s) in v.src.iter().enumerate() {
                if who >> i & 1 == 0 { continue; }
                let mut best: Option<Form> = None;
                for (k, (stem, chars, bits)) in self.p.rows[s.x as usize].iter().enumerate() {
                    let hows = self.p.hows[s.cat as usize];
                    let mut ways: Vec<Form> = vec![];
                    if stem == word { ways.push(Form { i, bits: bits + hows[0], stem: k, how: 0, marks: vec![], got: vec![], pieces: 0.0 }); }
                    else if *chars < size && *chars >= LEAST_STEM {
                        for (at, _) in word.char_indices() {        // every place where the stem stands
                            if !word[at..].starts_with(stem.as_str()) { continue; }
                            let (front, end) = (&word[..at], &word[at + stem.len()..]);
                            if front.chars().count() > REST || end.chars().count() > REST { continue; }
                            let mut f = Form { i, bits: 0.0, stem: k, how: if end.is_empty() { 1 } else if front.is_empty() { 2 } else { 3 }, marks: vec![], got: vec![], pieces: 0.0 };
                            f.bits = bits + hows[f.how];
                            for (side, rest) in [(1, front), (2, end)] { if !rest.is_empty() { let (b, e, m) = self.rest(side, s.cell, rest); f.bits += b; f.marks.push((side, e, m)); } }
                            ways.push(f);
                        }
                    }
                    for f in ways {
                        let rows = &self.p.rows[s.x as usize];
                        let less = best.as_ref().map_or(true, |b| f.bits < b.bits || f.bits == b.bits && (rows[f.stem].0.as_str(), WAYS[f.how], edges(&f)) < (rows[b.stem].0.as_str(), WAYS[b.how], edges(b)));
                        if less { best = Some(f); }
                    }
                }
                out.extend(best);
            }
            out
    }

    fn mode(&self, v: &Verse, p: usize, used: Mask) -> (usize, usize) {     // (context without the linker, waiting: 0 owner, 1 owned, 2 nobody)
        if p == v.src.len() { return (0, 2); }
        let free = |e: u32| v.groups[p].iter().any(|g| g.0 == e && g.1 & !used != 0);
        let m = if free(self.t.owner) { 0 } else if free(self.t.owned) { 1 } else { 2 };
        (context(v.src[p].cat, m, false), m)
    }

    fn steps(&self, v: &Verse, p: usize, used: Mask, linker: u8, have: Mask) -> Steps {
        let (c, m) = self.mode(v, p, used);
        let row = &self.p.weight[(c + (c > 0 && linker == 1) as usize) * self.p.events..];
        let u = row[self.t.none as usize];
        let k = if !self.p.linkers.is_empty() && m < 2 && linker != 1 { row[self.t.link as usize] } else { 0.0 };
        let mut all = u;
        all += k;
        let with = if p < v.src.len() && linker == 0 && !self.p.company[v.src[p].place as usize].is_empty() { row[self.t.with as usize] } else { 0.0 };
        all += with;
        let mut open: Vec<(f64, usize, f64)> = Vec::with_capacity(v.src.len());
        let free = have & !used;
        let mut kinds = vec![self.t.none];
        if k != 0.0 { kinds.push(self.t.link); }
        if with != 0.0 { kinds.push(self.t.with); }
        for (e, mask) in &v.groups[p] {
            let mut mask = mask & free;
            if mask == 0 { continue; }
            let w = row[*e as usize];
            all += w;
            kinds.push(*e);
            let (from, mut total) = (open.len(), 0.0);
            while mask != 0 {
                let i = mask.trailing_zeros() as usize;
                let r = self.p.rate[v.src[i].x as usize];
                open.push((0.0, i, r));
                total += r;
                mask &= mask - 1;
            }
            for o in &mut open[from..] { o.0 = w / total; }
        }
        Steps { none: -(u / all).log2(), link: if k != 0.0 { Some(-(k / all).log2()) } else { None }, with: if with != 0.0 { Some(-(with / all).log2()) } else { None }, to: open.iter().map(|&(w, i, r)| (i, (all / (w * r)).log2())).collect(), all, open: kinds }
    }

    fn encode(&mut self, v: &Verse, offers: &[Vec<Form>], have: Mask) -> Vec<Link> {
        struct State { used: Mask, p: usize, linker: u8, bits: f64, back: usize }
        let start = v.src.len();
        let broken = self.p.broken();
        let mut trail: Vec<(usize, Link)> = vec![(usize::MAX, Link::None)];
        let mut states = vec![State { used: 0, p: start, linker: 0, bits: 0.0, back: 0 }];
        for (word, offer) in v.tgt.iter().zip(offers) {
            let mut new: Vec<(State, usize, Link)> = vec![];
            for s in &states {
                let to = self.steps(v, s.p, s.used, s.linker, have);
                let mut put = |used: Mask, p: usize, linker: u8, bits: f64, link: Link| {
                    match new.iter_mut().find(|n| n.0.used == used && n.0.p == p && n.0.linker == linker) {
                        Some(n) => if bits < n.0.bits { n.0.bits = bits; n.1 = s.back; n.2 = link; },
                        None => new.push((State { used, p, linker, bits, back: 0 }, s.back, link)),
                    }
                };
                put(s.used, s.p, broken, s.bits + to.none + word.price, Link::None);
                if let (Some(k), Some(f)) = (to.link, self.p.linkers.get(&word.id)) { put(s.used, s.p, 1, s.bits + k + f, Link::Between); }
                if let Some(k) = to.with { if let Some(f) = self.p.company[v.src[s.p].place as usize].get(&word.id) { put(s.used, s.p, 0, s.bits + k + f, Link::With); } }
                for (n, f) in offer.iter().enumerate() {
                    if s.used >> f.i & 1 == 1 { continue; }
                    let mut now = s.used | 1 << f.i;
                    let mut form = f.bits;
                    if self.p.joins {
                        let got = f.got.iter().fold(0, |m: Mask, g| m | 1 << g.0);
                        if now & got != 0 || may(self.p, v, f.i, now, false) & got != got { continue; }
                        form += self.alone(v, now, f.i, got);
                        now |= got;
                    }
                    put(now, f.i, 0, s.bits + to.at(f.i) + form, Link::To(n));
                }
            }
            if new.len() > self.beam {
                let place = |p: usize| if p == start { -1 } else { p as i64 };
                new.sort_by(|a, b| a.0.bits.partial_cmp(&b.0.bits).unwrap().then(a.0.used.cmp(&b.0.used)).then(place(a.0.p).cmp(&place(b.0.p))).then(a.0.linker.cmp(&b.0.linker)));
                new.truncate(self.beam);
            }
            states = new.into_iter().map(|(mut s, back, link)| { trail.push((back, link)); s.back = trail.len() - 1; s }).collect();
        }
        let mut best = &states[0];
        for s in &states { if s.bits < best.bits { best = s; } }
        let (mut at, mut out) = (best.back, vec![]);
        while at != 0 { out.push(trail[at].1); at = trail[at].0; }
        out.reverse();
        out
    }
}

/// What one share of the verses counts for.
#[derive(Default)]
struct Counts {
    open: HashMap<(usize, u32), f64>,
    events: HashMap<(usize, u32), u64>, rows: HashMap<(u32, usize), (u64, f64)>, hows: HashMap<(u32, usize), u64>, edges: HashMap<(usize, u32, String), u64>, mids: HashMap<(usize, String, String), u64>, linkers: HashMap<u32, u64>,
    bits: [f64; 3], left: Vec<(usize, Vec<usize>, Vec<usize>)>, between: HashMap<u32, u64>, forms: HashMap<(u32, u32, u32), u64>, beside: HashMap<(usize, u32, String), u64>,
    company: HashMap<(u32, u32), (u64, f64)>, after: HashMap<(u32, u32), u64>,
    joined: HashMap<(u32, usize), (u64, f64)>, held: HashMap<(String, String, String), u64>,
}
const NOTHING: usize = usize::MAX;       // in `joined`: a small word that was free and not carried

fn pass(t: &Text, p: &Prices, beam: usize, part: usize, parts: usize) -> Counts {
    let detail = p.mode == Mode::True;
    let mut r = Reader { t, p, rests: HashMap::new(), beam };
    let mut c = Counts::default();
    for n in (part..t.verses.len()).step_by(parts) {
        let v = &t.verses[n];
        let have = v.src.iter().enumerate().filter(|(_, w)| !p.rows[w.x as usize].is_empty()).fold(0, |m: Mask, (i, _)| m | 1 << i);
        let offers = r.offers(v);
        let links = r.encode(v, &offers, have);
        let (mut used, mut at, mut linker, mut beside): (Mask, usize, u8, bool) = (0, v.src.len(), 0, false);
        let (mut plain, mut step, mut form) = (0.0, 0.0, 0.0);
        for (k, (word, link)) in v.tgt.iter().zip(&links).enumerate() {
            let cx = { let m = r.mode(v, at, used).0; m + (m > 0 && linker == 1) as usize };
            let now = r.steps(v, at, used, linker, have);
            for e in &now.open { *c.open.entry((cx, *e)).or_default() += 1.0 / now.all; }
            let to = Some(now);
            match *link {
                Link::None => { if detail && beside { *c.after.entry((v.src[at].place, word.id)).or_default() += 1; } *c.events.entry((cx, t.none)).or_default() += 1; linker = p.broken(); beside = false;
                    if let Some(s) = &to { plain += word.price; step += s.none; } }
                Link::Between => { *c.events.entry((cx, t.link)).or_default() += 1; *c.linkers.entry(word.id).or_default() += 1; linker = 1;
                    if let Some(s) = &to { step += s.link.expect("a linker that may stand here"); form += p.linkers[&word.id]; } }
                Link::With => { let k = v.src[at].place; *c.events.entry((cx, t.with)).or_default() += 1; linker = 0;
                    let s = to.as_ref().expect("the steps"); let (a, b) = (s.with.expect("company that may stand here"), p.company[k as usize][&word.id]);
                    let row = c.company.entry((k, word.id)).or_default(); row.0 += 1; row.1 += s.none + word.price - a - b;
                    step += a; form += b; }
                Link::To(o) => {
                    let f = &offers[k][o];
                    let w = &v.src[f.i];
                    let e = v.groups[at].iter().find(|g| g.1 >> f.i & 1 == 1).expect("a way to this word").0;
                    *c.events.entry((cx, e)).or_default() += 1;
                    let row = c.rows.entry((w.x, f.stem)).or_default();
                    row.0 += 1;
                    if let Some(s) = &to {
                        // the same sums in the same order as `count` and `price_of` of model.py
                        let stem_how = p.rows[w.x as usize][f.stem].2 + p.hows[w.cat as usize][f.how];
                        let (mut whole, mut own) = (stem_how + f.pieces, vec![]);
                        for (side, e, m) in &f.marks { let b = r.rest(*side, w.cell, &said(*side, e, m)).0; whole += b; own.push(b); }
                        row.1 += s.none + word.price - s.at(f.i) - whole;
                        step += s.at(f.i);
                        form += stem_how;
                        for b in own { form += b; }
                        if p.joins {
                            let got = f.got.iter().fold(0, |m: Mask, g| m | 1 << g.0);
                            let mut free = may(p, v, f.i, used | 1 << f.i, false) & !(used | 1 << f.i) & !got;
                            while free != 0 {
                                let j = free.trailing_zeros() as usize; free &= free - 1;
                                if let Some((_, b)) = &p.joined[v.src[j].x as usize] { let e = c.joined.entry((v.src[j].x, NOTHING)).or_default(); e.0 += 1; e.1 -= b; form += b; }
                            }
                            form += f.pieces;
                            if !f.got.is_empty() {       // against the cheapest way without these pieces
                                let other = offers[k].iter().filter(|o| o.i == f.i && o.got.is_empty()).map(|o| s.at(f.i) + o.bits).fold(s.none + word.price, f64::min);
                                for (j, q) in &f.got { let e = c.joined.entry((v.src[*j].x, *q)).or_default(); e.0 += 1; e.1 += (other - s.at(f.i) - whole) / f.got.len() as f64; }
                            }
                            used |= got;
                        }
                    }
                    *c.hows.entry((w.cat, f.how)).or_default() += 1;
                    for (side, e, m) in &f.marks {
                        *c.edges.entry((*side, w.cell, e.clone())).or_default() += 1;
                        *c.mids.entry((*side, t.family[w.cell as usize].clone(), m.clone())).or_default() += 1;
                        if detail { *c.beside.entry((*side, w.cell, said(*side, e, m))).or_default() += 1; }
                    }
                    if detail { *c.forms.entry((w.x, word.id, w.cell)).or_default() += 1; }
                    used |= 1 << f.i; at = f.i; linker = 0; beside = true;
                }
            }
        }
        if detail {
            for (sum, x) in c.bits.iter_mut().zip([plain, step, form]) { *sum += x; }
            let place = |k: usize| if let Link::To(o) = links[k] { Some(offers[k][o].i) } else { None };
            let open = (0..links.len()).filter(|&k| links[k] == Link::None).collect();
            let mut taken: Vec<usize> = (0..links.len()).filter_map(place).collect();
            for (k, l) in links.iter().enumerate() { if let Link::To(o) = l { taken.extend(offers[k][*o].got.iter().map(|g| g.0)); } }
            taken.sort();
            if t.holds { held(t, p, v, &links, &offers, &taken, &mut c.held); }
            c.left.push((n, open, taken));
            for a in 1..links.len().saturating_sub(1) {
                if let (Link::None, Some(x), Some(y)) = (links[a], place(a - 1), place(a + 1)) {
                    if v.src[x].owners.contains(&y) || v.src[x].owned == y as i32 { *c.between.entry(v.tgt[a].id).or_default() += 1; }
                }
            }
        }
    }
    c
}

/// `held` of run.py: the letters at the ends of linked words, for each small source word near by that is free, and for all words of their family.
fn held(t: &Text, p: &Prices, v: &Verse, links: &[Link], offers: &[Vec<Form>], taken: &[usize], out: &mut HashMap<(String, String, String), u64>) {
    let mut said: Mask = 0;
    for (k, link) in links.iter().enumerate() {
        let Link::To(o) = link else { continue };
        let f = &offers[k][*o];
        let now = said;
        said |= f.got.iter().fold(1 << f.i, |m: Mask, g| m | 1 << g.0);
        let mut bare = t.words.all[v.tgt[k].id as usize].as_str();
        for (j, q) in &f.got {
            let (side, letters, _) = &p.joined[v.src[*j].x as usize].as_ref().expect("a word that is carried").0[*q];
            bare = if *side == 1 { &bare[letters.len()..] } else { &bare[..bare.len() - letters.len()] };
        }
        let at: Vec<usize> = bare.char_indices().map(|c| c.0).chain([bare.len()]).collect();
        let n = at.len() - 1;
        let most = 3.min(n.saturating_sub(2));
        let ends: Vec<String> = [String::new()].into_iter().chain((1..=most).map(|a| format!("front:{}", &bare[..at[a]]))).chain((1..=most).map(|a| format!("end:{}", &bare[at[n - a]..]))).collect();
        let fam = &t.family[v.src[f.i].cell as usize];
        for e in &ends { *out.entry((format!("~{fam}"), String::new(), e.clone())).or_default() += 1; }
        for (mark, all) in [("", false), ("*", true)] {      // "*x": where any word near by may carry x
        let may = may(p, v, f.i, now, all);
        let mut xs: Vec<u32> = (0..v.src.len()).filter(|j| may >> j & 1 == 1 && !taken.contains(j)).map(|j| v.src[j].x).collect();
        xs.sort(); xs.dedup();
        for x in xs { for e in &ends { *out.entry((format!("{mark}{}", t.lexemes.all[x as usize]), fam.clone(), e.clone())).or_default() += 1; } }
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
    left: Vec<(usize, Vec<usize>, Vec<usize>)>, between: HashMap<u32, u64>, forms: HashMap<(u32, u32, u32), u64>, beside: HashMap<(usize, u32, String), u64>, after: HashMap<(u32, u32), u64>, held: BTreeMap<(String, String, String), u64>,
}
fn put(t: &mut Table, a: String, b: String, n: u64) { *t.entry(a).or_default().entry(b).or_default() += n; }

fn reading(t: &Text, s: &State, mode: Mode, beam: usize, parts: usize) -> Reading {
    let p = prices(s, mode, t);
    let all: Vec<Counts> = std::thread::scope(|on| { let jobs: Vec<_> = (0..parts).map(|k| { let p = &p; on.spawn(move || pass(t, p, beam, k, parts)) }).collect(); jobs.into_iter().map(|j| j.join().expect("a reader")).collect() });
    let mut r = Reading::default();
    for c in all {      // in the order of the parts, as the sums of floats hang on it
        for ((a, e), n) in c.events { put(&mut r.to.events, context_name(t, a), t.events.all[e as usize].clone(), n); }
        for ((a, e), b) in c.open { *r.open.entry((context_name(t, a), t.events.all[e as usize].clone())).or_default() += b; }
        for ((x, k), (n, saved)) in c.rows {
            let key = (t.lexemes.all[x as usize].clone(), p.rows[x as usize][k].0.clone());
            put(&mut r.to.rows, key.0.clone(), key.1.clone(), n);
            *r.saved.entry(key).or_default() += saved;
        }
        for ((a, h), n) in c.hows { put(&mut r.to.hows, t.cats.all[a as usize].clone(), WAYS[h].into(), n); }
        for ((h, a, e), n) in c.edges { put(&mut r.to.edges, format!("{}|{}", WAYS[h], t.cells.all[a as usize]), e, n); }
        for ((h, f, m), n) in c.mids { put(&mut r.to.mids, format!("{}|{f}", WAYS[h]), m, n); }
        for (w, n) in c.linkers { *r.to.linkers.entry(t.words.all[w as usize].clone()).or_default() += n; }
        for ((k, w), (n, saved)) in c.company {
            let (k, w) = (t.places.all[k as usize].clone(), t.words.all[w as usize].clone());
            put(&mut r.to.company, k.clone(), w.clone(), n);
            *r.saved.entry((format!("@{k}"), w)).or_default() += saved;
        }
        for ((x, q), (n, saved)) in c.joined {
            let (lexeme, piece) = (t.lexemes.all[x as usize].clone(), if q == NOTHING { String::new() } else { let (side, letters, _) = &p.joined[x as usize].as_ref().expect("a piece").0[q]; format!("{}{}:{letters}", WAYS[*side], if p.wide[x as usize] { "*" } else { "" }) });
            put(&mut r.to.joined, lexeme.clone(), piece.clone(), n);
            *r.saved.entry((format!("+{lexeme}"), piece)).or_default() += saved;
        }
        for (k, n) in c.held { *r.held.entry(k).or_default() += n; }
        for (k, n) in c.after { *r.after.entry(k).or_default() += n; }
        for (a, b) in r.bits.iter_mut().zip(c.bits) { *a += b; }
        r.left.extend(c.left);
        for (k, n) in c.between { *r.between.entry(k).or_default() += n; }
        for (k, n) in c.forms { *r.forms.entry(k).or_default() += n; }
        for (k, n) in c.beside { *r.beside.entry(k).or_default() += n; }
    }
    r.left.sort();
    r
}

/// The state one trial reading leads to; read strictly, rows that save less than they cost are gone.
fn trial(t: &Text, s: &State, mode: Mode, beam: usize, parts: usize) -> State {
    let Reading { mut to, saved, open, .. } = reading(t, s, mode, beam, parts);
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
            own.retain(|w, _| saved[&(format!("@{k}"), w.clone())] >= cost);
            !own.is_empty()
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
     sum(s.mids.values().flat_map(|own| own.keys().filter(|m| !m.is_empty()).map(move |m| (chars(m) + 1.0) * letter() + size(uses(own))))),
     sum(s.linkers.iter().map(|_| words + size(between))),
     sum(s.events.iter().map(|e| (0, e)).chain(s.hows.iter().map(|h| (1, h))).map(|(k, (c, own))| own.len() as f64 * match s.given.get(&format!("{}|{c}", TABLES[k])) {
         Some(&weight) => 0.5 * (uses(own) as f64 / weight as f64).max(1.0).log2(),
         None => size(uses(own)) + 3.0 })) + (3 * (t.habits[0].len() + t.habits[1].len())) as f64,
     sum(s.company.values().flat_map(|own| own.keys().map(move |_| NAME + words + size(uses(own))))),
     sum(s.joined.values().flat_map(|own| own.iter().filter(|e| !e.0.is_empty()).map(|(piece, n)| joined_cost(piece.split_once(':').expect("side:letters").1, *n))))]
}

struct Read { of: State, kit: [f64; 7], total: f64, got: Reading }
fn read(t: &Text, of: State, beam: usize, parts: usize) -> Read {
    let got = reading(t, &of, Mode::True, beam, parts);
    let kit = kit_bits(&of, t);
    Read { total: sum(kit.iter().chain(&got.bits).copied()), of, kit, got }
}

/// `settle` of run.py: flat prices first, then cooler ones, then strict; the best of the last ones.
fn settle(t: &Text, mut s: State, hot: bool, beam: usize, parts: usize) -> Read {
    let way: &[Mode] = if hot { &[Mode::Soft(0.9), Mode::Soft(0.6), Mode::Soft(0.3), Mode::Soft(0.1), Mode::StrictRows, Mode::Strict] } else { &[Mode::Soft(0.3), Mode::Soft(0.1), Mode::Strict] };
    for m in way { s = trial(t, &s, *m, beam, parts); }
    let mut best = read(t, s.clone(), beam, parts);
    for _ in 0..3 {
        s = trial(t, &s, Mode::Strict, beam, parts);
        let new = read(t, s.clone(), beam, parts);
        if new.total >= best.total { break; }
        best = new;
    }
    best
}

fn tell_state(s: &State, name: &str, out: &mut impl Write) -> io::Result<()> {
    for (kind, t) in [("rows", &s.rows), ("events", &s.events), ("hows", &s.hows), ("edges", &s.edges), ("mids", &s.mids), ("company", &s.company), ("joined", &s.joined)] {
        for (a, own) in t { for (b, n) in own { writeln!(out, "{name}\t{kind}\t{a}\t{b}\t{n}")?; } }
    }
    for (w, n) in &s.linkers { writeln!(out, "{name}\tlinkers\t{w}\t{n}")?; }
    for (k, w) in &s.given { writeln!(out, "{name}\tgiven\t{k}\t{w}")?; }
    Ok(())
}

fn tell(t: &Text, r: &Read, out: &mut impl Write) -> io::Result<()> {
    tell_state(&r.of, "state", out)?;
    tell_state(&r.got.to, "count", out)?;
    for ((x, s), b) in &r.got.saved { writeln!(out, "saved\t{x}\t{s}\t{b:?}")?; }
    for ((a, e), b) in &r.got.open { writeln!(out, "open\t{a}\t{e}\t{b:?}")?; }
    writeln!(out, "bits\t{}", r.kit.iter().chain(&r.got.bits).chain([&r.total]).map(|b| format!("{b:?}")).collect::<Vec<_>>().join("\t"))?;
    for (n, open, used) in &r.got.left { writeln!(out, "left\t{n}\t{}\t{}", list(open), list(used))?; }
    for (w, n) in &r.got.between { writeln!(out, "between\t{}\t{n}", t.words.all[*w as usize])?; }
    for ((x, w, a), n) in &r.got.forms { writeln!(out, "forms\t{}\t{}\t{}\t{n}", t.lexemes.all[*x as usize], t.words.all[*w as usize], t.cells.all[*a as usize])?; }
    for ((k, w), n) in &r.got.after { writeln!(out, "after\t{}\t{}\t{n}", t.places.all[*k as usize], t.words.all[*w as usize])?; }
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
    let mut pair: HashMap<(u32, u32), (u32, f64, f64)> = HashMap::new();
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
    let mut at: HashMap<u32, usize> = HashMap::new();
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
            "read" => tell(&t, &read(&t, state(&mut from), beam, parts), &mut out)?,
            "settle" => tell(&t, &settle(&t, state(&mut from), job[1] == "hot", beam, parts), &mut out)?,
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
