//! The kit engine's solver, for speed only. engine.py (Run.solve, Run._pick) is the reference: this program gives the same
//! bindings in the same order for the bodies it knows, and says "X" for a body it does not know (Python then solves it).
//! It knows nothing of any language: it reads the text, the ties and the source words as numbers and letters, and bodies
//! in the kit language.
//!
//! Commands on standard input, one per line, answered by one line on standard output:
//!   TEXT <file>     the units (U letters book chapter verse), the source words (G id field=value ...), the source words
//!                   by verse (V book chapter verse id ...), settings (S min_stem written_often evidence_link_sureness)
//!   STATE <file>    the ties as they stand now: T unit source-word sureness-or-minus ; R source-word unit ... (the ties back)
//!   SOLVE <queries> <out>   queries: per body one line  id <tab> holes "var lo hi;..." <tab> the atoms as one S-expression list
//!                   out: per body  "Q id var var ..." then one line per answer (values in that order; a unit as #n), then "E id n",
//!                   or "X id reason" for a body with something not known here
use std::collections::{HashMap, HashSet, BTreeSet};
use std::fs::File;
use std::io::{self, BufRead, BufReader, BufWriter, Write};

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug)]
enum V { U(u32), S(u32) }

#[derive(Default)]
struct Names { map: HashMap<String, u32>, strs: Vec<String> }
impl Names {
    fn id(&mut self, s: &str) -> u32 {
        if let Some(&i) = self.map.get(s) { return i; }
        let i = self.strs.len() as u32; self.strs.push(s.to_string()); self.map.insert(s.to_string(), i); i
    }
    fn find(&self, s: &str) -> Option<u32> { self.map.get(s).copied() }
    fn get(&self, i: u32) -> &str { &self.strs[i as usize] }
}

#[derive(Debug, Clone)]
enum Sx { A(String), L(Vec<Sx>) }
fn parse(s: &str) -> Result<Sx, String> {
    let mut stack: Vec<Vec<Sx>> = vec![vec![]]; let mut cur = String::new();
    let flush = |cur: &mut String, stack: &mut Vec<Vec<Sx>>| { if !cur.is_empty() { stack.last_mut().unwrap().push(Sx::A(std::mem::take(cur))); } };
    for c in s.chars() {
        match c {
            '(' => { flush(&mut cur, &mut stack); stack.push(vec![]); }
            ')' => { flush(&mut cur, &mut stack); let l = stack.pop().ok_or("unbalanced")?; stack.last_mut().ok_or("unbalanced")?.push(Sx::L(l)); }
            c if c.is_whitespace() => flush(&mut cur, &mut stack),
            c => cur.push(c),
        }
    }
    flush(&mut cur, &mut stack);
    if stack.len() != 1 || stack[0].len() != 1 { return Err("not one list".into()); }
    Ok(stack.pop().unwrap().pop().unwrap())
}

#[derive(Clone, Debug)]
enum T { Var(usize), Const(u32) }       // a constant: the text of the atom, as Python's str() of it
#[derive(Clone, Debug)]
enum SrcV { NoValue, In(bool, Vec<T>), One(T) }
#[derive(Clone, Debug)]
enum Atom {
    Not(Prog), Differs(usize, usize), Written(T, usize), Also(T, T), Sure(usize, usize, u32), Word(usize), Form(usize, T),
    Edge { ends: bool, a: usize, f: T, rest: Option<usize> }, Within { a: usize, b: usize, n: usize }, Tie(usize, usize),
    Src(usize, Vec<(u32, SrcV)>), Verse(usize, usize), Free(usize), Hangs(usize, usize, u32),
}
#[derive(Clone, Debug)]
struct Prog { atoms: Vec<Atom>, masks: Vec<u64> }      // masks: the variables of each atom (also those inside)

