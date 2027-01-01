"""ONE database for ONE language, made fresh by every run: everything the run found about each word and each part of a word, beside
all the source data the machine holds, in one DuckDB file. It is a local tool for looking at a result; the files stay the truth, the
file is not kept from run to run and is never published (it holds the language's words and mixes source sets of different licences).

  python -m lashon.kitengine database RUN_FOLDER [OUT.duckdb]   -> RUN_FOLDER/language.duckdb; an existing file is refused
  python -m lashon.kitengine ask DB "SQL" [rows]                -> the answer as a table

Where the source sets are on the machine is said by the local paths file under "database" (trees, ties, places, sets); without it
there is no database and the run says so.

THE LANGUAGE, IN THREE LEVELS
  word       the root of each word's mini tree: one line per word (place in the Bible, place in the verse, letters, how many rows, how
             many of them live, how many without a place in the word, how many parts)
  row        the mini tree: one line per word (f1 = f98) and per row of a word; a column f<field> per numbered field
  part       the pieces of ONE cut of the word (cut_id; the cut is a view of the tree): in order (k of how many), from letter, to letter,
             letters, kind (stem, before, after), and who cut it: the name and step of the kit line (the cutter is guided by the kit alone)
  cut        the cuts in the database: the cutter and the checksum of its settings
  row_place  where a row stands in its word: no place in the word, the whole word, a stretch of the word
  part_row   how a row with a stretch stands to each part it touches: exactly this part, inside this part, spans this and other parts,
             overlaps a boundary; live or held at sureness 0. A row without a place, or of the whole word, belongs to the word only
  form       form id -> letters (the only place with letters of the language)
  tie_why    per tie of the intake: its kind, each witness's vote and the chance the tie would have without that witness, the chance, the sureness
  part_tie   the aligner on parts: a piece of a word (from, to) tied to a source word or one of its marks, with the runs
  kit_line   every line of the kit: its name, kind, the English comment above it, the line itself
  frame      word -> the piece of the verse it stands in and the source clause(s) matched to that piece (made by the run's last step)
  step       the steps of the run and their seconds
THE SOURCE SIDE (every text and set as the paths file names it; table `text` lists them)
  s_word, s_group   words and groups of the Greek New Testament, the Tanakh, the Septuagint and both Hebrew New Testaments, f<field>
  s_tie, s_link     Septuagint -> Tanakh ties; ties between the texts (Septuagint -> Tanakh, both Hebrew New Testaments -> Greek)
  s_verse           verse to verse between the texts
  g_<set>__<file>   every other data file of the source sets as a table of its own (profiles, agreement, summaries, rules, the layers,
                    the shared ids, the published parts of Greek, Hebrew and Aramaic words, referent counts, noun relations, addressees);
                    table g_table lists them with their set, pin, file and number of rows
  s_layer           further layers on source words (clause facts, the Hebrew behind a Greek word), one line per word, layer, field, value
  name              the English names of the numbers (the registry's, and the engine's own inside its block)
  cf_node    every Context Fabric node that has a numbered id (node, kind, numbered id, text), where the paths file names that table
VIEWS   tie (every tie to a source word at the LEVEL where it stands: of a part or of the word), value (every value said, at its level),
        leaf (a row with its word, its piece, and the source word it leans on with what the source tree says of it),
        part_all (a part with its word, place, sources and values), line_use (a kit line with the number of rows it made)
MACROS  label(table, number) = the English name; up(source id) = the groups above a source word up to the sentence;
        tree(word id) = the whole mini tree of a word in order: the word, each part with the rows that touch it, then the rows of the word
"""
import sys, os, json, re, hashlib, tempfile, collections as C
from pathlib import Path
from . import engine, view, dictionary

def conf():
    D = engine.SET["paths"].get("database")
    if not D: raise SystemExit("no database: the local paths file names no source sets under 'database'")
    return D

def cols(con, src): return [r[0] for r in con.execute(f"describe select * from {src}").fetchall()]
def tsv(p): return f"read_csv('{p}', delim='\t', header=true, quote='', all_varchar=true)"
def fsel(con, src, text=("71",)): return ", ".join(f'"{c}" as f{c}' for c in cols(con, src))

