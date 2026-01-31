"""
Startup Funding Scraper
Finds companies that have raised Series A-E in the last 60 days,
then scrapes their career pages for job listings.

Usage:
    python startup_scraper.py
    
Requirements:
    pip install requests beautifulsoup4 selenium webdriver-manager pandas google-api-python-client
"""

import json
import time
import random
import re
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
from urllib.parse import urlparse, quote_plus
import logging

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Target job titles to scrape
TARGET_JOB_TITLES = [
    "product manager i",
    "product manager ii",
    "product manager 1",
    "product manager 2",
    "senior product manager",
    "sr product manager",
    "sr. product manager",
    "growth manager",
    "growth product manager",
]

def is_target_job(title: str) -> bool:
    """Check if a job title matches our target roles."""
    title_lower = title.lower().strip()
    
    # Direct matches
    for target in TARGET_JOB_TITLES:
        if target in title_lower:
            return True
    
    # Pattern matching for Product Manager I/II variations
    patterns = [
        r'\bproduct manager\s*[i1]\b',      # Product Manager I or 1
        r'\bproduct manager\s*[ii2]\b',     # Product Manager II or 2
        r'\bsenior\s+product\s+manager\b',  # Senior Product Manager
        r'\bsr\.?\s+product\s+manager\b',   # Sr Product Manager
        r'\bgrowth\s+manager\b',            # Growth Manager
    ]
    
    for pattern in patterns:
        if re.search(pattern, title_lower):
            return True
    
    return False


@dataclass
class FundedCompany:
    name: str
    funding_round: str  # series_a, series_b, etc.
    amount: str
    date: str
    industry: str
    website: Optional[str] = None
    careers_url: Optional[str] = None
    

@dataclass
class Job:
    id: str
    title: str
    company: str
    location: str
    type: str
    posted: str
    source: str
    department: str
    salary: Optional[str]
    url: str
    funding: Optional[str] = None
    description: Optional[str] = None
    
    def to_dict(self):
        return asdict(self)


