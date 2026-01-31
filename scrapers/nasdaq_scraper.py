"""
NASDAQ 100 Job Scraper
Scrapes career pages from NASDAQ 100 companies to find job listings.

Usage:
    python nasdaq_scraper.py
    
Requirements:
    pip install requests beautifulsoup4 selenium webdriver-manager pandas
"""

import json
import time
import random
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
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
    import re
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
class Job:
    id: str
    title: str
    company: str
    location: str
    type: str  # Full-time, Part-time, Contract
    posted: str
    source: str  # nasdaq100, series_a, etc.
    department: str
    salary: Optional[str]
    url: str
    description: Optional[str] = None
    
    def to_dict(self):
        return asdict(self)


# NASDAQ 100 Companies and their career page URLs
# Note: These URLs may change - verify before running
NASDAQ_100_CAREER_PAGES = {
    "Apple": "https://jobs.apple.com/en-us/search",
    "Microsoft": "https://careers.microsoft.com/us/en/search-results",
    "Amazon": "https://www.amazon.jobs/en/search",
    "NVIDIA": "https://nvidia.wd5.myworkdayjobs.com/NVIDIAExternalCareerSite",
    "Alphabet (Google)": "https://www.google.com/about/careers/applications/jobs/results",
    "Meta": "https://www.metacareers.com/jobs",
    "Tesla": "https://www.tesla.com/careers/search",
    "Broadcom": "https://broadcom.wd1.myworkdayjobs.com/External_Career",
    "Costco": "https://www.costco.com/jobs.html",
    "Netflix": "https://jobs.netflix.com/search",
    "AMD": "https://careers.amd.com/careers-home/jobs",
    "Adobe": "https://careers.adobe.com/us/en/search-results",
    "Salesforce": "https://careers.salesforce.com/en/jobs/",
    "Oracle": "https://careers.oracle.com/jobs/",
    "Cisco": "https://jobs.cisco.com/jobs/SearchJobs",
    "Qualcomm": "https://careers.qualcomm.com/careers",
    "Intel": "https://jobs.intel.com/en/search-jobs",
    "Intuit": "https://careers.intuit.com/",
    "Texas Instruments": "https://careers.ti.com/search-jobs/",
    "Applied Materials": "https://careers.appliedmaterials.com/careers",
    "Booking Holdings": "https://careers.bookingholdings.com/",
    "Airbnb": "https://careers.airbnb.com/positions/",
    "Uber": "https://www.uber.com/us/en/careers/list/",
    "PayPal": "https://paypal.eightfold.ai/careers",
    "Palo Alto Networks": "https://jobs.paloaltonetworks.com/en/jobs/",
    "Synopsys": "https://sjobs.brassring.com/TGnewUI/Search/Home/Home",
    "ServiceNow": "https://careers.servicenow.com/jobs/",
    "Lam Research": "https://careers.lamresearch.com/",
    "Micron": "https://micron.eightfold.ai/careers",
    "KLA": "https://careers.kla.com/",
    "Autodesk": "https://www.autodesk.com/careers/overview",
    "Crowdstrike": "https://www.crowdstrike.com/careers/",
    "Workday": "https://workday.wd5.myworkdayjobs.com/Workday",
    "Datadog": "https://careers.datadoghq.com/",
    "MongoDB": "https://www.mongodb.com/careers",
    "Fortinet": "https://fortinet.wd1.myworkdayjobs.com/Fortinet_Careers",
    "Zscaler": "https://www.zscaler.com/careers",
    "Splunk": "https://www.splunk.com/en_us/careers.html",
    "Atlassian": "https://www.atlassian.com/company/careers",
    "DocuSign": "https://careers.docusign.com/",
    "Zoom": "https://careers.zoom.us/",
    "Okta": "https://www.okta.com/company/careers/",
    "Snowflake": "https://careers.snowflake.com/us/en",
    "Cloudflare": "https://www.cloudflare.com/careers/jobs/",
    "Twilio": "https://www.twilio.com/en-us/company/jobs",
    "HubSpot": "https://www.hubspot.com/careers/jobs",
    "Shopify": "https://www.shopify.com/careers",
    "Block (Square)": "https://block.xyz/careers",
    "DoorDash": "https://careers.doordash.com/",
    "Pinterest": "https://www.pinterestcareers.com/",
    "Snap": "https://careers.snap.com/",
    # Add more as needed...
}


