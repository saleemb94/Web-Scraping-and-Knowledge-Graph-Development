"""Parse psut_ontology1.ttl, print counts, and run the README example queries."""
from pathlib import Path

from rdflib import Graph

TTL = Path(__file__).resolve().parent.parent / "psut_ontology1.ttl"
PREFIXES = """PREFIX ex: <http://example.com/PSUT_Onto/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
"""
QUERIES = {
    "Programs of King Talal School of Business Technology": """
SELECT ?school ?program WHERE {
  ?school a ex:School ;
          rdfs:label "King Talal School of Business Technology" ;
          ex:has_program ?program .
}""",
    "Deans of all schools": """
SELECT ?schoolname ?dean WHERE {
  ?school a ex:School ;
          rdfs:label ?schoolname ;
          ex:has_dean ?dean .
}""",
}

g = Graph().parse(TTL, format="turtle")
count = lambda cls: len(list(g.query(PREFIXES + f"SELECT DISTINCT ?s WHERE {{ ?s a ex:{cls} }}")))
print(f"Parsed {TTL.name}: {len(g)} triples, {count('School')} schools, {count('Staff')} staff")

ok = True
for title, q in QUERIES.items():
    rows = list(g.query(PREFIXES + q))
    print(f"\n{title}: {len(rows)} rows")
    for r in rows:
        print("  " + " | ".join(str(v) for v in r))
    ok &= bool(rows)
raise SystemExit(0 if ok else 1)
