"""
source_structure.py — the structural relations the extraction flattens (2026-12-01, after the evidence audit and its
review). The six rules are FROZEN as of commit 'source_structure: relations checked by eye and coverage measured'
for step 3 (the reader on structured bundles); they are not tuned further against this benchmark. No model, nothing judged, nothing wired into the pipeline: the units of decode_bench.Paper stay as they are
and keep their provenance. This module records how they relate, as printed layout and grouping show it, and lets a
bundle carry a passage's related units as context.

Relations (each general; none names a paper):
  furniture   a running head, page number or download line: prose whose text, digits ignored, is printed three or
              more times (twice when shorter than 80 characters), or a page number ('5 of 9', 'Page 3 of 14', '10/35');
              a heading counts only when printed three or more times. Skipped when looking for a neighbour.
  heading     a markdown heading ('#') governs the prose units after it, up to the next heading.
  list run    consecutive body units that carry one enumeration: a unit starting with an enumeration mark whose
              number is the previous unit's last number + 1 continues it ('0. No-nester' | '1. … 11.'; items 1–9 |
              page furniture | '10. … 11.'). The body unit before the run, when it ends with ':', is its
              introduction.
  block       a table row whose leading cells are empty belongs to the row its empty cells inherit from (the anchor):
              the anchor's row and the rows anchored to it are one block, and the inherited cells are the row's label
              ('(2) Group' -> 'Persistence | Foraging strategy | Categorical').
  continued   a body prose unit that stops mid-sentence (on a word) continues in the next body prose unit of 40+
              characters, skipping furniture and captions (a paragraph cut by a page break or a float).
  header      a table whose head gives no column name and whose width equals the previous table's continues it (the
              production rule of head_to_table, v12): its columns take the previous table's header.

    python source_structure.py relations [papers]   -> STRUCTURE_RELATIONS_<date>.txt (counts and every link of
                                                       the benchmark papers, for checking by eye)
    python source_structure.py headings             -> STRUCTURE_HEADINGS_<date>.txt (a sample of heading links)
    python source_structure.py coverage             -> STRUCTURE_COVERAGE_<date>.txt/.json: for every gold column,
                                                       whether its definitions and its identity words reach the
                                                       bundle, flat units against units with their context
"""
from __future__ import annotations

import collections
import json
import re
import sys
import time

import _paths
import decode_bench as db
import full_run_v24 as fr
import legend_coverage as lc
import legend_identity as lid

OUT = db.OUT
ENUM_START = re.compile(r"^\(?(\d{1,2})[.)]\s")
ENUM_ANY = re.compile(r"(?:^|[\s;(])(\d{1,2})[.)]\s")
CAPTION = re.compile(r"^(table|fig|figure)", re.I)
CONTEXT_CHARS = 600            # the most context characters added to one passage


def norm_furniture(t):
    return re.sub(r"\d+", "#", " ".join(t.lower().split()))


