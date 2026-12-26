# University Knowledge Graph: From Web Scraping to SPARQL

An end-to-end knowledge graph pipeline built for the graduate course **Web and Social Media Analysis** (MSc Data Science, Princess Sumaya University for Technology). The project turns the public website of PSUT into a queryable RDF knowledge graph.

**Pipeline:** Web scraping (BeautifulSoup) → JSON → Ontology design (Protégé, OWL) → RDF triples (rdflib, Turtle) → Triple store (GraphDB) → SPARQL queries

## Repository Contents

| File | What it does |
| --- | --- |
| `Web Scraping.ipynb` | Crawls the PSUT website, follows each school's page, and extracts schools, deans, departments, research departments, programs, and staff (names, positions, emails, phone numbers). Saves the results as JSON. |
| `Ontology and TTL Creation.ipynb` | Loads the JSON data, maps it to the ontology with rdflib, serializes the graph to Turtle (`.ttl`), and runs SPARQL queries against GraphDB with SPARQLWrapper. |
| `scripts/scrape.py` | Local, non-Colab version of the scraping notebook. Writes `data/school_info.json` and `data/final_staff.json`. Scrapes politely (at most 1 request per second, descriptive User-Agent, respects `robots.txt`). |
| `scripts/build_kg.py` | Local version of the ontology notebook. Reads `data/*.json` and writes `psut_ontology1.ttl`. |
| `scripts/validate_kg.py` | Parses `psut_ontology1.ttl`, prints triple, school and staff counts, and runs the example queries below with rdflib. Exits non-zero if a query returns no rows. |
| `psut_ontology1.ttl` | The generated knowledge graph. |

The original notebooks are kept as written. The scripts are the maintained pipeline, and the graph they produce differs from the notebooks' output (see the notes under Ontology).

## Ontology

Namespace: `http://example.com/PSUT_Onto/` (prefix `ex:`)

**Classes**
- `ex:School`: an academic school at PSUT
- `ex:Staff`: a faculty or administrative staff member

**Properties**

| Property | Domain | Range | Description |
| --- | --- | --- | --- |
| `ex:WorksIn` | Staff | School | Links a staff member to their school |
| `ex:has_position1` | Staff | Literal | Academic rank or job title (professor, secretary, ...) |
| `ex:has_position2` | Staff | Literal | Administrative role, when there is one (dean, head of department, ...) |
| `ex:has_dean` | School | Literal | Dean of the school |
| `ex:has_department` | School | Literal | Academic department |
| `ex:has_research_department` | School | Literal | Research department |
| `ex:has_program` | School | Literal | Degree program offered |
| `ex:has_url` | School | URI | School web page |

Every node also has an `rdfs:label`. Notes on the graph that `scripts/build_kg.py` produces:
- Staff emails, phone numbers and biographies are scraped into `data/final_staff.json` but are **not** put in the graph (no `ex:has_email`, `ex:has_telephone` or `ex:has_summary`). Notebook queries 4, 5, 6, 7, 9 and 10 use those properties, so they return no rows against this graph.
- Empty values are skipped rather than stored as empty strings, so `ex:has_position2` is present only for staff with an administrative role.
- Runs of whitespace in names are collapsed before URIs and labels are built (e.g. `ex:King_Abdullah_I_School_of_Graduate_Studies_&_Scientific_Research`), and quote characters are removed from staff URIs and labels.

## Example SPARQL Queries

All programs offered by one school:

```sparql
PREFIX ex: <http://example.com/PSUT_Onto/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?school ?program
WHERE {
  ?school a ex:School ;
          rdfs:label "King Talal School of Business Technology" ;
          ex:has_program ?program .
}
```

The deans of all schools:

```sparql
PREFIX ex: <http://example.com/PSUT_Onto/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?schoolname ?dean
WHERE {
  ?school a ex:School ;
          rdfs:label ?schoolname ;
          ex:has_dean ?dean .
}
```

The notebook contains ten queries in total, including contact details of deans and vice deans, professors in a given school, school URLs, and secretaries per school.

## How to Run

With the scripts (recommended):

1. Create a virtual environment and install the dependencies:
   ```
   python -m venv .venv
   .venv/Scripts/pip install beautifulsoup4 requests pandas rdflib    # Windows
   # .venv/bin/pip install ...                                         # macOS/Linux
   ```
2. `python scripts/scrape.py` scrapes the site into `data/` (this takes a few minutes because of the rate limit). `data/` is git-ignored.
3. `python scripts/build_kg.py` writes `psut_ontology1.ttl`.
4. `python scripts/validate_kg.py` checks the graph and runs the example queries.
5. Optionally, import the `.ttl` file into a local GraphDB repository (default endpoint `http://localhost:7200`) and query it from the GraphDB Workbench.

With the notebooks: they were written for Google Colab, so file paths point to Google Drive; change them to local paths to run elsewhere. They also need `sparqlwrapper`, and GraphDB must run on the same machine for SPARQLWrapper to reach `localhost`. The site has changed since they were written (for example, how the graduate school's dean appears on its page), so `scripts/scrape.py` carries small fixes the notebook lacks.

## Tools

Python, BeautifulSoup, pandas, rdflib, Protégé, GraphDB, SPARQL, SPARQLWrapper

## Author

Saleem El Bouri · [LinkedIn](https://www.linkedin.com/in/sbouri) · [GitHub](https://github.com/saleemb94)