struct Unit { chars: Vec<char>, sid: u32, verse: u32 }
#[derive(Default)]
struct Ctx {
    names: Names, units: Vec<Unit>, by_letters: HashMap<u32, Vec<u32>>, src: HashMap<u32, HashMap<u32, u32>>, byverse: HashMap<u32, Vec<u32>>,
    ties: Vec<Vec<u32>>, trev: HashMap<u32, Vec<u32>>, tsure: HashMap<(u32, u32), u32>,
    min_stem: usize, written_often: usize, evidence: u32,
    piece: HashMap<(bool, u32), Vec<u32>>, also: HashMap<(usize, usize), HashMap<u32, Vec<u32>>>,
    vars: Vec<String>, holes: HashMap<usize, (usize, usize)>,
}

fn is_var(s: &str) -> bool { s.starts_with('?') }

impl Ctx {
    fn var(&mut self, s: &str) -> usize {
        if let Some(i) = self.vars.iter().position(|x| x == s) { return i; }
        self.vars.push(s.to_string()); self.vars.len() - 1
    }
    fn term(&mut self, x: &Sx) -> Result<T, String> {
        match x { Sx::A(s) if is_var(s) => Ok(T::Var(self.var(s))), Sx::A(s) => Ok(T::Const(self.names.id(s))), _ => Err("a list where a value stands".into()) }
    }
    fn onlyvar(&mut self, x: &Sx) -> Result<usize, String> {
        match x { Sx::A(s) if is_var(s) => Ok(self.var(s)), _ => Err("a constant where only a variable is known here".into()) }
    }
    fn compile(&mut self, list: &[Sx]) -> Result<Prog, String> {
        let mut atoms = vec![]; let mut masks = vec![];
        for x in list {
            let a = match x { Sx::L(a) if !a.is_empty() => a, _ => return Err("an atom that is no list".into()) };
            let op = match &a[0] { Sx::A(s) => s.as_str(), _ => return Err("an atom without a name".into()) };
            let need = |n: usize| if a.len() < n { Err(format!("{op}: too few parts")) } else { Ok(()) };
            let at = match op {
                "not" => Atom::Not(self.compile(&a[1..])?),
                "differs" => { need(3)?; Atom::Differs(self.onlyvar(&a[1])?, self.onlyvar(&a[2])?) }
                "written" => { need(3)?; let n = match &a[2] { Sx::A(s) if s == "often" => self.written_often, Sx::A(s) => s.parse::<usize>().map_err(|_| "written: no number")?, _ => return Err("written".into()) }; Atom::Written(self.term(&a[1])?, n) }
                "also" => { need(3)?; let f = self.term(&a[2])?; if let T::Const(c) = &f { if self.names.get(*c).parse::<i64>().is_ok() { return Err("also: a form number".into()); } } Atom::Also(self.term(&a[1])?, f) }
                "sure" => { need(4)?; let n = match &a[3] { Sx::A(s) if s == "evidence" => self.evidence, Sx::A(s) => s.parse::<u32>().map_err(|_| "sure: no number")?, _ => return Err("sure".into()) }; Atom::Sure(self.onlyvar(&a[1])?, self.onlyvar(&a[2])?, n) }
                "word" => { need(2)?; Atom::Word(self.onlyvar(&a[1])?) }
                "form" => { need(3)?; let f = self.term(&a[2])?; if let T::Const(c) = &f { if self.names.get(*c).parse::<i64>().is_ok() { return Err("form: a form number".into()); } } Atom::Form(self.onlyvar(&a[1])?, f) }
                "starts" | "ends" => { need(3)?; let f = self.term(&a[2])?; if let T::Const(c) = &f { if self.names.get(*c).parse::<i64>().is_ok() { return Err("a form number".into()); } }
                    let rest = if a.len() > 3 { Some(self.onlyvar(&a[3])?) } else { None }; Atom::Edge { ends: op == "ends", a: self.onlyvar(&a[1])?, f, rest } }
                "next" => { need(3)?; Atom::Within { a: self.onlyvar(&a[1])?, b: self.onlyvar(&a[2])?, n: 1 } }
                "within" => { need(4)?; let n = match &a[3] { Sx::A(s) => s.parse::<usize>().map_err(|_| "within: no number")?, _ => return Err("within".into()) }; Atom::Within { a: self.onlyvar(&a[1])?, b: self.onlyvar(&a[2])?, n } }
                "tie" => { need(3)?; Atom::Tie(self.onlyvar(&a[1])?, self.onlyvar(&a[2])?) }
                "verse" => { need(3)?; Atom::Verse(self.onlyvar(&a[1])?, self.onlyvar(&a[2])?) }
                "hangs" => { need(3)?; let (g, h) = (self.onlyvar(&a[1])?, self.onlyvar(&a[2])?); Atom::Hangs(g, h, self.names.id("76")) }
                "free" => { need(2)?; Atom::Free(self.onlyvar(&a[1])?) }
                "src" => { need(2)?; let g = self.onlyvar(&a[1])?; let mut specs = vec![];
                    for v in &a[2..] {
                        let v = match v { Sx::L(v) if v.len() == 2 => v, _ => return Err("src: a part that is no pair".into()) };
                        let f = match &v[0] { Sx::A(s) => self.names.id(s), _ => return Err("src: field".into()) };
                        let sv = match &v[1] {
                            Sx::A(s) if s == "none" => SrcV::NoValue,
                            Sx::L(l) if !l.is_empty() => { let head = match &l[0] { Sx::A(s) => s.clone(), _ => return Err("src: list".into()) };
                                let mut ts = vec![]; for y in &l[1..] { ts.push(self.term(y)?); } SrcV::In(head == "in", ts) }
                            y => SrcV::One(self.term(y)?),
                        };
                        specs.push((f, sv));
                    }
                    Atom::Src(g, specs) }
                other => return Err(format!("relation {other}")),
            };
            masks.push(self.mask(&at)); atoms.push(at);
        }
        if atoms.len() > 60 || self.vars.len() > 60 { return Err("too long".into()); }
        Ok(Prog { atoms, masks })
    }
    fn mask(&self, a: &Atom) -> u64 {
        let t = |x: &T| if let T::Var(v) = x { 1u64 << v } else { 0 };
        match a {
            Atom::Not(p) => p.masks.iter().fold(0, |m, x| m | x), Atom::Differs(x, y) => 1 << x | 1 << y, Atom::Written(x, _) => t(x), Atom::Also(x, y) => t(x) | t(y),
            Atom::Sure(x, y, _) => 1 << x | 1 << y, Atom::Word(x) => 1 << x, Atom::Form(x, f) => 1 << x | t(f),
            Atom::Edge { a, f, rest, .. } => 1 << a | t(f) | rest.map_or(0, |r| 1 << r), Atom::Within { a, b, .. } => 1 << a | 1 << b, Atom::Tie(x, y) => 1 << x | 1 << y,
            Atom::Src(g, specs) => specs.iter().fold(1 << g, |m, (_, s)| m | match s { SrcV::NoValue => 0, SrcV::In(_, ts) => ts.iter().fold(0, |m, x| m | t(x)), SrcV::One(x) => t(x) }),
            Atom::Verse(x, y) => 1 << x | 1 << y, Atom::Free(x) => 1 << x, Atom::Hangs(x, y, _) => 1 << x | 1 << y,
        }
    }
    /// The cost of evaluating an atom now; None = not yet possible. As engine.py Run._pick.
    fn ready(&self, a: &Atom, mask: u64, bound: u64, later: u64) -> Option<u8> {
        let b = |v: usize| bound >> v & 1 == 1; let bt = |x: &T| match x { T::Var(v) => b(*v), _ => true };
        let all = || mask & !bound == 0;
        match a {
            Atom::Not(_) => if mask & !bound & later == 0 { Some(0) } else { None },
            Atom::Also(s, f) => if bt(s) && !bt(f) { Some(2) } else if all() { Some(0) } else { None },
            Atom::Written(..) | Atom::Sure(..) | Atom::Differs(..) => if all() { Some(0) } else { None },
            Atom::Word(x) => Some(if b(*x) { 0 } else { 6 }),
            Atom::Form(x, f) => if b(*x) { Some(0) } else if bt(f) { Some(2) } else { None },
            Atom::Edge { a, f, .. } => if b(*a) { Some(if bt(f) { 0 } else { 2 }) } else if bt(f) { Some(3) } else { None },
            Atom::Within { a, b: y, .. } => if b(*a) || b(*y) { Some(1) } else { None },
            Atom::Tie(x, y) => Some(if b(*x) || b(*y) { 1 } else { 5 }),
            Atom::Src(g, _) | Atom::Free(g) | Atom::Hangs(g, _, _) => if b(*g) { Some(1) } else { None },
            Atom::Verse(x, _) => if b(*x) { Some(2) } else { None },
        }
    }
    fn text_of(&mut self, v: V) -> u32 { match v { V::S(s) => s, V::U(u) => self.names.id(&u.to_string()) } }
    fn val(&self, x: &T, env: &[Option<V>]) -> V { match x { T::Var(v) => env[*v].unwrap(), T::Const(c) => V::S(*c) } }