class NASDAQScraper:
    """Scraper for NASDAQ 100 company career pages."""
    
    def __init__(self, headless: bool = True):
        self.headless = headless
        self.driver = None
        self.jobs: List[Job] = []
        
    def setup_driver(self):
        """Initialize Selenium WebDriver."""
        options = Options()
        if self.headless:
            options.add_argument("--headless")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
        
    def close_driver(self):
        """Close the WebDriver."""
        if self.driver:
            self.driver.quit()
            
    def random_delay(self, min_sec: float = 1, max_sec: float = 3):
        """Add random delay to avoid detection."""
        time.sleep(random.uniform(min_sec, max_sec))

    def scrape_greenhouse_jobs(self, company: str, board_token: str) -> List[Job]:
        """
        Scrape jobs from Greenhouse-powered career pages.
        Many tech companies use Greenhouse for their ATS.
        """
        jobs = []
        api_url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs"
        
        try:
            response = requests.get(api_url, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            for job_data in data.get("jobs", []):
                title = job_data.get("title", "")
                if not is_target_job(title):
                    continue
                    
                job = Job(
                    id=f"nasdaq_{company.lower().replace(' ', '_')}_{job_data['id']}",
                    title=title,
                    company=company,
                    location=job_data.get("location", {}).get("name", "Remote"),
                    type="Full-time",
                    posted=job_data.get("updated_at", "")[:10],
                    source="nasdaq100",
                    department=job_data.get("departments", [{}])[0].get("name", "General") if job_data.get("departments") else "General",
                    salary=None,
                    url=job_data.get("absolute_url", ""),
                )
                jobs.append(job)
                
            logger.info(f"Found {len(jobs)} jobs at {company}")
            
        except Exception as e:
            logger.error(f"Error scraping {company}: {e}")
            
        return jobs
    
    def scrape_lever_jobs(self, company: str, company_slug: str) -> List[Job]:
        """
        Scrape jobs from Lever-powered career pages.
        """
        jobs = []
        api_url = f"https://api.lever.co/v0/postings/{company_slug}"
        
        try:
            response = requests.get(api_url, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            for job_data in data:
                title = job_data.get("text", "")
                if not is_target_job(title):
                    continue
                    
                job = Job(
                    id=f"nasdaq_{company.lower().replace(' ', '_')}_{job_data['id']}",
                    title=title,
                    company=company,
                    location=job_data.get("categories", {}).get("location", "Remote"),
                    type=job_data.get("categories", {}).get("commitment", "Full-time"),
                    posted=datetime.fromtimestamp(job_data.get("createdAt", 0) / 1000).strftime("%Y-%m-%d"),
                    source="nasdaq100",
                    department=job_data.get("categories", {}).get("team", "General"),
                    salary=None,
                    url=job_data.get("hostedUrl", ""),
                )
                jobs.append(job)
                
            logger.info(f"Found {len(jobs)} jobs at {company}")
            
        except Exception as e:
            logger.error(f"Error scraping {company}: {e}")
            
        return jobs

    def scrape_workday_jobs(self, company: str, url: str) -> List[Job]:
        """
        Scrape jobs from Workday-powered career pages.
        Requires Selenium due to JavaScript rendering.
        """
        jobs = []
        
        if not self.driver:
            self.setup_driver()
            
        try:
            self.driver.get(url)
            self.random_delay(2, 4)
            
            # Wait for job listings to load
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "[data-automation-id='jobTitle']"))
            )
            
            # Scroll to load more jobs
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            while True:
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                self.random_delay(1, 2)
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                if new_height == last_height:
                    break
                last_height = new_height
            
            # Parse job listings
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            job_cards = soup.select("[data-automation-id='job']")
            
            for card in job_cards:
                title_elem = card.select_one("[data-automation-id='jobTitle']")
                location_elem = card.select_one("[data-automation-id='locationText']")
                posted_elem = card.select_one("[data-automation-id='postedDate']")
                
                if title_elem:
                    title = title_elem.text.strip()
                    if not is_target_job(title):
                        continue
                        
                    job = Job(
                        id=f"nasdaq_{company.lower().replace(' ', '_')}_{hash(title)}",
                        title=title,
                        company=company,
                        location=location_elem.text.strip() if location_elem else "Remote",
                        type="Full-time",
                        posted=datetime.now().strftime("%Y-%m-%d"),  # Workday doesn't always show dates
                        source="nasdaq100",
                        department="General",
                        salary=None,
                        url=url,
                    )
                    jobs.append(job)
                    
            logger.info(f"Found {len(jobs)} jobs at {company}")
            
        except Exception as e:
            logger.error(f"Error scraping {company} (Workday): {e}")
            
        return jobs

    def scrape_generic_page(self, company: str, url: str) -> List[Job]:
        """
        Generic scraper for career pages that don't use standard ATS.
        Uses heuristics to find job listings.
        """
        jobs = []
        
        if not self.driver:
            self.setup_driver()
            
        try:
            self.driver.get(url)
            self.random_delay(2, 4)
            
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            # Common selectors for job listings
            selectors = [
                'a[href*="/job/"]',
                'a[href*="/jobs/"]',
                'a[href*="/careers/"]',
                'a[href*="/position/"]',
                '.job-listing',
                '.job-card',
                '.job-item',
                '[class*="JobCard"]',
                '[class*="job-card"]',
                '[class*="JobListing"]',
            ]
            
            found_links = set()
            for selector in selectors:
                elements = soup.select(selector)
                for elem in elements:
                    href = elem.get('href', '')
                    text = elem.get_text(strip=True)
                    if text and len(text) > 5 and href not in found_links and is_target_job(text):
                        found_links.add(href)
                        job = Job(
                            id=f"nasdaq_{company.lower().replace(' ', '_')}_{hash(href)}",
                            title=text[:100],
                            company=company,
                            location="See listing",
                            type="Full-time",
                            posted=datetime.now().strftime("%Y-%m-%d"),
                            source="nasdaq100",
                            department="General",
                            salary=None,
                            url=href if href.startswith('http') else f"{url.rstrip('/')}/{href.lstrip('/')}",
                        )
                        jobs.append(job)
            
            logger.info(f"Found {len(jobs)} jobs at {company}")
            
        except Exception as e:
            logger.error(f"Error scraping {company}: {e}")
            
        return jobs

    def scrape_all(self, limit: Optional[int] = None) -> List[Job]:
        """
        Scrape jobs from all NASDAQ 100 companies.
        
        Args:
            limit: Maximum number of companies to scrape (for testing)
        """
        self.setup_driver()
        
        companies = list(NASDAQ_100_CAREER_PAGES.items())
        if limit:
            companies = companies[:limit]
        
        for company, url in companies:
            logger.info(f"Scraping {company}...")
            
            # Determine scraper based on URL patterns
            if "greenhouse" in url:
                # Extract board token from URL
                board_token = url.split("/")[-1]
                jobs = self.scrape_greenhouse_jobs(company, board_token)
            elif "lever" in url:
                company_slug = url.split("/")[-1]
                jobs = self.scrape_lever_jobs(company, company_slug)
            elif "workday" in url or "myworkdayjobs" in url:
                jobs = self.scrape_workday_jobs(company, url)
            else:
                jobs = self.scrape_generic_page(company, url)
            
            self.jobs.extend(jobs)
            self.random_delay(2, 5)  # Be respectful between companies
            
        self.close_driver()
        return self.jobs
    
    def save_to_json(self, filepath: str = "nasdaq_jobs.json"):
        """Save scraped jobs to JSON file."""
        with open(filepath, 'w') as f:
            json.dump([job.to_dict() for job in self.jobs], f, indent=2)
        logger.info(f"Saved {len(self.jobs)} jobs to {filepath}")
        
    def save_to_csv(self, filepath: str = "nasdaq_jobs.csv"):
        """Save scraped jobs to CSV file."""
        df = pd.DataFrame([job.to_dict() for job in self.jobs])
        df.to_csv(filepath, index=False)
        logger.info(f"Saved {len(self.jobs)} jobs to {filepath}")


# Well-known Greenhouse board tokens for major companies
GREENHOUSE_COMPANIES = {
    "Airbnb": "airbnb",
    "Cloudflare": "cloudflare",
    "DoorDash": "doordash",
    "Figma": "figma",
    "GitLab": "gitlab",
    "Notion": "notion",
    "Plaid": "plaid",
    "Ramp": "ramp",
    "Rippling": "rippling",
    "Scale AI": "scaleai",
    "Stripe": "stripe",
}

# Well-known Lever company slugs
LEVER_COMPANIES = {
    "Airtable": "airtable",
    "Databricks": "databricks",
    "Discord": "discord", 
    "Figma": "figma",
    "Postman": "postman",
}


if __name__ == "__main__":
    scraper = NASDAQScraper(headless=True)
    
    # Test with a few companies first
    logger.info("Starting NASDAQ 100 job scraper...")
    jobs = scraper.scrape_all(limit=5)  # Remove limit for full scrape
    
    # Save results
    scraper.save_to_json("data/nasdaq_jobs.json")
    scraper.save_to_csv("data/nasdaq_jobs.csv")
    
    logger.info(f"Scraping complete. Found {len(jobs)} total jobs.")
