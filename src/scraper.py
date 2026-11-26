"""
Job search and scraper engine using JobSpy.
Aggregates job listings across LinkedIn, Indeed, Glassdoor, and ZipRecruiter.
"""

import os
import yaml
import logging
from typing import List, Dict, Any, Optional
import pandas as pd
from rich.console import Console
from rich.table import Table

from jobspy import scrape_jobs
from src.db import save_jobs

console = Console()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def load_config() -> Dict[str, Any]:
    config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config", "settings.yaml")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def scrape_role_jobs(
    role: str,
    location: str = "India",
    sites: Optional[List[str]] = None,
    results_wanted: int = 15,
    hours_old: int = 168,
    is_remote: Optional[bool] = None
) -> List[Dict[str, Any]]:
    """Scrapes jobs for a specific role and location using JobSpy."""
    if not sites:
        sites = ["linkedin", "indeed", "glassdoor", "zip_recruiter"]
        
    country_indeed = "india" if any(loc in location.lower() for loc in ["india", "bangalore", "hyderabad", "delhi", "pune", "mumbai", "gurgaon"]) else "usa"
    
    console.print(f"[cyan]🔎 Scraping jobs for:[/cyan] [bold]{role}[/bold] in [bold]{location}[/bold] across {sites}...")
    
    try:
        kwargs = {
            "site_name": sites,
            "search_term": role,
            "location": location,
            "results_wanted": results_wanted,
            "hours_old": hours_old,
            "country_indeed": country_indeed,
            "description_format": "markdown",
            "fetch_description": True,
            "linkedin_fetch_description": True,
            "verbose": 0,
        }
        if is_remote is not None:
            kwargs["is_remote"] = is_remote

        df: pd.DataFrame = scrape_jobs(**kwargs)
        
        if df.empty:
            console.print(f"[yellow]⚠️  No listings returned for '{role}' in '{location}'.[/yellow]")
            return []
            
        jobs_list = []
        for _, row in df.iterrows():
            # Generate deterministic job ID
            site = str(row.get("site", "web")).lower()
            job_url = str(row.get("job_url", "")).strip()
            title = str(row.get("title", "")).strip()
            company = str(row.get("company", "")).strip()
            
            raw_id = row.get("id")
            if raw_id and pd.notna(raw_id):
                job_id = f"{site}_{raw_id}"
            elif job_url:
                job_id = f"{site}_{abs(hash(job_url))}"
            else:
                job_id = f"{site}_{abs(hash(title + company))}"

            job_dict = {
                "job_id": job_id,
                "title": title,
                "company": company,
                "location": str(row.get("location", location) or location),
                "job_url": job_url,
                "site": site,
                "job_type": str(row.get("job_type", "") if pd.notna(row.get("job_type")) else ""),
                "date_posted": str(row.get("date_posted", "") if pd.notna(row.get("date_posted")) else ""),
                "description": str(row.get("description", "") if pd.notna(row.get("description")) else ""),
            }
            jobs_list.append(job_dict)
            
        return jobs_list
    except Exception as e:
        console.print(f"[red]❌ Error scraping {role}: {e}[/red]")
        return []


def run_discovery(roles_override: Optional[List[str]] = None, locations_override: Optional[List[str]] = None) -> int:
    """Runs the discovery process across all configured target roles and locations."""
    config = load_config()
    search_cfg = config.get("search", {})
    
    roles = roles_override or search_cfg.get("roles", ["Full Stack Developer"])
    locations = locations_override or search_cfg.get("locations", ["India", "Remote"])
    sites = search_cfg.get("sites", ["linkedin", "indeed"])
    results_per_role = search_cfg.get("results_per_role", 10)
    hours_old = search_cfg.get("hours_old", 168)
    is_remote = search_cfg.get("is_remote")

    total_new = 0
    
    for role in roles:
        for location in locations:
            jobs = scrape_role_jobs(
                role=role,
                location=location,
                sites=sites,
                results_wanted=results_per_role,
                hours_old=hours_old,
                is_remote=is_remote
            )
            if jobs:
                inserted = save_jobs(jobs)
                total_new += inserted
                console.print(f"[green]✓ Found {len(jobs)} jobs ({inserted} new) for '{role}' in '{location}'.[/green]")

    console.print(f"\n[bold green]🎉 Discovery complete! Added {total_new} new jobs to the pipeline.[/bold green]")
    return total_new


if __name__ == "__main__":
    run_discovery()