class StartupFundingScraper:
    """
    Scraper that:
    1. Finds recently funded startups (Series A-E) via Google Search
    2. Discovers their career pages
    3. Scrapes job listings from those pages
    """
    
    def __init__(self, headless: bool = True, google_api_key: Optional[str] = None, 
                 google_cse_id: Optional[str] = None):
        """
        Args:
            headless: Run browser in headless mode
            google_api_key: Google Custom Search API key (optional, for better results)
            google_cse_id: Google Custom Search Engine ID (optional)
        """
        self.headless = headless
        self.driver = None
        self.funded_companies: List[FundedCompany] = []
        self.jobs: List[Job] = []
        self.google_api_key = google_api_key
        self.google_cse_id = google_cse_id
        
    def setup_driver(self):
        """Initialize Selenium WebDriver."""
        options = Options()
        if self.headless:
            options.add_argument("--headless")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36")
        
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
        
    def close_driver(self):
        """Close the WebDriver."""
        if self.driver:
            self.driver.quit()
            
    def random_delay(self, min_sec: float = 1, max_sec: float = 3):
        """Add random delay to avoid detection."""
        time.sleep(random.uniform(min_sec, max_sec))

    def search_google_api(self, query: str, num_results: int = 10) -> List[Dict]:
        """
        Search Google using the Custom Search API.
        Requires API key and CSE ID.
        """
        if not self.google_api_key or not self.google_cse_id:
            logger.warning("Google API credentials not provided, falling back to scraping")
            return []
            
        results = []
        try:
            url = "https://www.googleapis.com/customsearch/v1"
            params = {
                "key": self.google_api_key,
                "cx": self.google_cse_id,
                "q": query,
                "num": min(num_results, 10),
            }
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            for item in data.get("items", []):
                results.append({
                    "title": item.get("title"),
                    "link": item.get("link"),
                    "snippet": item.get("snippet"),
                })
        except Exception as e:
            logger.error(f"Google API search failed: {e}")
            
        return results

    def search_google_scrape(self, query: str, num_results: int = 10) -> List[Dict]:
        """
        Search Google by scraping (fallback when API not available).
        Use sparingly to avoid being blocked.
        """
        results = []
        
        if not self.driver:
            self.setup_driver()
            
        try:
            search_url = f"https://www.google.com/search?q={quote_plus(query)}&num={num_results}"
            self.driver.get(search_url)
            self.random_delay(2, 4)
            
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            # Find search result divs
            for result in soup.select('div.g'):
                link_elem = result.select_one('a[href^="http"]')
                title_elem = result.select_one('h3')
                snippet_elem = result.select_one('.VwiC3b')
                
                if link_elem and title_elem:
                    href = link_elem.get('href', '')
                    # Filter out Google's own pages
                    if 'google.com' not in href:
                        results.append({
                            "title": title_elem.get_text(strip=True),
                            "link": href,
                            "snippet": snippet_elem.get_text(strip=True) if snippet_elem else "",
                        })
                        
        except Exception as e:
            logger.error(f"Google scrape search failed: {e}")
            
        return results[:num_results]

    def find_funded_companies(self, days_back: int = 60) -> List[FundedCompany]:
        """
        Find companies that raised funding in the last N days.
        Searches for each funding round separately.
        """
        companies = []
        funding_rounds = ['Series A', 'Series B', 'Series C', 'Series D', 'Series E']
        
        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_back)
        date_range = f"after:{start_date.strftime('%Y-%m-%d')}"
        
        for round_name in funding_rounds:
            logger.info(f"Searching for {round_name} funding announcements...")
            
            # Various search queries to find funding news
            queries = [
                f'"{round_name}" funding raised 2025 startup',
                f'"{round_name}" announcement raises million 2025',
                f'site:techcrunch.com "{round_name}" 2025',
                f'site:crunchbase.com/organization "{round_name}"',
            ]
            
            for query in queries:
                # Try API first, fall back to scraping
                results = self.search_google_api(query)
                if not results:
                    results = self.search_google_scrape(query)
                    self.random_delay(5, 10)  # Longer delay for scraping
                
                # Parse results to extract company info
                for result in results:
                    company = self._parse_funding_result(result, round_name)
                    if company and not any(c.name.lower() == company.name.lower() for c in companies):
                        companies.append(company)
                        logger.info(f"Found: {company.name} - {company.funding_round} - {company.amount}")
                
                self.random_delay(2, 4)
        
        self.funded_companies = companies
        return companies

    def _parse_funding_result(self, result: Dict, funding_round: str) -> Optional[FundedCompany]:
        """
        Parse a search result to extract funding information.
        Uses regex and heuristics to extract company details.
        """
        title = result.get("title", "")
        snippet = result.get("snippet", "")
        text = f"{title} {snippet}"
        
        # Try to extract company name
        # Common patterns: "CompanyName raises $X" or "CompanyName announces Series X"
        patterns = [
            r'^([A-Z][a-zA-Z0-9\s]+?)\s+(?:raises|secures|closes|announces)',
            r'^([A-Z][a-zA-Z0-9\s]+?),?\s+(?:a |the )?(?:startup|company)',
            r'(?:startup|company)\s+([A-Z][a-zA-Z0-9\s]+?)\s+(?:raises|secures)',
        ]
        
        company_name = None
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                company_name = match.group(1).strip()
                # Clean up common suffixes
                company_name = re.sub(r'\s+(Inc|LLC|Ltd|Corp)\.?$', '', company_name)
                if len(company_name) > 2 and len(company_name) < 50:
                    break
                company_name = None
        
        if not company_name:
            return None
            
        # Try to extract funding amount
        amount_match = re.search(r'\$(\d+(?:\.\d+)?)\s*([MB])', text, re.IGNORECASE)
        amount = f"${amount_match.group(1)}{amount_match.group(2).upper()}" if amount_match else "Undisclosed"
        
        # Map to source ID
        source_map = {
            'Series A': 'series_a',
            'Series B': 'series_b', 
            'Series C': 'series_c',
            'Series D': 'series_d',
            'Series E': 'series_e',
        }
        
        return FundedCompany(
            name=company_name,
            funding_round=source_map.get(funding_round, 'series_a'),
            amount=amount,
            date=datetime.now().strftime("%Y-%m-%d"),
            industry="Technology",
        )

    def find_careers_page(self, company_name: str) -> Optional[str]:
        """
        Find the careers/jobs page for a company.
        """
        queries = [
            f'{company_name} careers',
            f'{company_name} jobs',
            f'site:{company_name.lower().replace(" ", "")}.com careers',
        ]
        
        for query in queries:
            results = self.search_google_api(query)
            if not results:
                results = self.search_google_scrape(query)
                self.random_delay(3, 6)
            
            for result in results:
                link = result.get("link", "")
                # Look for career page indicators
                if any(keyword in link.lower() for keyword in ['career', 'job', 'hiring', 'work-with-us', 'join']):
                    return link
                # Also accept main company domain
                if company_name.lower().replace(' ', '') in link.lower():
                    return link
                    
        return None

    def scrape_careers_page(self, company: FundedCompany, careers_url: str) -> List[Job]:
        """
        Scrape job listings from a careers page.
        """
        jobs = []
        
        if not self.driver:
            self.setup_driver()
            
        try:
            self.driver.get(careers_url)
            self.random_delay(2, 4)
            
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            # Try to find Greenhouse/Lever iframes or embedded job boards
            iframes = soup.select('iframe[src*="greenhouse"], iframe[src*="lever"], iframe[src*="jobs"]')
            if iframes:
                # Get iframe URL and scrape directly
                for iframe in iframes:
                    iframe_url = iframe.get('src')
                    if iframe_url:
                        if 'greenhouse' in iframe_url:
                            jobs.extend(self._scrape_greenhouse_iframe(company, iframe_url))
                        elif 'lever' in iframe_url:
                            jobs.extend(self._scrape_lever_iframe(company, iframe_url))
            
            # Also try direct scraping
            job_selectors = [
                'a[href*="/job"]',
                'a[href*="/jobs/"]',
                'a[href*="/position"]',
                'a[href*="/opening"]',
                '.job-listing a',
                '.job-card a',
                '[class*="job"] a',
                '[class*="career"] a[href]',
                'li[class*="job"] a',
            ]
            
            found_urls = set()
            for selector in job_selectors:
                elements = soup.select(selector)
                for elem in elements:
                    href = elem.get('href', '')
                    text = elem.get_text(strip=True)
                    
                    # Filter out navigation links
                    if (text and len(text) > 5 and len(text) < 200 
                        and href not in found_urls
                        and is_target_job(text)
                        and not any(skip in text.lower() for skip in ['login', 'sign', 'about', 'contact', 'blog'])):
                        
                        found_urls.add(href)
                        
                        # Build full URL
                        if href.startswith('/'):
                            parsed = urlparse(careers_url)
                            href = f"{parsed.scheme}://{parsed.netloc}{href}"
                        elif not href.startswith('http'):
                            href = f"{careers_url.rstrip('/')}/{href}"
                        
                        job = Job(
                            id=f"{company.funding_round}_{company.name.lower().replace(' ', '_')}_{hash(href)}",
                            title=text,
                            company=company.name,
                            location="See listing",
                            type="Full-time",
                            posted=datetime.now().strftime("%Y-%m-%d"),
                            source=company.funding_round,
                            department="General",
                            salary=None,
                            url=href,
                            funding=f"{company.funding_round.replace('_', ' ').title()} - {company.amount}",
                        )
                        jobs.append(job)
            
            logger.info(f"Found {len(jobs)} jobs at {company.name}")
            
        except Exception as e:
            logger.error(f"Error scraping {company.name}: {e}")
            
        return jobs

    def _scrape_greenhouse_iframe(self, company: FundedCompany, iframe_url: str) -> List[Job]:
        """Scrape Greenhouse embedded job board."""
        jobs = []
        try:
            # Extract board token
            match = re.search(r'boards\.greenhouse\.io/(\w+)', iframe_url)
            if match:
                board_token = match.group(1)
                api_url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs"
                response = requests.get(api_url, timeout=30)
                response.raise_for_status()
                
                for job_data in response.json().get("jobs", []):
                    title = job_data.get("title", "")
                    if not is_target_job(title):
                        continue
                        
                    job = Job(
                        id=f"{company.funding_round}_{company.name.lower().replace(' ', '_')}_{job_data['id']}",
                        title=title,
                        company=company.name,
                        location=job_data.get("location", {}).get("name", "Remote"),
                        type="Full-time",
                        posted=job_data.get("updated_at", "")[:10],
                        source=company.funding_round,
                        department=job_data.get("departments", [{}])[0].get("name", "General") if job_data.get("departments") else "General",
                        salary=None,
                        url=job_data.get("absolute_url", ""),
                        funding=f"{company.funding_round.replace('_', ' ').title()} - {company.amount}",
                    )
                    jobs.append(job)
        except Exception as e:
            logger.error(f"Error scraping Greenhouse for {company.name}: {e}")
        return jobs

    def _scrape_lever_iframe(self, company: FundedCompany, iframe_url: str) -> List[Job]:
        """Scrape Lever embedded job board."""
        jobs = []
        try:
            # Extract company slug
            match = re.search(r'jobs\.lever\.co/(\w+)', iframe_url)
            if match:
                company_slug = match.group(1)
                api_url = f"https://api.lever.co/v0/postings/{company_slug}"
                response = requests.get(api_url, timeout=30)
                response.raise_for_status()
                
                for job_data in response.json():
                    title = job_data.get("text", "")
                    if not is_target_job(title):
                        continue
                        
                    job = Job(
                        id=f"{company.funding_round}_{company.name.lower().replace(' ', '_')}_{job_data['id']}",
                        title=title,
                        company=company.name,
                        location=job_data.get("categories", {}).get("location", "Remote"),
                        type=job_data.get("categories", {}).get("commitment", "Full-time"),
                        posted=datetime.fromtimestamp(job_data.get("createdAt", 0) / 1000).strftime("%Y-%m-%d"),
                        source=company.funding_round,
                        department=job_data.get("categories", {}).get("team", "General"),
                        salary=None,
                        url=job_data.get("hostedUrl", ""),
                        funding=f"{company.funding_round.replace('_', ' ').title()} - {company.amount}",
                    )
                    jobs.append(job)
        except Exception as e:
            logger.error(f"Error scraping Lever for {company.name}: {e}")
        return jobs

    def scrape_all(self, days_back: int = 60, max_companies: Optional[int] = None) -> List[Job]:
        """
        Full pipeline:
        1. Find recently funded companies
        2. Find their careers pages
        3. Scrape jobs from those pages
        """
        self.setup_driver()
        
        # Step 1: Find funded companies
        logger.info(f"Finding companies funded in the last {days_back} days...")
        companies = self.find_funded_companies(days_back)
        
        if max_companies:
            companies = companies[:max_companies]
        
        logger.info(f"Found {len(companies)} funded companies")
        
        # Step 2 & 3: Find careers pages and scrape jobs
        for company in companies:
            logger.info(f"Processing {company.name}...")
            
            careers_url = self.find_careers_page(company.name)
            if careers_url:
                company.careers_url = careers_url
                jobs = self.scrape_careers_page(company, careers_url)
                self.jobs.extend(jobs)
            else:
                logger.warning(f"Could not find careers page for {company.name}")
                
            self.random_delay(3, 6)
        
        self.close_driver()
        return self.jobs
    
    def save_companies_to_json(self, filepath: str = "funded_companies.json"):
        """Save discovered companies to JSON."""
        with open(filepath, 'w') as f:
            json.dump([asdict(c) for c in self.funded_companies], f, indent=2)
        logger.info(f"Saved {len(self.funded_companies)} companies to {filepath}")
    
    def save_jobs_to_json(self, filepath: str = "startup_jobs.json"):
        """Save scraped jobs to JSON."""
        with open(filepath, 'w') as f:
            json.dump([job.to_dict() for job in self.jobs], f, indent=2)
        logger.info(f"Saved {len(self.jobs)} jobs to {filepath}")
        
    def save_jobs_to_csv(self, filepath: str = "startup_jobs.csv"):
        """Save scraped jobs to CSV."""
        df = pd.DataFrame([job.to_dict() for job in self.jobs])
        df.to_csv(filepath, index=False)
        logger.info(f"Saved {len(self.jobs)} jobs to {filepath}")


if __name__ == "__main__":
    # You can optionally provide Google Custom Search API credentials for better results
    # Get them from: https://developers.google.com/custom-search/v1/introduction
    scraper = StartupFundingScraper(
        headless=True,
        # google_api_key="YOUR_API_KEY",  # Optional
        # google_cse_id="YOUR_CSE_ID",     # Optional
    )
    
    logger.info("Starting startup funding scraper...")
    
    # Run the full pipeline
    jobs = scraper.scrape_all(
        days_back=60,      # Look back 60 days
        max_companies=10,  # Limit for testing (remove for full scrape)
    )
    
    # Save results
    scraper.save_companies_to_json("data/funded_companies.json")
    scraper.save_jobs_to_json("data/startup_jobs.json")
    scraper.save_jobs_to_csv("data/startup_jobs.csv")
    
    logger.info(f"Scraping complete. Found {len(jobs)} total jobs from funded startups.")
