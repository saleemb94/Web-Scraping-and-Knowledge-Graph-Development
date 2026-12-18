# University Knowledge Graph: From Web Scraping to SPARQL

An end-to-end knowledge graph pipeline built for the graduate course **Web and Social Media Analysis** (MSc Data Science, Princess Sumaya University for Technology). The project turns the public website of PSUT into a queryable RDF knowledge graph.

**Pipeline:** Web scraping (BeautifulSoup) → JSON → Ontology design (Protégé, OWL) → RDF triples (rdflib, Turtle) → Triple store (GraphDB) → SPARQL queries

## Repository Contents

| File | What it does |
| --- | --- |
| `Web Scraping.ipynb` | Crawls the PSUT website, follows each school's page, and extracts schools, deans, departments, research departments, programs, and staff (names, positions, emails, phone numbers). Saves the results as JSON. |
| `Ontology and TTL Creation.ipynb` | Loads the JSON data, maps it to the ontology with rdflib, serializes the graph to Turtle (`.ttl`), and runs SPARQL queries against GraphDB with SPARQLWrapper. |

## Ontology

Namespace: `http://example.com/PSUT_Onto/` (prefix `ex:`)

**Classes**
- `ex:School`: an academic school at PSUT
- `ex:Staff`: a faculty or administrative staff member

**Properties**

| Property | Domain | Range | Description |
| --- | --- | --- | --- |
| `ex:WorksIn` | Staff | School | Links a staff member to their school |
| `ex:has_position` | Staff | Literal | Job title (dean, professor, secretary, ...) |
| `ex:has_email` | Staff | Literal | Email address |
| `ex:has_telephone` | Staff | Literal | Phone number |
| `ex:has_dean` | School | Literal | Dean of the school |
| `ex:has_department` | School | Literal | Academic department |
| `ex:has_research_department` | School | Literal | Research department |
| `ex:has_program` | School | Literal | Degree program offered |
| `ex:has_summary` | School | Literal | Description of the school |
| `ex:has_url` | School | URI | School web page |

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

1. Install the dependencies: `pip install beautifulsoup4 requests pandas rdflib sparqlwrapper`
2. Run `Web Scraping.ipynb` to produce `school_info.json` and `final_staff.json`.
3. Run `Ontology and TTL Creation.ipynb` to generate `psut_ontology1.ttl`.
4. Import the `.ttl` file into a local GraphDB repository (default endpoint `http://localhost:7200`), then run the SPARQL queries from the notebook or the GraphDB Workbench.

Note: the notebooks were originally written in Google Colab, so file paths point to Google Drive. Update them to local paths when running elsewhere. GraphDB must run on the same machine as the notebook for SPARQLWrapper to reach `localhost`.

## Tools

Python, BeautifulSoup, pandas, rdflib, Protégé, GraphDB, SPARQL, SPARQLWrapper

## Author

Saleem El Bouri · [LinkedIn](https://www.linkedin.com/in/sbouri) · [GitHub](https://github.com/saleemb94)
