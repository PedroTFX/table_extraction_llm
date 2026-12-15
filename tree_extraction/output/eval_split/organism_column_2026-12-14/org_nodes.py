"""Organism-column filter test (scratch, 2026-12-14). Two changes to column_tree, nothing else:

 1. cell_facts: a cell also counts as a two-word Latin name when it carries the qualifiers taxonomists use for
    uncertain or grouped identifications, which ct._BINOMIAL misses: 'Genus epithet-type' (-group, -complex, -agg),
    'Genus cf. epithet' (aff., nr., gr.), 'Genus epithet s.l.' (s.str., agg.). A plain capitalised word followed by
    a lowercase word ('Old growth', 'Above-ground nesting') does NOT count: a qualifier is required.
 2. organism_candidates: a column is also offered as an organism-column option when two-word names and single
    Latin words together make up at least half of its cells (a column mixing genera, tribes and species).

Cao2024 t7 'Species' (Ablabesmyia, Chironomini, 'Chironomus plumosus-type') was 0% two-word names and 32% single
words, so it was never offered and nimble picked 'Locomotion', the only option. The shared ct._BINOMIAL is left
alone: header_tree.py (the head reader) uses it."""
import re

QUALIFIED = re.compile(
    r"^[A-Z][a-z]{2,}(?:\s+\([A-Z][a-z]+\))?"                       # genus, optional (Subgenus)
    r"(?:\s+(?:cf|aff|nr|gr)\.?\s+[a-z][a-z-]+"                      # Genus cf. epithet
    r"|\s+[a-z][a-z]+(?:-(?:type|group|complex|agg|gr)\b"            # Genus epithet-type
    r"|\s+(?:s\.\s?l\.|s\.\s?str\.|agg\.)))")                        # Genus epithet s.l.
_BLANK = {"-", "–", "—", "?", "NA", "na"}


def qualified_share(m, table, header):
    """Share of the column's cells that are qualified two-word names the original pattern misses."""
    cells = [re.sub(r"\s+", " ", str(c or "")).strip() for c in table.column_values(header)]
    cells = [c for c in cells if c and c not in _BLANK]
    if not cells:
        return 0.0
    return sum(1 for c in cells if not m._BINOMIAL.match(c) and QUALIFIED.match(c)) / len(cells)


def make_cell_facts(m, base):
    def cell_facts(table, header):
        f = base(table, header)
        if f["n"]:
            q = qualified_share(m, table, header)
            f["binomial"] += q
            f["qualified"] = q
        return f
    return cell_facts


def make_candidates(m, facts):
    def organism_candidates(table, limit=10):
        out = []
        for h in table.header_names:
            f = facts(table, h)
            if f["n"] and (f["binomial"] >= 0.3 or f["single_latin"] >= 0.5
                           or f["binomial"] + f["single_latin"] >= 0.5):
                out.append(h)
            if len(out) >= limit:
                break
        return out
    return organism_candidates


def apply(m):
    """Patch column_tree in place: classify_table looks both functions up in the module at call time."""
    if getattr(m, "_ORG_FILTER", False):
        return
    m.cell_facts = make_cell_facts(m, m.cell_facts)
    m.organism_candidates = make_candidates(m, m.cell_facts)
    m._ORG_FILTER = True
