"""
Job Tracker - Main Orchestrator
Combines NASDAQ 100 and Startup funding scrapers to build a comprehensive job database.

Usage:
    python main.py [--nasdaq-only] [--startups-only] [--days 60] [--limit 10]
    
Example:
    python main.py                    # Full scrape
    python main.py --nasdaq-only      # Only NASDAQ 100
    python main.py --limit 5          # Test with 5 companies each
    
Requirements:
    pip install -r requirements.txt
"""

import argparse
import json
import os
from datetime import datetime
from typing import List
import logging

from nasdaq_scraper import NASDAQScraper, Job as NasdaqJob
from startup_scraper import StartupFundingScraper, Job as StartupJob

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(name)s - %(message)s',
    handlers=[
        logging.FileHandler('job_tracker.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def ensure_data_dir():
    """Create data directory if it doesn't exist."""
    os.makedirs("data", exist_ok=True)


def combine_jobs(nasdaq_jobs: List[dict], startup_jobs: List[dict]) -> List[dict]:
    """
    Combine jobs from both sources, removing duplicates.
    """
    all_jobs = []
    seen_titles = set()
    
    for job in nasdaq_jobs + startup_jobs:
        # Simple deduplication by title + company
        key = f"{job['title'].lower()}_{job['company'].lower()}"
        if key not in seen_titles:
            seen_titles.add(key)
            all_jobs.append(job)
    
    # Sort by posted date (newest first)
    all_jobs.sort(key=lambda x: x.get('posted', ''), reverse=True)
    
    return all_jobs


def generate_summary(all_jobs: List[dict]) -> dict:
    """Generate summary statistics."""
    nasdaq_count = sum(1 for j in all_jobs if j['source'] == 'nasdaq100')
    startup_count = len(all_jobs) - nasdaq_count
    
    companies = set(j['company'] for j in all_jobs)
    departments = {}
    locations = {}
    
    for job in all_jobs:
        dept = job.get('department', 'General')
        departments[dept] = departments.get(dept, 0) + 1
        
        loc = job.get('location', 'Unknown')
        locations[loc] = locations.get(loc, 0) + 1
    
    return {
        "total_jobs": len(all_jobs),
        "nasdaq_100_jobs": nasdaq_count,
        "startup_jobs": startup_count,
        "unique_companies": len(companies),
        "top_departments": dict(sorted(departments.items(), key=lambda x: x[1], reverse=True)[:10]),
        "top_locations": dict(sorted(locations.items(), key=lambda x: x[1], reverse=True)[:10]),
        "last_updated": datetime.now().isoformat(),
    }


def export_for_frontend(all_jobs: List[dict], filepath: str = "data/jobs_frontend.json"):
    """
    Export jobs in a format ready for the React frontend.
    """
    # Add emoji logos based on company names (for demo)
    logo_map = {
        "apple": "🍎", "microsoft": "🪟", "amazon": "📦", "google": "🔍",
        "meta": "♾️", "nvidia": "🎮", "tesla": "🚗", "netflix": "🎬",
        "adobe": "🎨", "salesforce": "☁️", "oracle": "🗄️", "cisco": "🌐",
        "intel": "💻", "amd": "⚡", "paypal": "💳", "uber": "🚕",
        "airbnb": "🏠", "shopify": "🛒", "zoom": "📹", "slack": "💬",
    }
    
    for job in all_jobs:
        company_lower = job['company'].lower()
        job['logo'] = logo_map.get(company_lower, "🚀")
    
    with open(filepath, 'w') as f:
        json.dump(all_jobs, f, indent=2)
    
    logger.info(f"Exported {len(all_jobs)} jobs for frontend to {filepath}")


def main():
    parser = argparse.ArgumentParser(description="Job Tracker - Scrape jobs from NASDAQ 100 and funded startups")
    parser.add_argument('--nasdaq-only', action='store_true', help='Only scrape NASDAQ 100 companies')
    parser.add_argument('--startups-only', action='store_true', help='Only scrape funded startups')
    parser.add_argument('--days', type=int, default=60, help='Days to look back for startup funding (default: 60)')
    parser.add_argument('--limit', type=int, default=None, help='Limit number of companies to scrape (for testing)')
    parser.add_argument('--headless', action='store_true', default=True, help='Run browser in headless mode')
    parser.add_argument('--google-api-key', type=str, help='Google Custom Search API key')
    parser.add_argument('--google-cse-id', type=str, help='Google Custom Search Engine ID')
    
    args = parser.parse_args()
    
    ensure_data_dir()
    
    nasdaq_jobs = []
    startup_jobs = []
    
    # Scrape NASDAQ 100
    if not args.startups_only:
        logger.info("=" * 50)
        logger.info("Starting NASDAQ 100 scraper...")
        logger.info("=" * 50)
        
        nasdaq_scraper = NASDAQScraper(headless=args.headless)
        try:
            jobs = nasdaq_scraper.scrape_all(limit=args.limit)
            nasdaq_jobs = [j.to_dict() for j in jobs]
            nasdaq_scraper.save_to_json("data/nasdaq_jobs.json")
            nasdaq_scraper.save_to_csv("data/nasdaq_jobs.csv")
        except Exception as e:
            logger.error(f"NASDAQ scraper failed: {e}")
        finally:
            nasdaq_scraper.close_driver()
    
    # Scrape Funded Startups
    if not args.nasdaq_only:
        logger.info("=" * 50)
        logger.info("Starting Startup Funding scraper...")
        logger.info("=" * 50)
        
        startup_scraper = StartupFundingScraper(
            headless=args.headless,
            google_api_key=args.google_api_key,
            google_cse_id=args.google_cse_id,
        )
        try:
            jobs = startup_scraper.scrape_all(
                days_back=args.days,
                max_companies=args.limit
            )
            startup_jobs = [j.to_dict() for j in jobs]
            startup_scraper.save_companies_to_json("data/funded_companies.json")
            startup_scraper.save_jobs_to_json("data/startup_jobs.json")
            startup_scraper.save_jobs_to_csv("data/startup_jobs.csv")
        except Exception as e:
            logger.error(f"Startup scraper failed: {e}")
        finally:
            startup_scraper.close_driver()
    
    # Combine and export
    logger.info("=" * 50)
    logger.info("Combining results...")
    logger.info("=" * 50)
    
    all_jobs = combine_jobs(nasdaq_jobs, startup_jobs)
    
    # Save combined results
    with open("data/all_jobs.json", 'w') as f:
        json.dump(all_jobs, f, indent=2)
    
    # Generate summary
    summary = generate_summary(all_jobs)
    with open("data/summary.json", 'w') as f:
        json.dump(summary, f, indent=2)
    
    # Export for frontend
    export_for_frontend(all_jobs)
    
    # Print summary
    logger.info("=" * 50)
    logger.info("SCRAPING COMPLETE")
    logger.info("=" * 50)
    logger.info(f"Total jobs found: {summary['total_jobs']}")
    logger.info(f"  - NASDAQ 100: {summary['nasdaq_100_jobs']}")
    logger.info(f"  - Funded Startups: {summary['startup_jobs']}")
    logger.info(f"Unique companies: {summary['unique_companies']}")
    logger.info(f"Data saved to ./data/")
    
    return all_jobs


if __name__ == "__main__":
    main()
