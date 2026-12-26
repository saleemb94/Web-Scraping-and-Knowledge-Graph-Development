"""Build psut_ontology1.ttl from data/*.json.

Extracted from `Ontology and TTL Creation.ipynb` (Colab/Drive code removed).
Differs from the notebook: no staff email/telephone/summary, no empty
literals, whitespace in names normalised.
"""
import json
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT = ROOT / "psut_ontology1.ttl"
EX = Namespace("http://example.com/PSUT_Onto/")


def norm(name):
    """Collapse runs of whitespace (e.g. the site's double space) to one space."""
    return " ".join(name.split())


def clean(name):
    # Strip quote characters first, then collapse whitespace, so "Luae ' Al-T"
    # becomes Luae_Al-T rather than Luae__Al-T.
    return norm(name.replace('"', "").replace("'", "").replace("\\", "")).replace(" ", "_")


def add_lit(g, s, p, value):
    """Add a literal triple unless the value is empty."""
    if value is not None and str(value).strip():
        g.add((s, p, Literal(value)))


def build(school_data, staff_data):
    g = Graph()
    g.bind("ex", EX)

    for s in school_data:
        name = norm(s["School Name"])
        school = EX[name.replace(" ", "_")]
        g.add((school, RDF.type, EX.School))
        add_lit(g, school, RDFS.label, name)
        add_lit(g, school, EX.has_dean, norm(s["Dean"]))
        if s.get("URL"):
            g.add((school, EX.has_url, URIRef(s["URL"])))
        for d in s.get("Departments", []):
            add_lit(g, school, EX.has_department, d)
        for d in s.get("Research Departments", []):
            add_lit(g, school, EX.has_research_department, d)
        for p in s["Prgorams"]:
            add_lit(g, school, EX.has_program, p)

    for st in staff_data:
        staff = EX[clean(st["Name"])]
        g.add((staff, RDF.type, EX.Staff))
        add_lit(g, staff, RDFS.label, clean(st["Name"]))
        # Email, telephone and staff summary are deliberately not emitted.
        add_lit(g, staff, EX.has_position1, st["Position_1"])
        add_lit(g, staff, EX.has_position2, st["Position_2"])
        g.add((staff, EX.WorksIn, EX[norm(st["School"]).replace(" ", "_")]))
    return g


def main():
    schools = json.loads((DATA_DIR / "school_info.json").read_text(encoding="utf-8"))
    staff = json.loads((DATA_DIR / "final_staff.json").read_text(encoding="utf-8"))
    g = build(schools, staff)
    g.serialize(destination=str(OUT), format="turtle", encoding="utf-8")
    print(f"Wrote {OUT.name}: {len(g)} triples")


if __name__ == "__main__":
    main()