NEEDED = ("1", "8", "11", "12", "14", "15", "17", "40", "60", "64", "65", "67", "78", "79", "80", "81", "98", "100", "101", "500", "502", "518")
STRUCT = {"1", "2", "3", "40", "60", "64", "65", "67", "77", "78", "79", "80", "81", "97", "98", "99", "100", "101", "110", "500", "501", "502", "518"}

def parts(con, run):
    """The three levels of a word and what holds them together.
    word      the root of the mini tree: one line per word (place, letters, how many rows, how many parts)
    row       every row of the mini tree, as the tree has it (with or without a place in the word, live or held at sureness 0)
    part      the pieces of ONE cut of the word (a view of the tree): in order, not overlapping, together the word's letters
    part_row  how each row that has a place stands to each part it touches; a row without a place belongs to the word only"""
    why = {}; byv = view.tokens(run / "tree", why=why)                 # why: (word id, from) -> the name of the kit line that made the cut
    V = engine.SET["view"]; cutter = "lashon.kitengine view"; digest = hashlib.sha256(json.dumps(V, sort_keys=True).encode()).hexdigest()[:12]
    line = C.defaultdict(list)
    for u, a, e, k, wt in con.execute("select f98, f100, f101, f518, f502 from row where f1 <> f98 and f64 > 0 and f100 > 0 and f518 is not null and f518 not in ('', '0')").fetchall(): line[u, a, e].append((-(wt or 0), k))
    inw = C.defaultdict(list)                # a part that is what an ending leaves after a cut inside it: the line of the smallest row around it
    for (u, a, e), ks in line.items(): inw[u].append((e - a, a, e, sorted(ks)[0][1]))
    tmp = Path(tempfile.mkdtemp()); KIND = {"0": "stem", "2": "before the stem", "3": "after the stem", "4": "inside"}
    with open(tmp / "part.tsv", "w", encoding="utf-8") as fp:
        for (b, ch, vs), ws in byv.items():
            for n, (u, let, segs) in enumerate(ws, 1):
                u = int(u)
                for k, sg in enumerate(segs, 1):
                    a, e, kd = sg[0], sg[1], sg[2]; mk = sorted(line.get((u, a, e), ()))
                    by = "not cut" if len(segs) == 1 else "what is left" if kd == "0" else "a line of the kit"
                    ln = (why.get((str(u), a)) or (mk[0][1] if mk else "") or next((x[3] for x in sorted(inw.get(u, ())) if x[1] <= a and x[2] >= e), "")) if by == "a line of the kit" else ""
                    fp.write("\t".join(map(str, (1, u * 10 + k, u, k, len(segs), a, e, let[a - 1:e], KIND.get(kd, kd), by, ln, re.sub(r"-\d+$", "", ln) if ln else ""))) + "\n")
    con.execute("create table cut (cut_id integer, cutter varchar, settings varchar, note varchar)"); con.execute("insert into cut values (1, ?, ?, 'the cut as a view of the final tree')", (cutter, digest))
    con.execute(f"""create table part as select cut_id::integer as cut_id, part_id::bigint as part_id, word_id::bigint as word_id, k::integer as k, of::integer as of, "from"::integer as "from", "to"::integer as "to",
        letters, kind, cut_by, cut_line, cut_step from read_csv('{tmp / 'part.tsv'}', delim='\t', header=false, quote='', names=['cut_id','part_id','word_id','k','of','from','to','letters','kind','cut_by','cut_line','cut_step'])""")
    con.execute("""create table word as select w.f1 as word_id, f.letters, w.f78 as book, w.f79 as chapter, w.f80 as verse, w.f81 as n,
        (select count(*) from row r where r.f98 = w.f1 and r.f1 <> r.f98) as rows, (select count(*) from row r where r.f98 = w.f1 and r.f1 <> r.f98 and r.f64 > 0) as live_rows,
        (select count(*) from row r where r.f98 = w.f1 and r.f1 <> r.f98 and r.f64 > 0 and coalesce(r.f100, 0) = 0) as live_rows_without_a_place,
        (select count(*) from part p where p.word_id = w.f1 and p.cut_id = 1) as parts from row w left join form f on f.form = w.f67 where w.f1 = w.f98""")
    # where a row stands in its word: nowhere (built into the word, place unknown), the whole word, or a stretch of it
    con.execute("""create table row_place as select r.f1 as row_id, r.f98 as word_id, case when coalesce(r.f100, 0) = 0 then 'no place in the word'
        when r.f100 = 1 and r.f101 = length(w.letters) then 'the whole word' else 'a stretch of the word' end as place from row r join word w on w.word_id = r.f98 where r.f1 <> r.f98""")
    con.execute("create index rp1 on row_place(row_id)")
    con.execute("""create table part_row as select p.cut_id, p.part_id, r.f1 as row_id, r.f98 as word_id,
        case when r.f100 = p."from" and r.f101 = p."to" then 'exactly this part' when r.f100 >= p."from" and r.f101 <= p."to" then 'inside this part'
             when r.f100 <= p."from" and r.f101 >= p."to" then 'spans this and other parts' else 'overlaps a boundary' end as stands, r.f64 > 0 as live
        from row r join row_place rp on rp.row_id = r.f1 join part p on p.word_id = r.f98 and r.f100 <= p."to" and r.f101 >= p."from"
        where rp.place = 'a stretch of the word' or (rp.place = 'the whole word' and p.of = 1)""")
    vf = [c[0] for c in con.execute("describe row").fetchall() if c[0][0] == "f" and c[0][1:].isdigit() and c[0][1:] not in STRUCT]
    # every tie to a source word, at the level where it stands: of a part (a row with a place, or the aligner on parts) or of the word (a row without a place)
    con.execute("""create view tie as
        select 'part' as level, pr.word_id, pr.part_id, pr.row_id, r.f60 as source_id, 'a row of the tree' as via, pr.stands, r.f64 as sure, r.f65 as basis, r.f518 as kit_line, null::integer as runs, null::varchar as tie_kind
            from part_row pr join row r on r.f1 = pr.row_id where r.f60 > 0
        union all select 'word', r.f98, null, r.f1, r.f60, 'a row of the tree', rp.place, r.f64, r.f65, r.f518, null, null from row r join row_place rp on rp.row_id = r.f1
            where r.f60 > 0 and not exists (select 1 from part_row pr where pr.row_id = r.f1)
        union all select 'part', t.word_id, p.part_id, null, t.source_id, 'the aligner on parts', 'exactly this part', null, null, null, t.runs, t.kind
            from part_tie t join part p on p.word_id = t.word_id and p."from" = t."from" and p."to" = t."to" """)
    con.execute("create view value as " + " union all ".join(f"""select case when pr.part_id is null then 'word' else 'part' end as level, r.f98 as word_id, pr.part_id, r.f1 as row_id, {f[1:]} as field, r.{f} as value,
        coalesce(pr.stands, rp.place) as stands, r.f64 as sure, r.f518 as kit_line from row r join row_place rp on rp.row_id = r.f1 left join part_row pr on pr.row_id = r.f1 where r.{f} is not null and r.{f} <> 0""" for f in vf))
    # the whole mini tree of one word, in order: the word, each part with the rows that touch it, then the rows without a place
    con.execute("""create macro tree(w) as table
        select 0 as k, 0 as o, 'word' as level, letters as letters, null::integer as "from", null::integer as "to", null::varchar as what, null::varchar as stands, null::bigint as class, null::bigint as source_id, null::bigint as sure, null::varchar as kit_line from word where word_id = w
        union all select p.k, 0, 'part', p.letters, p."from", p."to", p.kind || ' (' || p.cut_by || ')', null, null, null, null, p.cut_line from part p where p.word_id = w
        union all select p.k, 1, 'row', substr(wd.letters, r.f100, r.f101 - r.f100 + 1), r.f100, r.f101, null, pr.stands, r.f8, r.f60, r.f64, r.f518 from part_row pr join part p on p.part_id = pr.part_id join row r on r.f1 = pr.row_id join word wd on wd.word_id = pr.word_id where pr.word_id = w
        union all select 99, 1, 'row', null, null, null, null, rp.place, r.f8, r.f60, r.f64, r.f518 from row r join row_place rp on rp.row_id = r.f1
            where r.f98 = w and not exists (select 1 from part_row pr where pr.row_id = r.f1)
        order by 1, 2, 5""")
    n0 = con.execute("select count(*) from part_tie").fetchone()[0]; n1 = con.execute("select count(*) from tie where via = 'the aligner on parts'").fetchone()[0]
    con.execute("create table cut_count (cut_id integer, what varchar, n bigint)"); con.executemany("insert into cut_count values (1, ?, ?)", [("ties of the aligner on parts", n0), ("of them on a part of this cut", n1)])
    for ix in ("part(part_id)", "part(word_id)", "part(letters)", "part_row(part_id)", "part_row(row_id)", "part_row(word_id)", "word(word_id)"): con.execute(f"create index j{abs(hash(ix)) % 10**8} on {ix}")

