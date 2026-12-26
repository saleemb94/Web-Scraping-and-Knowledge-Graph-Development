"""Scrape psut.edu.jo into data/school_info.json and data/final_staff.json.

Extracted from `Web Scraping.ipynb` (Colab/Drive code removed). Output JSON
structure is unchanged, including the original "Prgorams" key spelling.
"""
import json
import re
import sys
import time
import urllib.robotparser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://psut.edu.jo/"
GRAD_SCHOOL = "King Abdullah I  School of Graduate Studies & Scientific Research"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

USER_AGENT = "psut-kg-scraper/1.0 (academic knowledge-graph project; polite crawler)"
MIN_INTERVAL = 1.1  # seconds between requests (<= 1 request per second)

session = requests.Session()
session.headers["User-Agent"] = USER_AGENT
problems = []  # things that could not be scraped, reported at the end

robots = urllib.robotparser.RobotFileParser(urljoin(BASE_URL, "/robots.txt"))
robots.read()
_last_request = 0.0


def get_soup(url):
    global _last_request
    if not robots.can_fetch(USER_AGENT, url):
        problems.append(f"disallowed by robots.txt: {url}")
        return None
    wait = MIN_INTERVAL - (time.monotonic() - _last_request)
    if wait > 0:
        time.sleep(wait)
    _last_request = time.monotonic()
    try:
        r = session.get(url, timeout=30)
    except requests.RequestException as e:
        problems.append(f"request failed: {url}: {e}")
        return None
    if r.status_code != 200:
        problems.append(f"HTTP {r.status_code}: {url}")
        return None
    return BeautifulSoup(r.text, "html.parser")


def school_urls():
    soup = get_soup(BASE_URL)
    if soup is None:
        sys.exit("Could not fetch the home page")
    menu = soup.find("nav", class_="head_btm_menu")
    academics = menu.find("a", string="Academics")
    hrefs = {a.get("href") for a in academics.find_next_sibling("ul").find_all("a")}
    urls = {}
    for h in hrefs:
        if h and h.startswith("/en/school/"):
            # Fix: the menu now links some schools twice (case variants,
            # ?language=en). Dedupe on the lower-cased path.
            path = urlsplit(h).path
            urls.setdefault(path.lower(), urljoin(BASE_URL, path))
    return sorted(urls.values())


def staff_list_urls(soup, page_url):
    urls = []
    for a in soup.find_all("a", attrs={"href": re.compile("^/")}):
        if "all-staff" in a["href"]:
            u = urljoin(page_url, a["href"])
            if u not in urls:
                urls.append(u)
    return urls


def scrape_staff_member(card, list_url, school_name):
    name = card.find("h4").text.strip()
    position_w_degree = card.find("p")
    link = card.find("a", attrs={"href": re.compile("^/")})
    summary, telephone, email = "", "", ""
    if link is not None:
        prof = get_soup(urljoin(list_url, link["href"]))
        if prof is not None:
            bio = prof.find("div", class_="col-md-6 researcher-bio")
            if bio is not None and bio.find("p") is not None:
                summary = bio.find("p").text.strip().replace("\n", "").replace("_", "")
            contact = prof.find("div", class_="mt-3")
            if contact is not None:
                for item in (p.text.strip() for p in contact.find_all("p")):
                    if item.startswith("Telephone") and ": " in item:
                        telephone = item.split(": ", 1)[1]
                    elif item.startswith("Email") and ": " in item:
                        email = item.split(": ")[1]
    else:
        problems.append(f"no profile link for {name} ({school_name})")

    position, degree = "", ""
    if position_w_degree is not None:
        br = position_w_degree.find("br")
        if br is not None and isinstance(br.next_sibling, str) and br.next_sibling.strip():
            degree = br.next_sibling.strip()
            position = position_w_degree.text.split(degree)[0].strip()
        else:
            degree = position_w_degree.text.strip()

    return {
        "Name": name,
        "School": school_name,
        "Position_1": degree,
        "Position_2": position,
        "Summary": summary,
        "Telephone and EXT": telephone,
        "Email": email,
    }


