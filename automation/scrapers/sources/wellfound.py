"""
Wellfound job scraper.

Extracts publicly available job listings from Wellfound.
"""

import logging
from typing import Any, Dict, List, Optional

import requests
from bs4 import BeautifulSoup

from automation.scrapers.base import BaseScraper
from automation.scrapers.normalizer import (
    normalize_experience,
    normalize_location,
    normalize_salary,
)

logger = logging.getLogger(__name__)

class WellfoundScraper(BaseScraper):
    """Scraper for publicly accessible Wellfound job listings."""

    def __init__(
        self,
        source_id: str,
        base_url: str,
        snapshot_dir: str = "snapshots",
    ):
        super().__init__(source_id, base_url, snapshot_dir)
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (compatible; JobResearchBot/1.0)"
        })

    def fetch(self, url: str) -> str:
        """Fetch publicly accessible job listing HTML."""
        response = self.session.get(url, timeout=20)
        response.raise_for_status()
        return response.text
    def parse(self, content: str) -> List[Dict[str, Any]]:
        """Extract job details from Wellfound HTML."""
        soup = BeautifulSoup(content, "html.parser")
        jobs = []

        job_cards = soup.select(
            '[data-test="StartupResult"], '
            '[data-test="JobListing"], '
            'div[class*="JobListing"]'
        )

        for card in job_cards:
            title_tag = card.select_one(
                '[data-test="JobTitle"], h2, h3'
            )
            company_tag = card.select_one(
                '[data-test="StartupName"], '
                '[data-test="CompanyName"]'
            )
            location_tag = card.select_one(
                '[data-test="JobLocation"], '
                '[class*="location"]'
            )
            salary_tag = card.select_one(
                '[data-test="Compensation"], '
                '[class*="salary"]'
            )
            experience_tag = card.select_one(
                '[data-test="Experience"], '
                '[class*="experience"]'
            )
            link_tag = card.select_one("a[href]")

            if not title_tag or not company_tag:
                continue

            title = title_tag.get_text(" ", strip=True)
            organization = company_tag.get_text(" ", strip=True)

            location_text = (
                location_tag.get_text(" ", strip=True)
                if location_tag else None
            )
            salary_text = (
                salary_tag.get_text(" ", strip=True)
                if salary_tag else None
            )
            experience_text = (
                experience_tag.get_text(" ", strip=True)
                if experience_tag else None
            )

            experience = normalize_experience(experience_text)
            salary = normalize_salary(salary_text)
            location = normalize_location(location_text)

            source_url = (
                link_tag.get("href") if link_tag else None
            )

            if source_url and source_url.startswith("/"):
                source_url = "https://wellfound.com" + source_url

            jobs.append({
                "organization_name": organization,
                "title": title,
                "description": card.get_text(" ", strip=True),
                "experience_min": experience[0] if experience else None,
                "experience_max": experience[1] if experience else None,
                "salary_text": salary_text,
                "location": location,
                "source_url": source_url,
                "source_name": "wellfound",
            })

        return jobs