class Structure:
    def __init__(self, P, head_entries):
        self.P = P
        self.prose = [u for u in P.units if u["table"] is None]
        self.pos = {u["uid"]: i for i, u in enumerate(self.prose)}
        self.byuid = {u["uid"]: u for u in P.units}
        cnt = collections.Counter(norm_furniture(u["flat"]) for u in self.prose)

        def furniture(u):
            n, t = cnt[norm_furniture(u["flat"])], u["flat"]
            if re.fullmatch(r"(?i)(page\s*)?\d+(\s*(of|/)\s*\d+)?", t):
                return True                              # a page number
            if t.startswith("#"):
                return n >= 3                            # a heading printed on every page is a running head
            return (n >= 3 and len(t) <= 600) or (n >= 2 and len(t) < 80)
        self.furniture = {u["uid"] for u in self.prose if furniture(u)}
        self.heading_of, self.run_of, self.intro_of, self.cont_next, self.cont_prev = {}, {}, {}, {}, {}
        self._headings()
        self._runs()
        self._continued()
        self.block, self.label, self.anchor = {}, {}, {}
        self._blocks()
        self.head = {e["table"]: e for e in head_entries}
        self.header_from = {}
        self._continuation_tables()

    # --- prose relations ---------------------------------------------------------------------------------------
    def kind(self, u):
        if u["uid"] in self.furniture:
            return "furniture"
        if u["flat"].startswith("#"):
            return "heading"
        if u["structure"] == "caption" or CAPTION.match(re.sub(r"\s", "", u["flat"][:14])):
            return "caption"
        return "body"

    def _next_body(self, i, skip_captions=False):
        for v in self.prose[i + 1:]:
            k = self.kind(v)
            if k == "body":
                return v
            if k == "furniture" or (skip_captions and k == "caption"):
                continue
            return None
        return None

    def _prev_body(self, i):
        for v in reversed(self.prose[:i]):
            k = self.kind(v)
            if k == "body":
                return v
            if k != "furniture":
                return None
        return None

    def _headings(self):
        cur = None
        for u in self.prose:
            if self.kind(u) == "heading":
                cur = u
            elif cur is not None and self.kind(u) != "furniture":
                self.heading_of[u["uid"]] = cur["uid"]

    def _runs(self):
        runs, i = [], 0
        while i < len(self.prose):
            u = self.prose[i]
            m = ENUM_START.match(u["flat"])
            if self.kind(u) == "body" and m and int(m.group(1)) in (0, 1):
                run = [u]
                while True:
                    nums = [int(x) for x in ENUM_ANY.findall(" " + run[-1]["flat"])]
                    nxt = self._next_body(self.pos[run[-1]["uid"]])
                    if not nums or nxt is None:
                        break
                    m2 = ENUM_START.match(nxt["flat"])
                    if not m2 or int(m2.group(1)) != max(nums) + 1:
                        break
                    run.append(nxt)
                if len(run) > 1 or self._prev_body(i) is not None:
                    runs.append(run)
                i = self.pos[run[-1]["uid"]] + 1
            else:
                i += 1
        for run in runs:
            intro = self._prev_body(self.pos[run[0]["uid"]])
            for u in run:
                self.run_of[u["uid"]] = [v["uid"] for v in run]
                if intro is not None and intro["flat"].rstrip().endswith(":"):
                    self.intro_of[u["uid"]] = intro["uid"]

    def _continued(self):
        for i, u in enumerate(self.prose):
            if self.kind(u) != "body" or len(u["flat"]) < 100 or not re.search(r"[A-Za-z]{2,},?$", u["flat"]):
                continue                                 # it must stop on a word, mid-sentence
            nxt = self._next_body(i, skip_captions=True)
            if nxt is not None and nxt["uid"] not in self.run_of and len(nxt["flat"]) >= 40:
                self.cont_next[u["uid"]] = nxt["uid"]
                self.cont_prev[nxt["uid"]] = u["uid"]

    # --- table relations ---------------------------------------------------------------------------------------
    def _blocks(self):
        rows = collections.defaultdict(dict)
        for u in self.P.units:
            if u["structure"] == "table row":
                rows[u["table"]][u["row"]] = u
        for k, g in self.P.grids.items():
            top = min(self.P.first.get(k, 1), g.nrows)

            def cell(r, c):
                x = g.at(r, c)
                return " ".join(str(x.text).split()) if x and (x.r, x.c) == (r, c) and str(x.text or "").strip() else ""
            last = {}                                    # column -> last row with text there
            for r in range(top, g.nrows):
                cells = [cell(r, c) for c in range(g.ncols)]
                if not any(cells) or r not in rows[k]:
                    continue
                f = next(c for c, t in enumerate(cells) if t)
                if f > 0 and (f - 1) in last:
                    a = last[f - 1]
                    lab = [cell(last[c], c) for c in range(f) if c in last]
                    uid = rows[k][r]["uid"]
                    if a in rows[k]:
                        self.anchor[uid] = rows[k][a]["uid"]
                        self.label[uid] = " | ".join(x for x in lab if x)
                for c, t in enumerate(cells):
                    if t:
                        last[c] = r
        members = collections.defaultdict(list)
        for uid, a in self.anchor.items():
            members[a].append(uid)
        for a, ms in members.items():
            blk = [a] + ms
            for uid in blk:
                self.block[uid] = blk

    def _continuation_tables(self):
        for k in sorted(self.P.grids):
            e = self.head.get(k)
            if not e or k - 1 not in self.P.grids:
                continue
            full = e.get("full") or {}
            named = any(c.get("name") for c in full.get("columns", []))
            if (full.get("head_end") == 0 or not named) and self.P.grids[k - 1].ncols == self.P.grids[k].ncols:
                self.header_from[k] = self.header_from.get(k - 1, k - 1)

    def header(self, k, c):
        """The column's header, taken from the table it continues when its own head names nothing."""
        return self.P.header(self.header_from.get(k, k), c) if k in self.header_from else self.P.header(k, c)

    # --- context ----------------------------------------------------------------------------------------------
    def context(self, u, shown_text):
        """(text with context, [related uids]): the passage as shown, with what governs it before and what belongs
        with it after, each part marked; at most CONTEXT_CHARS added."""
        uid, before, after, rel = u["uid"], [], [], []
        h = self.heading_of.get(uid)
        if h:
            before.append(("heading", self.byuid[h]["flat"].lstrip("# ")))
        i = self.intro_of.get(uid)
        if i and i != uid:
            before.append(("introduced by", self.byuid[i]["flat"][-200:]))
        p = self.cont_prev.get(uid)
        if p:
            before.append(("continues", "…" + self.byuid[p]["flat"][-200:]))
        if uid in self.label:
            before.append(("row of", self.label[uid]))
        for v in self.run_of.get(uid, []):
            if v != uid:
                after.append(("same list", self.byuid[v]["flat"]))
        for v in self.block.get(uid, []):
            if v != uid:
                after.append(("same block", self.byuid[v]["flat"]))
        n = self.cont_next.get(uid)
        if n:
            after.append(("continued by", self.byuid[n]["flat"][:200] + "…"))
        budget, pre, post = CONTEXT_CHARS, [], []
        for lab, t in before:
            t = t[:budget]
            if t:
                pre.append(f"[{lab}: {t}]")
                budget -= len(t)
        for lab, t in after:
            t = t[:budget]
            if t:
                post.append(f"[{lab}: {t}]")
                budget -= len(t)
        rel = [x for x in [h, i, p, n] if x] + [v for v in self.run_of.get(uid, []) + self.block.get(uid, []) if v != uid]
        return " ".join(pre + [shown_text] + post), sorted(set(rel))


