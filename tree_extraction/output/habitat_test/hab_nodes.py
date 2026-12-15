"""Habitat test (scratch, 2026-12-14): the column tree's record_context node gets one 'place' option that splits into
a named place (verbatimLocality) or a kind of habitat (measurementType). GT convention of 2026-12-14: verbatimLocality is
only a specific named place; a habitat, environment or land use, even the one where the individuals were found, is a
measurementType. Examples are made up, not taken from the papers.
apply(m) patches a loaded column_tree module; nothing in src changes."""
import json
import os

PLACE = {
    "description": "Where the sampling happened, in words: a named place or a site or plot code, or the kind of "
                   "habitat, vegetation or land use there.",
    "next": "place_kind",
}

SITE_CONDITIONS = ("Measured conditions of the sampling site, not of the organism: temperature, rainfall, soil or water "
                   "values, distance. Not the kind of habitat, vegetation or land use, which says where.")

PLACE_KIND = {
    "question": "Column '{h}' (values: {values}) says where the sampling happened. Do its cells name the place, or say "
                "what kind of environment it was?",
    "options": {
        "named_place": {
            "description": "A particular place that could be found on a map: a country, a region, a town, a reserve, "
                           "a named site or locality, or a site or plot code ('Site 3', 'P12').",
            "field": "verbatimLocality",
        },
        "habitat_kind": {
            "description": "A kind of habitat, environment, vegetation or land use that could occur in many places "
                           "(for example grassland, orchard, wetland, pine woodland, city park).",
            "field": "measurementType",
        },
    },
}


def apply(m):
    rc = m.NODES["record_context"]
    opts = {}
    for k, v in rc["options"].items():
        if k == "sampling_place":
            opts["place"] = dict(PLACE)
        elif k == "site_conditions":
            opts[k] = dict(v, description=SITE_CONDITIONS)
        else:
            opts[k] = v
    assert "place" in opts, "record_context has no sampling_place option"
    rc["options"] = opts
    m.NODES["place_kind"] = PLACE_KIND
    m.validate()
    log = os.environ.get("HAB_PATHS")
    if log:                                   # keep every column's path, to separate the change from run noise
        orig = m.classify_table

        def classify_table(table, *a, **k):
            r = orig(table, *a, **k)
            with open(log, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"seed": k.get("seed", ""), "greedy": r.get("greedy"), "paths": r.get("paths")},
                                    ensure_ascii=False, default=str) + "\n")
            return r

        m.classify_table = classify_table
