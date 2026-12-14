from typing import Any, Dict, List

import requests
from bs4 import BeautifulSoup

from database import CountryDatabaseManager


TARGET_URL = "https://www.scrapethissite.com/pages/simple/"
DEFAULT_LIMIT = 20


def scrape_countries(url: str = TARGET_URL, limit: int = DEFAULT_LIMIT) -> List[Dict[str, Any]]:
    """Scrape the first `limit` country records from scrapethissite.com."""
    response = requests.get(url, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    country_elements = soup.select("div.country")[:limit]

    countries: List[Dict[str, Any]] = []
    for element in country_elements:
        name_tag = element.select_one("h3.country-name")
        capital_tag = element.select_one("span.country-capital")
        population_tag = element.select_one("span.country-population")
        area_tag = element.select_one("span.country-area")

        if not (name_tag and capital_tag and population_tag and area_tag):
            continue

        country_name = name_tag.get_text(strip=True)
        capital = capital_tag.get_text(strip=True)
        population = int(population_tag.get_text(strip=True).replace(",", ""))
        area = float(area_tag.get_text(strip=True).replace(",", ""))

        countries.append(
            {
                "country_name": country_name,
                "capital": capital,
                "population": population,
                "area": area,
            }
        )

    return countries


def run_scraper_pipeline(limit: int = DEFAULT_LIMIT) -> List[Dict[str, Any]]:
    """Scrape countries and persist them into the SQLite database."""
    scraped = scrape_countries(limit=limit)
    db_manager = CountryDatabaseManager()

    for record in scraped:
        db_manager.upsert_country(
            country_name=record["country_name"],
            capital=record["capital"],
            population=record["population"],
            area=record["area"],
        )

    return scraped


if __name__ == "__main__":
    records = run_scraper_pipeline(limit=DEFAULT_LIMIT)
    print(f"Successfully scraped and stored {len(records)} countries into countries.db:")
    for idx, item in enumerate(records, start=1):
        print(
            f"{idx:2d}. {item['country_name']} | Capital: {item['capital']} | "
            f"Population: {item['population']:,} | Area: {item['area']:,.1f} sq km"
        )