def source_side(con, D, texts):
    """The source side, the same for every language: the source trees, their ties, places and verses, every other data file of the
    source sets, the layers, the names of the numbers, the Context Fabric nodes. Appends to texts what was loaded."""
    # the source side
    first = {"s_word": True, "s_group": True}
    if not D.get("trees"):                   # no source tree on the machine: the tables are there and empty
        con.execute("create table s_word (ed varchar, " + ", ".join(f"f{f} bigint" for f in ("1", "3", "6", "8", "11", "12", "14", "15", "17", "76", "84")) + ")")
        con.execute("create table s_group (ed varchar, f1 bigint, f3 bigint, f8 bigint, f9 bigint)")
    for ed, d in D["trees"].items():
        d = Path(d); pin = next((x.split("@")[1] for x in d.parts if "@" in x), "")
        for tb, f in (("s_word", "words"), ("s_group", "groups")):
            src = f"read_parquet('{d}/{f}.parquet')"; sel = ", ".join(f'"{c}" as f{c}' for c in cols(con, src))
            if first[tb]: con.execute(f"create table {tb} as select '{ed}' as ed, {sel} from {src}"); first[tb] = False
            else:
                have = {r[0]: r[1] for r in con.execute(f"describe {tb}").fetchall()}
                for c_, ty in [x[:2] for x in con.execute(f"describe select {sel} from {src}").fetchall()]:
                    if c_ not in have: con.execute(f"alter table {tb} add column {c_} {ty}")
                con.execute(f"insert into {tb} by name select '{ed}' as ed, {sel} from {src}")
        texts.append((ed, "source tree", d.name, pin, ""))
    con.execute("create table s_tie (ed varchar, f1 bigint, f60 bigint, f73 bigint, f65 bigint)")
    for ed, p in D.get("ties", {}).items(): con.execute(f"""insert into s_tie select '{ed}', "1", "60", "73", "65" from read_parquet('{p}')""")
    PT = Path(D["places"]) if D.get("places") else None
    for c_ in ("f78", "f79", "f80", "f81"): con.execute(f"alter table s_word add column if not exists {c_} bigint")
    for f in sorted(x.stem for x in (PT / "places").glob("*.parquet")) if PT else ():
        con.execute(f"""update s_word set f78 = p."78", f79 = p."79", f80 = p."80", f81 = p."81" from read_parquet('{PT}/places/{f}.parquet') p where s_word.f1 = p."1" and s_word.f78 is null""")
    for t, src in () if not PT else (("s_link", " union all by name ".join(f"select * from read_parquet('{PT}/ties/{f}.parquet')" for f in ("septuagint-tanakh", "salkinson-greek", "delitzsch-greek"))), ("s_verse", f"select * from read_parquet('{PT}/verses.parquet')")):
        try: con.execute(f"create table {t} as select " + ", ".join(f'"{c}" as f{c}' for c in cols(con, f"({src})")) + f" from ({src})")
        except Exception as x: print("not loaded:", t, str(x)[:120])
    if PT: texts.append(("places, ties, verses", "source data", PT.name, "", ""))
    # every other data file of the source sets, each as a table of its own: g_<set>__<file>
    con.execute("create table g_table (name varchar, set_name varchar, pin varchar, file varchar, rows bigint)")
    for short, d in D.get("sets", []):
        d = Path(d); pin = d.name; done = 0
        for p in sorted(list(d.rglob("*.parquet")) + list(d.rglob("*.tsv"))):
            rel = str(p.relative_to(d)); stem_ = rel.rsplit(".", 1)[0]
            if short in ("trees", "septuagint", "hebrew_nt") and p.name in ("words.parquet", "groups.parquet", "ties.parquet"): continue      # already in s_word, s_group, s_tie
            if short == "hebrew_nt" and "/" not in rel: continue
            name = "g_" + short + "__" + re.sub(r"[^a-z0-9]+", "_", stem_.lower())
            try:
                con.execute(f"create table {name} as select * from " + (f"read_parquet('{p}')" if p.suffix == ".parquet" else tsv(p)))
                con.execute("insert into g_table values (?,?,?,?,?)", (name, short, pin, rel, con.execute(f"select count(*) from {name}").fetchone()[0])); done += 1
            except Exception as x: print("not loaded:", pin, rel, str(x)[:100])
        texts.append((short, "source data", d.name, pin.split("@")[1] if "@" in pin else "", ""))
    con.execute("create table s_layer (layer varchar, id bigint, field varchar, value varchar)")
    for p in engine.SET["paths"].get("source_layers", []):
        p = Path(p); c = cols(con, tsv(p)); idc = c[0]
        for x in c[1:]: con.execute(f"""insert into s_layer select '{p.stem}', try_cast("{idc}" as bigint), '{x}', "{x}" from {tsv(p)} where "{x}" is not null and "{x}" not in ('', '0')""")
        texts.append((p.stem, "source layer", p.name, "", ""))
    con.execute("create table name (kind varchar, tbl integer, number integer, name varchar, origin varchar)")
    for p in ([Path(engine.SET["paths"]["numbers"]) / "names.en.tsv"] if engine.SET["paths"].get("numbers") else []) + [Path(__file__).parent / "data" / "local_names.tsv"]:
        if p.exists():
            c = cols(con, tsv(p)) if "kind" in open(p).readline() else None
            if c: con.execute(f"insert into name select kind, try_cast(\"{c[1]}\" as integer), try_cast(number as integer), name, 'registry' from {tsv(p)}")
            else: con.execute(f"insert into name select column0, try_cast(column1 as integer), try_cast(column2 as integer), column3, 'engine' from read_csv('{p}', delim='\t', header=false, quote='', all_varchar=true)")
    P = engine.SET["paths"].get("context_fabric_nodes")                 # every Context Fabric node with its numbered id (made once per edition of the Context Fabric data)
    if P and Path(P).exists():
        con.execute(f"create table cf_node as select node::bigint as node, kind, nid::bigint as nid, text from {tsv(P)}"); texts.append(("context fabric nodes", "source data", Path(P).name, "", ""))
    else: con.execute("create table cf_node (node bigint, kind varchar, nid bigint, text varchar)")