    /// All ways to hold the atoms left (rem) with what is bound; emit returns false to stop. Returns false when stopped.
    fn solve(&mut self, p: &Prog, rem: u64, env: &mut Vec<Option<V>>, emit: &mut dyn FnMut(&mut Ctx, &[Option<V>]) -> bool) -> bool {
        if rem == 0 { return emit(self, env); }
        let bound = env.iter().enumerate().fold(0u64, |m, (i, v)| if v.is_some() { m | 1 << i } else { m });
        let mut best: Option<(u8, usize)> = None;
        for n in 0..p.atoms.len() {
            if rem >> n & 1 == 0 { continue; }
            let later = (0..p.atoms.len()).filter(|&o| o != n && rem >> o & 1 == 1).fold(0u64, |m, o| m | p.masks[o]);
            if let Some(c) = self.ready(&p.atoms[n], p.masks[n], bound, later) { if best.map_or(true, |b| c < b.0) { best = Some((c, n)); } }
        }
        let n = match best { Some(b) => b.1, None => panic!("cannot order") };
        let rest = rem & !(1u64 << n);
        macro_rules! go { () => { if !self.solve(p, rest, env, emit) { return false; } } }
        // bind a variable (or check it, when bound), go on, and take the binding back
        macro_rules! with { ($v:expr, $val:expr, $body:block) => {{ let v = $v; let x = $val; match env[v] { Some(y) => { if y == x $body } None => { env[v] = Some(x); let keep = (|| -> bool { $body; true })(); env[v] = None; if !keep { return false; } } } }} }
        match &p.atoms[n] {
            Atom::Not(sub) => {
                let mut found = false; let full = if sub.atoms.len() == 64 { !0 } else { (1u64 << sub.atoms.len()) - 1 };
                self.solve(sub, full, env, &mut |_, _| { found = true; false });
                if !found { go!(); }
            }
            Atom::Differs(x, y) => { if env[*x] != env[*y] { go!(); } }
            Atom::Written(x, k) => { let c = match self.val(x, env) { V::S(s) => self.by_letters.get(&s).map_or(0, |l| l.len()), V::U(_) => 0 }; if c >= *k { go!(); } }
            Atom::Sure(a, g, k) => { if let (Some(V::U(i)), Some(V::S(gg))) = (env[*a], env[*g]) { if *self.tsure.get(&(i, gg)).unwrap_or(&1) >= *k { go!(); } } else if 1 >= *k { go!(); } }
            Atom::Word(a) => {
                if env[*a].is_some() { go!(); } else { for i in 0..self.units.len() as u32 { env[*a] = Some(V::U(i)); let k = self.solve(p, rest, env, emit); env[*a] = None; if !k { return false; } } }
            }
            Atom::Form(a, f) => {
                let hole = matches!(f, T::Var(v) if env[*v].is_none());
                if hole {
                    if let (Some(V::U(i)), T::Var(fv)) = (env[*a], f) { let u = &self.units[i as usize]; if !u.chars.is_empty() { let sid = u.sid; env[*fv] = Some(V::S(sid)); let k = self.solve(p, rest, env, emit); env[*fv] = None; if !k { return false; } } }
                } else {
                    let l = match self.val(f, env) { V::S(s) => s, V::U(_) => return true };
                    match env[*a] {
                        Some(V::U(i)) => { if self.units[i as usize].sid == l { go!(); } }
                        Some(_) => {}
                        None => { let cand = self.by_letters.get(&l).cloned().unwrap_or_default(); for i in cand { env[*a] = Some(V::U(i)); let k = self.solve(p, rest, env, emit); env[*a] = None; if !k { return false; } } }
                    }
                }
            }
            Atom::Edge { ends, a, f, rest: rv } => {
                let hole = matches!(f, T::Var(v) if env[*v].is_none());
                if hole {
                    let (i, fv) = match (env[*a], f) { (Some(V::U(i)), T::Var(fv)) => (i as usize, *fv), _ => return true };
                    let (lo, hi) = *self.holes.get(&fv).unwrap_or(&(1, 4)); let len = self.units[i].chars.len();
                    for k in lo..=hi {
                        if len < k + self.min_stem { break; }
                        let (pc, sc): (String, String) = { let c = &self.units[i].chars; if *ends { (c[len - k..].iter().collect(), c[..len - k].iter().collect()) } else { (c[..k].iter().collect(), c[k..].iter().collect()) } };
                        let pid = self.names.id(&pc); env[fv] = Some(V::S(pid));
                        let keep = match rv {
                            Some(r) => { let sid = self.names.id(&sc); match env[*r] { Some(y) => if y == V::S(sid) { self.solve(p, rest, env, emit) } else { true }, None => { env[*r] = Some(V::S(sid)); let k2 = self.solve(p, rest, env, emit); env[*r] = None; k2 } } }
                            None => self.solve(p, rest, env, emit),
                        };
                        env[fv] = None; if !keep { return false; }
                    }
                } else {
                    let l = match self.val(f, env) { V::S(s) => s, V::U(_) => return true };
                    let lc: Vec<char> = self.names.get(l).chars().collect(); let k = lc.len();
                    let cand: Vec<u32> = match env[*a] { Some(V::U(i)) => vec![i], Some(_) => vec![], None => self.pieces(*ends, l, &lc) };
                    let was = env[*a];
                    for i in cand {
                        let sc: Option<String> = { let c = &self.units[i as usize].chars; let len = c.len();
                            if len > k && (if *ends { c[len - k..] == lc[..] } else { c[..k] == lc[..] }) { Some(if *ends { c[..len - k].iter().collect() } else { c[k..].iter().collect() }) } else { None } };
                        let sc = match sc { Some(s) => s, None => continue };
                        env[*a] = Some(V::U(i));
                        let keep = match rv {
                            Some(r) => { let sid = self.names.id(&sc); match env[*r] { Some(y) => if y == V::S(sid) { self.solve(p, rest, env, emit) } else { true }, None => { env[*r] = Some(V::S(sid)); let k2 = self.solve(p, rest, env, emit); env[*r] = None; k2 } } }
                            None => self.solve(p, rest, env, emit),
                        };
                        env[*a] = was; if !keep { return false; }
                    }
                }
            }
            Atom::Also(s, f) => {
                let hole = matches!(f, T::Var(v) if env[*v].is_none());
                if hole {
                    let fv = if let T::Var(v) = f { *v } else { unreachable!() };
                    let (lo, hi) = *self.holes.get(&fv).unwrap_or(&(1, 4));
                    let stem = match self.val(s, env) { V::S(x) => x, V::U(_) => return true };
                    let qs = self.also_of(lo, hi, stem);
                    for q in qs { env[fv] = Some(V::S(q)); let k = self.solve(p, rest, env, emit); env[fv] = None; if !k { return false; } }
                } else {
                    let (x, y) = (self.val(s, env), self.val(f, env));
                    if let (V::S(x), V::S(y)) = (x, y) { let w = format!("{}{}", self.names.get(x), self.names.get(y)); if self.names.find(&w).map_or(false, |id| self.by_letters.contains_key(&id)) { go!(); } }
                }
            }
            Atom::Within { a, b, n: k } => {
                match (env[*a], env[*b]) {
                    (Some(V::U(i)), bb) => { let vs = self.units[i as usize].verse; let end = std::cmp::min(i as usize + k + 1, self.units.len());
                        for j in i as usize + 1..end { if self.units[j].verse != vs { break; } match bb { Some(y) => { if y == V::U(j as u32) { go!(); } } None => { env[*b] = Some(V::U(j as u32)); let k2 = self.solve(p, rest, env, emit); env[*b] = None; if !k2 { return false; } } } } }
                    (None, Some(V::U(j))) => { let vs = self.units[j as usize].verse; let mut i = j as i64 - 1; let stop = std::cmp::max(j as i64 - *k as i64 - 1, -1);
                        while i > stop { if self.units[i as usize].verse != vs { break; } env[*a] = Some(V::U(i as u32)); let k2 = self.solve(p, rest, env, emit); env[*a] = None; if !k2 { return false; } i -= 1; } }
                    _ => {}
                }
            }
            Atom::Tie(a, g) => {
                match (env[*a], env[*g]) {
                    (Some(V::U(i)), gg) => { let l = self.ties.get(i as usize).cloned().unwrap_or_default(); for x in l { match gg { Some(y) => { if y == V::S(x) { go!(); } } None => { env[*g] = Some(V::S(x)); let k = self.solve(p, rest, env, emit); env[*g] = None; if !k { return false; } } } } }
                    (None, Some(V::S(x))) => { let l = self.trev.get(&x).cloned().unwrap_or_default(); for i in l { env[*a] = Some(V::U(i)); let k = self.solve(p, rest, env, emit); env[*a] = None; if !k { return false; } } }
                    (None, None) => { for i in 0..self.ties.len() { let l = self.ties[i].clone(); for x in l { env[*a] = Some(V::U(i as u32)); env[*g] = Some(V::S(x)); let k = self.solve(p, rest, env, emit); env[*a] = None; env[*g] = None; if !k { return false; } } } }
                    _ => {}
                }
            }
            Atom::Verse(a, g) => {
                if let Some(V::U(i)) = env[*a] { let l = self.byverse.get(&self.units[i as usize].verse).cloned().unwrap_or_default();
                    for x in l { with!(*g, V::S(x), { if !self.solve(p, rest, env, emit) { return false; } }); } }
            }
            Atom::Hangs(g, h, f) => {
                let head = match env[*g] { Some(V::S(x)) => self.src.get(&x).and_then(|w| w.get(f)).copied(), _ => None };
                if let Some(x) = head { if !self.names.get(x).is_empty() { with!(*h, V::S(x), { if !self.solve(p, rest, env, emit) { return false; } }); } }
            }
            Atom::Free(g) => { let tied = match env[*g] { Some(V::S(x)) => self.trev.get(&x).map_or(false, |l| !l.is_empty()), _ => false }; if !tied { go!(); } }
            Atom::Src(g, specs) => {
                let gid = match env[*g] { Some(V::S(x)) => Some(x), _ => None };
                let mut set: Vec<usize> = vec![]; let mut ok = true;
                for (f, sv) in specs {
                    let got: Option<u32> = gid.and_then(|x| self.src.get(&x)).and_then(|w| w.get(f)).copied();
                    match sv {
                        SrcV::NoValue => { let empty = match got { None => true, Some(x) => { let s = self.names.get(x); s.is_empty() || s == "0" } }; if !empty { ok = false; break; } }
                        _ if got.is_none() => { ok = false; break; }
                        SrcV::In(want, ts) => { let gt = got.unwrap(); let mut hit = false;
                            for t in ts { let id = match t { T::Const(c) => *c, T::Var(v) => match env[*v] { Some(x) => self.text_of(x), None => { let nm = self.vars[*v].clone(); self.names.id(&nm) } } }; if id == gt { hit = true; break; } }
                            if hit != *want { ok = false; break; } }
                        SrcV::One(T::Var(v)) => match env[*v] { Some(y) => if y != V::S(got.unwrap()) { ok = false; break; }, None => { env[*v] = Some(V::S(got.unwrap())); set.push(*v); } },
                        SrcV::One(T::Const(c)) => if *c != got.unwrap() { ok = false; break; },
                    }
                }
                let keep = if ok { self.solve(p, rest, env, emit) } else { true };
                for v in set { env[v] = None; }
                if !keep { return false; }
            }
        }
        true
    }
    fn pieces(&mut self, ends: bool, l: u32, lc: &[char]) -> Vec<u32> {
        if !self.piece.contains_key(&(ends, l)) {
            let k = lc.len(); let mut out = vec![];
            for (sid, us) in &self.by_letters { let c = &self.units[us[0] as usize].chars; let _ = sid;
                if c.len() > k && (if ends { c[c.len() - k..] == lc[..] } else { c[..k] == lc[..] }) { out.extend_from_slice(us); } }
            out.sort(); self.piece.insert((ends, l), out);
        }
        self.piece[&(ends, l)].clone()
    }
    fn also_of(&mut self, lo: usize, hi: usize, stem: u32) -> Vec<u32> {
        if !self.also.contains_key(&(lo, hi)) {
            let mut m: HashMap<String, BTreeSet<String>> = HashMap::new();
            for us in self.by_letters.values() { let c = &self.units[us[0] as usize].chars; let len = c.len();
                if len < self.min_stem + lo { continue; }
                for k in lo..=std::cmp::min(hi, len - self.min_stem) { m.entry(c[..len - k].iter().collect()).or_default().insert(c[len - k..].iter().collect()); } }
            let mut out: HashMap<u32, Vec<u32>> = HashMap::new();
            for (st, qs) in m { let sid = self.names.id(&st); let v: Vec<u32> = qs.iter().map(|q| self.names.id(q)).collect(); out.insert(sid, v); }
            self.also.insert((lo, hi), out);
        }
        self.also[&(lo, hi)].get(&stem).cloned().unwrap_or_default()
    }