def scrape_staff(soup, page_url, school_name):
    staff = []
    for list_url in staff_list_urls(soup, page_url):
        for i in range(1, 5):  # original notebook walks pages 1-4
            page = get_soup(urljoin(list_url, f"?page={i}"))
            if page is None:
                break
            cards = page.find_all("div", class_="member-trustees")
            if not cards:
                break
            for card in cards:
                staff.append(scrape_staff_member(card, list_url, school_name))
            print(f"  {list_url} page {i}: {len(cards)} cards", flush=True)
            if i == 1:
                # Pages past the last one repeat the last page (deduped later);
                # warn if a list has more pages than the 4 we walk.
                nums = [int(m) for a in page.select(".pagination a[href]") for m in re.findall(r"page=(\d+)", a["href"])]
                if nums and max(nums) > 4:
                    problems.append(f"{list_url} has {max(nums)} pages, only 4 scraped")
    return staff


def tab_titles(soup, tab_id):
    tab = soup.find("div", id=tab_id)
    if tab is None:
        return None
    return [b.find("h4").text.strip() for b in tab.find_all("div", class_="graduates-tabbing-box") if b.find("h4")]


def scrape_school(url):
    soup = get_soup(url)
    if soup is None:
        return None, []
    school_name = soup.find("h2").text.strip()
    print(f"--- {school_name} ({url})", flush=True)
    grad = school_name == GRAD_SCHOOL

    titles = tab_titles(soup, "nav-home")
    if titles is None:
        problems.append(f"no programs tab on {url}")
        titles = []
    if grad:
        programs = [t for t in titles if "Bachelor" in t] + [t for t in titles if "Bachelor" not in t]
    else:
        programs = [t for t in titles if "Bachelor" in t] + [t for t in titles if "Bachelor" not in t and "Master" in t]

    entry = {"School Name": school_name}
    if grad:
        # Fix: the first <strong> is now a "New" badge, and the dean's name
        # sits after the <strong> title instead of inside it. Take the text of
        # the title's parent and keep what follows "Research", as before.
        strong = soup.find("strong", string=lambda t: t and t.strip().startswith("Dean of"))
        if strong is None:
            strong = next((s for s in soup.find_all("strong") if s.get_text().strip().startswith("Dean of")), None)
        entry["Dean"] = strong.parent.get_text().split("Research")[-1].strip() if strong else ""
        if not entry["Dean"]:
            problems.append(f"no dean found on {url}")
        entry["URL"] = url
        tab = soup.find("div", class_="row aboutgraduate trainingworkshop-box mt-1 school-custom-color")
        if tab is None:
            problems.append(f"no research-departments block on {url}")
            depts = []
        else:
            depts = [d.find("h2").text.strip() for d in tab.find_all("div", class_="related-items") if d.find("h2")]
        entry["Research Departments"] = depts
    else:
        dean = soup.find("div", class_="meetfaculty_single")
        entry["Dean"] = dean.find("h4").text.strip() if dean and dean.find("h4") else ""
        if not entry["Dean"]:
            problems.append(f"no dean found on {url}")
        entry["URL"] = url
        depts = tab_titles(soup, "nav-profile")
        if depts is None:
            problems.append(f"no departments tab on {url}")
            depts = []
        entry["Departments"] = depts
    entry["Prgorams"] = programs

    return entry, scrape_staff(soup, url, school_name)


def main():
    DATA_DIR.mkdir(exist_ok=True)
    school_info, all_staff, seen = [], [], set()
    for url in school_urls():
        entry, staff = scrape_school(url)
        if entry is None or entry["School Name"] in seen:
            continue
        seen.add(entry["School Name"])
        school_info.append(entry)
        all_staff.extend(staff)

    # Same de-duplication as the notebook (exact duplicate records), stable order.
    final_staff = list({tuple(sorted(d.items())): d for d in all_staff}.values())

    (DATA_DIR / "school_info.json").write_text(json.dumps(school_info, indent=4, ensure_ascii=False), encoding="utf-8")
    (DATA_DIR / "final_staff.json").write_text(json.dumps(final_staff, indent=4, ensure_ascii=False), encoding="utf-8")
    print(f"\n{len(school_info)} schools, {len(final_staff)} staff written to {DATA_DIR}")
    if problems:
        print(f"\n{len(problems)} problems:")
        for p in problems:
            print("  -", p)


if __name__ == "__main__":
    main()