# --- relations dump (for checking by eye) ----------------------------------------------------------------------------

def cmd_relations(papers):
    head = fr.head_runs()
    G = db.gold()
    papers = papers or sorted({c["paper"] for c in G})
    L, tot = [], collections.Counter()
    for p in papers:
        P = db.Paper(p, head)
        S = Structure(P, head.get(p, []))
        c = dict(furniture=len(S.furniture), headed=len(S.heading_of), runs=len({tuple(v) for v in S.run_of.values()}),
                 multi_unit_runs=len({tuple(v) for v in S.run_of.values() if len(v) > 1}), intros=len(set(S.intro_of.values())),
                 continued=len(S.cont_next), blocks=len({tuple(v) for v in S.block.values()}), labelled_rows=len(S.label),
                 continuation_tables=len(S.header_from))
        tot.update(c)
        L += [f"== {p}: " + ", ".join(f"{k} {v}" for k, v in c.items())]
        L += [f"   furniture: {sorted({S.byuid[x]['flat'][:40] for x in S.furniture})[:6]}"]
        for run in sorted({tuple(v) for v in S.run_of.values() if len(v) > 1}):
            L.append(f"   list run {list(run)}: " + " | ".join(S.byuid[x]["flat"][:45] for x in run)
                     + (f"   <- intro {S.byuid[S.intro_of[run[0]]]['flat'][-60:]!r}" if run[0] in S.intro_of else ""))
        for a, b in S.cont_next.items():
            L.append(f"   continued {a} …{S.byuid[a]['flat'][-60:]!r} -> {b} {S.byuid[b]['flat'][:60]!r}…")
        for blk in sorted({tuple(v) for v in S.block.values()})[:6]:
            L.append(f"   block {blk[0]} +{len(blk) - 1}: label of {blk[-1]} {S.label.get(blk[-1], '')[:70]!r}; anchor row {S.byuid[blk[0]]['flat'][:60]!r}")
        for k, src in S.header_from.items():
            L.append(f"   table {k} continues table {src}: header of column 0..: {[S.header(k, c)[:18] for c in range(min(4, P.grids[k].ncols))]}")
        print(f"  {p:22s} done", flush=True)
    L.insert(0, f"structural relations on {len(papers)} benchmark papers: " + ", ".join(f"{k} {v}" for k, v in tot.items()))
    (OUT / f"STRUCTURE_RELATIONS_{time.strftime('%Y-%m-%d')}.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(L[0])


# --- heading scope sample (for checking by eye) ----------------------------------------------------------------------

def cmd_headings(n=40, seed=20261201):
    """A seeded random sample of heading -> unit links on the benchmark papers, and every link into a unit that holds a
    gold quote, for checking whether a heading governs unrelated prose."""
    import random
    head = fr.head_runs()
    G = db.gold()
    links, gold_links = [], []
    for p in sorted({c["paper"] for c in G}):
        P = db.Paper(p, head)
        S = Structure(P, head.get(p, []))
        quotes = [q for c in G if c["paper"] == p for e in c["codes"].values() for q in e.get("quotes") or []]
        for uid, h in S.heading_of.items():
            u = S.byuid[uid]
            rec = (p, S.byuid[h]["flat"][:70], u["flat"][:110], S.pos[uid] - S.pos[h])
            links.append(rec)
            if any(db.key(q) in u["key"] for q in quotes):
                gold_links.append(rec)
    random.Random(seed).shuffle(links)
    L = [f"heading -> unit links: {len(links)}; a random sample of {n} (seed {seed}), then every link into a unit holding a gold quote"]
    L += [f"  {p}: [{h}] governs (+{d} units) {t!r}" for p, h, t, d in links[:n]]
    L += ["", f"links into units holding a gold quote: {len(gold_links)}"]
    L += [f"  {p}: [{h}] governs (+{d} units) {t!r}" for p, h, t, d in gold_links]
    (OUT / f"STRUCTURE_HEADINGS_{time.strftime('%Y-%m-%d')}.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


# --- coverage: what reaches the bundle -------------------------------------------------------------------------------

def candidates_structured(P, S, k, c, codes, header, channel):
    """decode_bench.candidates with every passage carrying its context: codes, abbreviations and header words are
    looked for in the passage with its context; the ranking keys are the same."""
    res = {code: db.code_res(code) for code in codes}
    name = re.sub(r"\([^()]*\)|\[[^\[\]]*\]", " ", header.split(" / ")[-1]) if header else ""
    words = lc.informative(name)
    out = []
    for u in P.units:
        if u["table"] == k and u["structure"] == "table row":
            continue
        text, rel = S.context(u, db.shown(u, res))
        printed = [code for code, rs in res.items() if any(rx.search(text) for rx in rs)]
        abbrev = db.abbreviated(codes, text) if channel == "header-ranked+abbrev" else []
        overlap = len(lc.informative(text) & words) if words else 0
        if not printed and not abbrev:
            continue
        explicit = [code for code in printed if db.next_to_word(code, text)]
        nr = lid.near(u, P.raw, P.spans)
        near = 2 if u["table"] == k else 1 if lid.own(nr, k) else 0
        out.append({"u": u, "printed": sorted(set(printed) | set(abbrev)), "explicit": sorted(set(explicit) | set(abbrev)),
                    "near": near, "tier": 1, "overlap": overlap, "text": text, "related": rel})
    out.sort(key=lambda x: (-x["tier"], -x["overlap"], -len(x["explicit"]), -len(x["printed"]), -x["near"], x["u"]["id"]))
    return out


def cmd_coverage():
    head = fr.head_runs()
    G = [c for c in db.gold() if (c["paper"], c["column"]) not in {("Chichorro2022", "t9c41"), ("Chichorro2022", "t9c59")}]
    BUDGET, CHANNEL = (8, 6000), "header-ranked+abbrev"
    recs, cache = [], {}
    for p in sorted({c["paper"] for c in G}):
        P = db.Paper(p, head)
        S = Structure(P, head.get(p, []))
        for col in (c for c in G if c["paper"] == p):
            k, c = db.tk(col["column"])
            codes = db.column_codes(P, k, c, col)
            idn = col.get("identity")
            r = {"paper": p, "column": col["column"], "identity_kind": idn and idn["kind"],
                 "header_flat": P.header(k, c), "header_structured": S.header(k, c)}
            for cond in ("flat", "structured"):
                header = P.header(k, c) if cond == "flat" else S.header(k, c)
                cands = db.candidates(P, k, c, codes, header, CHANNEL) if cond == "flat" else \
                    candidates_structured(P, S, k, c, codes, header, CHANNEL)
                take, used = db.bundle(cands, codes, *BUDGET)
                per = {}
                for code, e in col["codes"].items():
                    if e["status"] not in ("defined", "abbreviation") or not e.get("quotes"):
                        continue
                    hold = [x for x in take if db.covered([x], e["quotes"])]
                    attached = bool(idn) and any(db.key(idn["words"]) in db.key(x["text"]) for x in hold)
                    per[code] = {"definition": bool(hold), "identity_attached": attached}
                anywhere = bool(idn) and any(db.key(idn["words"]) in db.key(x["text"]) for x in take)
                r[cond] = {"codes": per, "identity_in_bundle": anywhere, "chars": used, "passages": len(take),
                           "bundle": [x["u"]["uid"] for x in take]}
            recs.append(r)
        print(f"  {p:22s} done", flush=True)
    L = report(recs, G)
    (OUT / f"STRUCTURE_COVERAGE_{time.strftime('%Y-%m-%d')}.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    (OUT / f"structure_coverage_{time.strftime('%Y-%m-%d')}.json").write_text(json.dumps(recs, indent=1, ensure_ascii=False),
                                                                             encoding="utf-8")
    print("\n".join(L[:40]))


def report(recs, G):
    L = ["what reaches the bundle (8 passages / 6,000 characters, channel header-ranked+abbrev), flat units against "
         "units with their structural context; no model", ""]
    for cond in ("flat", "structured"):
        d = [(r, code, x) for r in recs for code, x in r[cond]["codes"].items()]
        defin = sum(x["definition"] for _r, _c, x in d)
        idc = [r for r in recs if r["identity_kind"]]
        att = [(r, code, x) for r, code, x in d if r["identity_kind"]]
        L.append(f"{cond:10s}: definitions in the bundle {defin}/{len(d)} codes; identity words in the bundle "
                 f"{sum(r[cond]['identity_in_bundle'] for r in idc)}/{len(idc)} columns; identity words in the same passage "
                 f"as the definition {sum(x['identity_attached'] for _r, _c, x in att)}/{len(att)} codes; characters median "
                 f"{sorted(r[cond]['chars'] for r in recs)[len(recs) // 2]}")
    L += ["", "by identity kind (codes: definition in the bundle flat -> structured; identity attached flat -> structured):"]
    kinds = collections.defaultdict(lambda: collections.Counter())
    for r in recs:
        if not r["identity_kind"]:
            continue
        for code in r["flat"]["codes"]:
            t = kinds[r["identity_kind"]]
            t["n"] += 1
            for cond in ("flat", "structured"):
                t[f"{cond} def"] += r[cond]["codes"][code]["definition"]
                t[f"{cond} att"] += r[cond]["codes"][code]["identity_attached"]
    for kd, t in kinds.items():
        L.append(f"  {kd:24s} {t['n']:4d} codes: definition {t['flat def']} -> {t['structured def']}; identity attached "
                 f"{t['flat att']} -> {t['structured att']}")
    L += ["", "headers recovered from the table a column continues:"]
    L += [f"  {r['paper']} {r['column']}: {r['header_flat']!r} -> {r['header_structured']!r}" for r in recs
          if r["header_flat"] != r["header_structured"]]
    L += ["", "every column whose coverage changed (codes: definition flat/structured, identity attached flat/structured):"]
    for r in recs:
        ch = [f"{code} {int(r['flat']['codes'][code]['definition'])}/{int(r['structured']['codes'][code]['definition'])} "
              f"{int(r['flat']['codes'][code]['identity_attached'])}/{int(r['structured']['codes'][code]['identity_attached'])}"
              for code in r["flat"]["codes"]
              if r["flat"]["codes"][code] != r["structured"]["codes"][code]]
        if ch or r["flat"]["identity_in_bundle"] != r["structured"]["identity_in_bundle"]:
            L.append(f"  {r['paper']} {r['column']} [{r['identity_kind']}] identity in bundle "
                     f"{int(r['flat']['identity_in_bundle'])}/{int(r['structured']['identity_in_bundle'])}: " + "; ".join(ch))
    return L


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "relations"
    if cmd == "relations":
        cmd_relations(sys.argv[2:])
    elif cmd == "coverage":
        cmd_coverage()
    elif cmd == "headings":
        cmd_headings()
    else:
        sys.exit(f"unknown command {cmd}")
