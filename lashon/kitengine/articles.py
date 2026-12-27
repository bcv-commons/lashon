"""Ties to the source's article, looked at once more when all other steps are done.

  articles RUN OUT [--into-database]   ->  OUT/ties.tsv     word, source, was (the sureness the tie had: 3 | 2 | 1)

Some languages say the article with a word of their own, others have none. In the second kind the search still finds "article words": a possessive, a word for
"of", a linking piece, all of which stand where the source has an article. The text itself tells the two kinds apart: how many of the source's articles, in the verses
the text has, got a sure tie (settings articles / share), or how many of them one single word form answers (one_form: a real article is one small word used again
and again). Where neither is reached every sure tie to an article is lowered to a guess (sureness 0); else no sure
tie is touched. That a language has no article is said once: a run on the second source takes the verdict over from the run on the first (--knows). A LIKELY tie to an
article becomes a guess in every language: before an outside judge 229 of 706 were right, 16 of 43 where the language surely has an article.

It must be the last step that touches ties: a step after it would take the words set free for something else (tried: 19 of 43 right). With --into-database the
sureness is changed in the run's database (the tree's rows and the table tie_whole) and what was changed stands in its table tie_lowered; the files of the
earlier steps stay as they were."""
import json, collections as C
from pathlib import Path
from .engine import SET
A = SET["articles"]

def lowered(sure, articles, letters, none=False):
    """sure: {(word, source): sureness of 1 or more}; none: the language is known to have no article; articles: the source's article words in the verses the text has; letters: {word: its form}.
    -> (share surely tied, share answered by the commonest form, [(word, source, was)] to lower)."""
    weak = {k: g for k, g in sure.items() if k[1] in articles and g < 2}; mine = {k: g for k, g in sure.items() if k[1] in articles and g >= 2}; n = max(1, len(articles)); share = len({s for _, s in mine}) / n
    one = max(C.Counter(f for f, _ in {(letters[w], s) for w, s in mine}).values(), default=0) / n
    return share, one, sorted((w, s, g) for (w, s), g in {**weak, **(mine if none or share < A["share"] and one < A["one_form"] else {})}.items())

def no_article(run):
    """What the onboarding wrote down of the language's run on the first source."""
    try: return bool(json.load(open(Path(json.load(open(run / "run.json"))["from"]) / "witnesses.json", encoding="utf-8")).get("no article of its own"))
    except (FileNotFoundError, KeyError): return False

def ties(q, edition):
    """({(word, source): sureness}, the articles of the source in the verses the text has, {word: its form}) from a run's database."""
    there = {tuple(x) for x in q("select distinct book, chapter, verse from word")}; sure = {}; have = q("select count(*) from information_schema.tables where table_name = 'tie_whole'")[0][0]
    arts = {i for i, *v in q("select f1, f78, f79, f80 from s_word where ed = ? and f8 = ?", edition, A["class"]) if tuple(v) in there}
    for w, s, g in q("select word_id, source_id, sure from tie where sure >= 1" + (" union all select word_id, source_id, sure from tie_whole where sure >= 1" if have else "")): sure[w, s] = max(g, sure.get((w, s), 0))
    return sure, arts, dict(q("select word_id, letters from word"))

def main(run, out, into=False):
    import duckdb
    run, out = Path(run), Path(out)
    if out.exists(): raise SystemExit(f"exists: {out}")
    con = duckdb.connect(str(run / "language.duckdb"), read_only=not into); q = lambda s, *a: con.execute(s, a).fetchall()
    if into and q("select count(*) from information_schema.tables where table_name = 'tie_lowered'")[0][0]: raise SystemExit("the database has a table tie_lowered already")
    sure, arts, letters = ties(q, SET["answers"]["source_edition"]); share, one, L = lowered(sure, arts, letters, none := no_article(run)); out.mkdir(parents=True)
    with open(out / "ties.tsv", "w", encoding="utf-8") as f: f.write("word\tsource\twas\n"); f.writelines(f"{w}\t{s}\t{g}\n" for w, s, g in L)
    if into:
        con.execute("begin"); con.execute("create table tie_lowered (word_id bigint, source_id bigint, was integer)"); con.execute(f"insert into tie_lowered select * from read_csv('{out / 'ties.tsv'}', delim='\t', header=true)")
        con.execute('create temp table lower_rows as select distinct t.row_id from tie t join tie_lowered l on l.word_id = t.word_id and l.source_id = t.source_id where t.sure >= 1 and t.row_id is not null')
        con.execute('update "row" set f64 = 0 where f1 in (select row_id from lower_rows)')
        con.execute("update tie_whole set sure = 0 where sure >= 1 and exists (select 1 from tie_lowered l where l.word_id = tie_whole.word_id and l.source_id = tie_whole.source_id)"); con.execute("commit")
    con.close(); rep = {"articles in the text's verses": len(arts), "share surely tied": round(share, 3), "share of the commonest form": round(one, 3), "known to have none": none, "ties lowered": len(L), "of these likely ones": sum(g < 2 for *_, g in L)}; json.dump(rep, open(out / "report.json", "w"), indent=1); return rep