    fn read_text(&mut self, path: &str) -> io::Result<()> {
        *self = Ctx::default();
        for line in BufReader::new(File::open(path)?).lines() {
            let line = line?; let z: Vec<&str> = line.split('\t').collect();
            match z[0] {
                "S" => { self.min_stem = z[1].parse().unwrap(); self.written_often = z[2].parse().unwrap(); self.evidence = z[3].parse().unwrap(); }
                "U" => { let sid = self.names.id(z[1]); let verse = self.names.id(&format!("{} {} {}", z[2], z[3], z[4])); let i = self.units.len() as u32;
                    self.units.push(Unit { chars: z[1].chars().collect(), sid, verse }); self.by_letters.entry(sid).or_default().push(i); }
                "G" => { let g = self.names.id(z[1]); let mut w = HashMap::new();
                    for kv in &z[2..] { if let Some((k, v)) = kv.split_once('=') { let (k, v) = (self.names.id(k), self.names.id(v)); w.insert(k, v); } }
                    self.src.insert(g, w); }
                "V" => { let v = self.names.id(&format!("{} {} {}", z[1], z[2], z[3])); let l: Vec<u32> = z[4..].iter().map(|g| self.names.id(g)).collect(); self.byverse.insert(v, l); }
                _ => {}
            }
        }
        self.ties = vec![vec![]; self.units.len()]; Ok(())
    }
    fn read_state(&mut self, path: &str) -> io::Result<()> {
        self.ties = vec![vec![]; self.units.len()]; self.trev.clear(); self.tsure.clear();
        for line in BufReader::new(File::open(path)?).lines() {
            let line = line?; let z: Vec<&str> = line.split('\t').collect();
            match z[0] {
                "T" => { let i: u32 = z[1].parse().unwrap(); let g = self.names.id(z[2]); self.ties[i as usize].push(g); }
                "Z" => { let i: u32 = z[1].parse().unwrap(); let g = self.names.id(z[2]); self.tsure.insert((i, g), z[3].parse().unwrap()); }
                "R" => { let g = self.names.id(z[1]); let l: Vec<u32> = z[2..].iter().map(|x| x.parse().unwrap()).collect(); self.trev.insert(g, l); }
                _ => {}
            }
        }
        Ok(())
    }
    fn answer(&mut self, queries: &str, out: &str) -> io::Result<usize> {
        let mut o = BufWriter::new(File::create(out)?); let mut total = 0usize;
        for line in BufReader::new(File::open(queries)?).lines() {
            let line = line?; let z: Vec<&str> = line.splitn(3, '\t').collect();
            if z.len() < 3 { continue; }
            self.vars.clear(); self.holes.clear();
            let prog = parse(z[2]).and_then(|sx| match sx { Sx::L(l) => self.compile(&l), _ => Err("no list".into()) });
            let prog = match prog { Ok(p) => p, Err(e) => { writeln!(o, "X\t{}\t{}", z[0], e)?; continue; } };
            for h in z[1].split(';') { let w: Vec<&str> = h.split(' ').collect(); if w.len() == 3 { let v = self.var(w[0]); self.holes.insert(v, (w[1].parse().unwrap(), w[2].parse().unwrap())); } }
            if self.vars.len() > 60 { writeln!(o, "X\t{}\ttoo many variables", z[0])?; continue; }
            let inside: HashSet<usize> = HashSet::new(); let _ = inside;
            let top = prog.atoms.iter().zip(&prog.masks).filter(|(a, _)| !matches!(a, Atom::Not(_))).fold(0u64, |m, (_, x)| m | x);
            let cols: Vec<usize> = (0..self.vars.len()).filter(|v| top >> v & 1 == 1).collect();
            writeln!(o, "Q\t{}\t{}", z[0], cols.iter().map(|v| self.vars[*v].as_str()).collect::<Vec<_>>().join("\t"))?;
            let mut env: Vec<Option<V>> = vec![None; self.vars.len()]; let mut n = 0usize; let mut buf = String::new();
            let full = (1u64 << prog.atoms.len()) - 1; let mut err: Option<io::Error> = None;
            self.solve(&prog, full, &mut env, &mut |c, e| {
                buf.clear();
                for (k, v) in cols.iter().enumerate() { if k > 0 { buf.push('\t'); } match e[*v] { Some(V::U(u)) => { buf.push('#'); buf.push_str(&u.to_string()); } Some(V::S(s)) => buf.push_str(c.names.get(s)), None => buf.push('\u{1}') } }
                buf.push('\n'); n += 1;
                if let Err(x) = o.write_all(buf.as_bytes()) { err = Some(x); return false; }
                true
            });
            if let Some(x) = err { return Err(x); }
            writeln!(o, "E\t{}\t{}", z[0], n)?; total += n;
        }
        o.flush()?; Ok(total)
    }
}

fn main() {
    let stdin = io::stdin(); let mut ctx = Ctx::default(); let out = io::stdout();
    for line in stdin.lock().lines() {
        let line = match line { Ok(l) => l, Err(_) => break }; let z: Vec<&str> = line.split('\t').collect();
        let r = match z[0] {
            "TEXT" if z.len() == 2 => ctx.read_text(z[1]).map(|_| format!("ok units {}", ctx.units.len())),
            "STATE" if z.len() == 2 => ctx.read_state(z[1]).map(|_| "ok".to_string()),
            "SOLVE" if z.len() == 3 => ctx.answer(z[1], z[2]).map(|n| format!("ok {n}")),
            "" => continue,
            _ => Ok("error: unknown command".to_string()),
        };
        let mut o = out.lock();
        match r { Ok(s) => writeln!(o, "{s}").unwrap(), Err(e) => writeln!(o, "error: {e}").unwrap() }
        o.flush().unwrap();
    }
}
