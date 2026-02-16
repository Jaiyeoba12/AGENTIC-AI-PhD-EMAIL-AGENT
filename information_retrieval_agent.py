"""
Information Retrieval Agent: fetches professor academic info using Selenium.
Uses Google Scholar (and optional SMU/other sources) to gather research interests and publications.
"""
import re
import time
from dataclasses import dataclass, field
from urllib.parse import quote_plus

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager


@dataclass
class ProfessorProfile:
    """Structured profile of a professor from web retrieval."""
    name: str
    affiliation: str = ""
    research_areas: list[str] = field(default_factory=list)
    publications: list[dict] = field(default_factory=list)  # [{title, citations, year}, ...]
    summary: str = ""
    raw_snippets: list[str] = field(default_factory=list)
    source_url: str = ""


def _create_driver(headless: bool = True) -> webdriver.Chrome:
    """Create a Chrome WebDriver with sensible options."""
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36")
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)


def _search_scholar_author(driver: webdriver.Chrome, full_name: str, affiliation: str = "") -> str:
    """
    Search Google Scholar for an author. Returns the URL of the author profile if found,
    otherwise the search results URL.
    """
    # Scholar author search: q=author:"Full Name" or author:Name
    query = f'author:"{full_name}"'
    if affiliation:
        query += f" {affiliation}"
    encoded = quote_plus(query)
    url = f"https://scholar.google.com/scholar?hl=en&q={encoded}"
    driver.get(url)
    time.sleep(2)
    return url


def _parse_scholar_results(driver: webdriver.Chrome, profile: ProfessorProfile) -> None:
    """Parse the current Scholar page for titles, snippets, and author profile link."""
    try:
        # Result blocks: .gs_ri (title + snippet)
        blocks = driver.find_elements(By.CSS_SELECTOR, ".gs_ri")
        for b in blocks[:15]:
            try:
                title_el = b.find_element(By.CSS_SELECTOR, ".gs_rt a, .gs_rt")
                title = title_el.text.strip()
            except Exception:
                title = ""
            try:
                snippet_el = b.find_element(By.CSS_SELECTOR, ".gs_rs")
                snippet = snippet_el.text.strip()
            except Exception:
                snippet = ""
            if title:
                profile.raw_snippets.append(f"{title}. {snippet}" if snippet else title)
                profile.publications.append({"title": title, "citations": None, "year": None})
        # Try to find "Author profile" or user link to get more info
        try:
            links = driver.find_elements(By.CSS_SELECTOR, 'a[href*="citations?user="]')
            if links:
                profile.source_url = links[0].get_attribute("href")
        except Exception:
            pass
    except Exception:
        pass


def _parse_scholar_profile_page(driver: webdriver.Chrome, profile: ProfessorProfile, url: str) -> None:
    """If we have an author profile URL, visit it and extract affiliation and research interests."""
    if not url or not url.startswith("https://scholar.google.com/citations"):
        return
    driver.get(url)
    time.sleep(2)
    try:
        # Affiliation often in #gsc_prf_in or similar
        aff_el = driver.find_elements(By.CSS_SELECTOR, "#gsc_prf_in, .gsc_prf_ila")
        if aff_el and not profile.affiliation:
            profile.affiliation = aff_el[0].text.strip()
        # Research interests
        int_el = driver.find_elements(By.CSS_SELECTOR, "#gsc_prf_int a")
        for e in int_el:
            profile.research_areas.append(e.text.strip())
        # Publications table rows
        rows = driver.find_elements(By.CSS_SELECTOR, "tr.gsc_a_tr")
        if rows:
            profile.publications = []
            for row in rows[:20]:
                try:
                    title_el = row.find_element(By.CSS_SELECTOR, ".gsc_a_at")
                    title = title_el.text.strip()
                    cites_el = row.find_elements(By.CSS_SELECTOR, ".gsc_a_ac")
                    citations = int(cites_el[0].text.strip()) if cites_el and cites_el[0].text.strip().isdigit() else None
                    year_el = row.find_elements(By.CSS_SELECTOR, ".gsc_a_hc")
                    year = year_el[0].text.strip() if year_el else None
                    if year and not year.isdigit():
                        year = None
                    profile.publications.append({"title": title, "citations": citations, "year": year})
                except Exception:
                    continue
    except Exception:
        pass


def retrieve_professor_info(
    full_name: str,
    affiliation: str = "",
    headless: bool = True,
) -> ProfessorProfile:
    """
    Main entry: retrieve academic information for a professor using Selenium and Google Scholar.
    Works for any professor (e.g. Michael Zhang or others).
    """
    profile = ProfessorProfile(name=full_name, affiliation=affiliation or "")
    driver = None
    try:
        driver = _create_driver(headless=headless)
        search_url = _search_scholar_author(driver, full_name, affiliation)
        profile.source_url = search_url
        _parse_scholar_results(driver, profile)
        # If we found an author profile link, scrape it for richer data
        if profile.source_url and "citations?user=" in profile.source_url:
            _parse_scholar_profile_page(driver, profile, profile.source_url)
        # Build a short summary for the email agent
        parts = [f"{profile.name}"]
        if profile.affiliation:
            parts.append(f"Affiliation: {profile.affiliation}")
        if profile.research_areas:
            parts.append(f"Research interests: {', '.join(profile.research_areas)}")
        if profile.publications:
            titles = [p.get("title", "") for p in profile.publications[:5] if p.get("title")]
            if titles:
                parts.append("Sample publications: " + "; ".join(titles[:3]))
        profile.summary = "\n".join(parts)
    except Exception as e:
        profile.summary = f"{profile.name}"
        if affiliation:
            profile.summary += f", {affiliation}"
        profile.summary += f". (Retrieval note: {e!s})"
    finally:
        if driver:
            driver.quit()
    return profile