def build(run, out=None):
    import duckdb
    D = conf(); run = Path(run); out = Path(out) if out else run / "language.duckdb"; MAIN = D.get("main_text", "grc_nt")
    if out.exists(): raise SystemExit(f"exists: {out}")
    con = duckdb.connect(str(out)); texts = []
    # the language
    src = tsv(run / "tree/words.tsv"); c = cols(con, src)
    con.execute(f"create temp table raw as select * from {src}")              # all text first; field 518 is the NAME of the kit line that made a row
    con.execute("create table row as select " + ", ".join(f'"{x}" as f{x}' if x == "518" else f'try_cast("{x}" as bigint) as f{x}' if x.isdigit() else f'"{x}" as "{x}"' for x in c) + " from raw"); con.execute("drop table raw")
    for f in NEEDED:                         # a tree without one of the fields the views read: the field is empty
        con.execute(f"alter table row add column if not exists f{f} " + ("varchar" if f == "518" else "bigint"))
    con.execute(f"create table form as select form::bigint as form, letters from {tsv(run / 'tree/forms.tsv')}")
    s = tsv(run / ("intake-2" if (run / "intake-2").exists() else "intake") / "sureness.tsv"); sc = cols(con, s); wit = sorted({x.split(": ")[0] for x in sc if ": vote" in x})
    con.execute("create table tie_why as select row::bigint as id, word::bigint as word_id, source::bigint as source_id, kind, \"share of the kind\"::integer as kind_share, chance::integer as chance, sureness::integer as sureness, "
                + ", ".join(f'try_cast("{w}: vote" as integer) as "{w}", try_cast("{w}: chance without it" as integer) as "{w} without"' for w in wit) + f" from {s}")
    if (run / "view/parts.tsv").exists():
        con.execute(f"""create table part_tie as select p.word::bigint as word_id, p."from"::integer as "from", p."to"::integer as "to", p.part::integer as part, p.source::bigint as source_id, p.kind,
            p.runs::integer as runs, p.one::integer as one from {tsv(run / 'view/parts.tsv')} p""")
    else: con.execute('create table part_tie (word_id bigint, "from" integer, "to" integer, part integer, source_id bigint, kind varchar, runs integer, one integer)')
    lines = []; comment = ""
    for l in dictionary.text(run / "kit").splitlines():
        l = l.rstrip("\n")
        if l.startswith(";"): comment = l[1:].strip()
        elif l.startswith("("):
            m = re.match(r"\((\S+)\s+(\S+)", l); bl = re.search(r"\(block (\d+)\)", l); wt = re.search(r"\(weight (\d+)\)", l); sn = re.search(r"\(seen (\d+)\)", l); og = re.search(r"\(origin (\d+)\)", l)
            lines.append((len(lines) + 1, m.group(2).rstrip(")"), m.group(1), int(bl.group(1)) if bl else None, int(wt.group(1)) if wt else None, int(sn.group(1)) if sn else None, int(og.group(1)) if og else None, comment, l)); comment = ""
    con.execute("create table kit_line (n integer, name varchar, kind varchar, block integer, weight integer, seen integer, origin integer, comment varchar, line varchar)")
    con.executemany("insert into kit_line values (?,?,?,?,?,?,?,?,?)", lines)
    con.execute("create table step (step varchar, seconds integer, ok boolean)")
    if (run / "run.json").exists(): con.executemany("insert into step values (?,?,?)", [(x["step"], x["seconds"], x["ok"]) for x in json.load(open(run / "run.json"))["steps"]])
    parts(con, run)
    texts.append(("language", "target", run.name, "", "not published"))
    # the source side: built once per state of the source sets (where the paths file names a folder for it) and copied in; else built here
    cache = D.get("source_cache"); texts_s = []
    if cache:
        key = hashlib.sha256(json.dumps([D, engine.SET["paths"].get("source_layers"), engine.SET["paths"].get("numbers"), engine.SET["paths"].get("context_fabric_nodes"),
              [(str(q), os.path.getsize(q), int(os.path.getmtime(q))) for q in [*engine.SET["paths"].get("source_layers", []), Path(__file__)] if os.path.exists(q)]], sort_keys=True, default=str).encode()).hexdigest()[:16]
        cf = Path(cache) / f"source-{key}.duckdb"
        if not cf.exists():
            Path(cache).mkdir(parents=True, exist_ok=True); tmpf = cf.with_suffix(f".{os.getpid()}.tmp"); c2 = duckdb.connect(str(tmpf)); source_side(c2, D, texts_s)
            c2.execute("create table source_text (name varchar, kind varchar, path varchar, pin varchar, state varchar)"); c2.executemany("insert into source_text values (?,?,?,?,?)", texts_s); c2.close()
            if not cf.exists(): os.replace(tmpf, cf)
        con.execute(f"attach '{cf}' as src (read_only)")
        for (tb,) in con.execute("select table_name from duckdb_tables() where database_name = 'src' order by 1").fetchall(): con.execute(f"create table {tb} as select * from src.{tb}")
        texts += con.execute("select * from source_text").fetchall(); con.execute("drop table source_text"); con.execute("detach src")
    else: source_side(con, D, texts)
    con.execute("create table text (name varchar, kind varchar, path varchar, pin varchar, state varchar)"); con.executemany("insert into text values (?,?,?,?,?)", texts)
    # views and macros
    con.execute("create macro label(t, n) as (select name from name where kind = 'value' and tbl = t and number = n limit 1)")
    con.execute(f"""create macro up(x) as table with recursive a(id, parent, class, role, depth) as (
        select f1, f3, f8, f9, 0 from s_group where ed = '{MAIN}' and f1 = (select f3 from s_word where ed = '{MAIN}' and f1 = x union all select x limit 1)
        union all select g.f1, g.f3, g.f8, g.f9, a.depth + 1 from s_group g join a on g.f1 = a.parent where g.ed = '{MAIN}') select * from a""")
    con.execute(f"""create view leaf as select r.f1 as row_id, r.f98 as word_id, w.letters as word, case when r.f100 > 0 then substr(w.letters, r.f100, r.f101 - r.f100 + 1) end as piece, r.f100 as "from", r.f101 as "to",
        r.f40 as part_of_word, r.f8 as class, r.f11 as person, r.f12 as number, r.f14 as "case", r.f15 as tense, r.f17 as mood, r.f64 as sure, r.f65 as basis, r.f502 as weight, r.f500 as came_in, r.f518 as kit_line,
        r.f60 as source_id, g.f6 as lexeme, g.f8 as source_class, g.f11 as source_person, g.f12 as source_number, g.f14 as source_case, g.f15 as source_tense, g.f17 as source_mood,
        g.f3 as source_parent, g.f76 as source_hangs_on, g.f84 as role_there, w.book, w.chapter, w.verse, w.n
        from row r join word w on w.word_id = r.f98 left join s_word g on g.ed = '{MAIN}' and g.f1 = r.f60 where r.f1 <> r.f98""")
    con.execute("create view line_use as select k.n, k.name, k.kind, k.block, k.weight, k.seen, k.comment, (select count(*) from row r where r.f518 = k.name) as rows_made, (select count(*) from row r where r.f518 = k.name and r.f64 > 0) as live from kit_line k")
    con.execute("""create view part_all as select p.*, w.letters as word, w.book, w.chapter, w.verse, w.n as word_n,
        (select list(distinct t.source_id) from tie t where t.part_id = p.part_id) as sources,
        (select list(distinct v.field || '=' || v.value) from value v where v.part_id = p.part_id) as "values" from part p join word w on w.word_id = p.word_id""")
    for ix in ("row(f1)", "row(f98)", "row(f60)", "s_word(f1)", "s_group(f1)", "form(form)", "tie_why(word_id)", "tie_why(source_id)", "part_tie(word_id)", "part_tie(source_id)", "s_layer(id)", "cf_node(nid)", "cf_node(node)"):
        con.execute(f"create index i{abs(hash(ix)) % 10**8} on {ix}")
    for t in [r[0] for r in con.execute("select table_name from duckdb_tables() order by 1").fetchall()]: print(f"{t:10}", con.execute(f"select count(*) from {t}").fetchone()[0])
    con.close()

def ask(db, sql, n=60):
    import duckdb
    con = duckdb.connect(str(db), read_only=True); r = con.execute(sql); h = [d[0] for d in r.description]; rows = r.fetchmany(n)
    w = [max(len(str(x)) for x in [h[i]] + [row[i] for row in rows]) for i in range(len(h))]
    print("  ".join(str(h[i]).ljust(w[i]) for i in range(len(h))))
    for row in rows: print("  ".join(str(row[i]).ljust(w[i]) for i in range(len(h))))

