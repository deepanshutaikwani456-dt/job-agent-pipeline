"""
Recruiter & Employee Referral Outreach Engine.
Generates tailored LinkedIn connection notes, peer referral messages, and recruiter cold emails
along with one-click LinkedIn people search queries.
"""

import os
import json
import urllib.parse
from typing import Dict, Any, List
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from src.db import get_actionable_jobs, update_job_outreach, mark_outreach_sent

load_dotenv()
console = Console()

PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))
OUTPUT_OUTREACH_DIR = os.path.join(PROJECT_ROOT, "output", "outreach")
MASTER_PROFILE_PATH = os.path.join(PROJECT_ROOT, "config", "master_profile.json")

os.makedirs(OUTPUT_OUTREACH_DIR, exist_ok=True)


def load_master_profile() -> Dict[str, Any]:
    with open(MASTER_PROFILE_PATH, "r") as f:
        return json.load(f)


def build_linkedin_search_urls(company: str) -> Dict[str, str]:
    """Generates direct LinkedIn search URLs for key hiring personas at the target company."""
    clean_company = company.replace("LLC", "").replace("Inc", "").replace("Ltd", "").strip()
    encoded_comp = urllib.parse.quote(clean_company)
    
    return {
        "recruiters": f"https://www.linkedin.com/search/results/people/?keywords={encoded_comp}%20technical%20recruiter",
        "engineering_managers": f"https://www.linkedin.com/search/results/people/?keywords={encoded_comp}%20engineering%20manager",
        "peer_engineers": f"https://www.linkedin.com/search/results/people/?keywords={encoded_comp}%20software%20engineer",
        "company_people_page": f"https://www.linkedin.com/company/{urllib.parse.quote(clean_company.lower().replace(' ', '-'))}/people/"
    }


def generate_outreach_copy(job: Dict[str, Any], profile: Dict[str, Any]) -> Dict[str, Any]:
    """Generates tailored outreach messages for LinkedIn and Email."""
    api_key = os.getenv("GEMINI_API_KEY")
    title = job.get("title", "Software Engineer")
    company = job.get("company", "the company")
    job_url = job.get("job_url", "")
    
    # Heuristic / high-converting template generator
    conn_note = (
        f"Hi [Name], saw the {title} opening at {company}. "
        f"I'm an Agentic AI & Full Stack dev (Next.js/Python) who architected multi-agent LLM systems & high-scale SaaS at Aganitha. "
        f"Would love to connect regarding the role!"
    )[:298] # Enforce strict LinkedIn 300 char limit

    referral_msg = f"""Hi [Name],

I came across your profile while researching {company}'s engineering team and was really impressed by the work you're doing.

I'm an Agentic AI Developer & Full Stack Engineer with 2.5+ years of experience building multi-agent LLM platforms (orchestrating 13+ tools) and high-performance Next.js/FastAPI apps. 

I recently noticed the {title} opening at {company} and believe my technical background strongly aligns with what the team is solving. 

If you're open to it, could I share my 1-page tailored resume for a referral, or connect briefly? Any guidance would mean a lot!

Best regards,
Deepanshu Taikwani
LinkedIn: {profile['personal']['linkedin']}
Phone: {profile['personal']['phone']}"""

    cold_email = f"""Subject: {title} Application - Deepanshu Taikwani (Agentic AI & Full Stack Developer)

Dear [Hiring Manager / Recruiter Name],

I hope this email finds you well.

I am reaching out regarding the {title} position at {company}. With 2.5+ years of hands-on experience in production agentic AI systems and high-scale full-stack platforms, I've delivered solutions that directly drive product velocity:

• Agentic AI Platform: Architected a multi-agent LLM system orchestrating 13+ tools with Next.js & Node.js, cutting manual workflow time by 25% for 60+ scientists across 3+ biopharma enterprise clients.
• Scalable Full Stack SaaS: Engineered the frontend of DBTIPS (handling 50,000+ records in React 18 & TypeScript), optimizing code-splitting to reduce bundle size by 70% and accelerate page loads to sub-500ms.
• Autonomous AI Pipelines: Built BioWatch using Google ADK, Gemini API, FastAPI, Celery, and Redis for automated query parsing and research tracking.

I have attached my tailored 1-page resume and would welcome the opportunity to discuss how my skill set can support {company}'s goals.

Best regards,

Deepanshu Taikwani
Portfolio / LinkedIn: {profile['personal']['linkedin']}
Phone: {profile['personal']['phone']}
Email: {profile['personal']['email']}"""

    # If Gemini API key is available, enhance with deep JD context
    if api_key:
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=api_key)
            prompt = f"""
Write 3 high-converting, professional networking outreach messages for this candidate and job.

JOB: {title} at {company}
DESCRIPTION EXCERPT: {job.get('description', '')[:2000]}
CANDIDATE: Deepanshu Taikwani (Agentic AI Developer | Full Stack Engineer: multi-agent LLMs, Next.js, Python, FastAPI, Playwright)

Generate JSON matching:
{{
  "linkedin_connection_note": "<STRICTLY under 295 characters note for LinkedIn connection request>",
  "peer_referral_message": "<Polite 3-paragraph LinkedIn message asking an engineer/alumni for an internal referral>",
  "recruiter_cold_email": "<Punchy, 3-bullet email to recruiter with Subject line and body>"
}}
"""
            resp = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.3)
            )
            data = json.loads(resp.text)
            conn_note = data.get("linkedin_connection_note", conn_note)[:298]
            referral_msg = data.get("peer_referral_message", referral_msg)
            cold_email = data.get("recruiter_cold_email", cold_email)
        except Exception:
            pass

    search_urls = build_linkedin_search_urls(company)

    return {
        "company": company,
        "job_title": title,
        "job_url": job_url,
        "linkedin_search_urls": search_urls,
        "linkedin_connection_note": conn_note,
        "peer_referral_message": referral_msg,
        "recruiter_cold_email": cold_email
    }


def generate_outreach_packets(min_score: float = 75.0, limit: int = 10) -> int:
    """Generates outreach packets for all top matching jobs."""
    profile = load_master_profile()
    jobs = get_actionable_jobs(min_score=min_score)[:limit]
    
    if not jobs:
        console.print(f"[yellow]No actionable jobs found with score >= {min_score}%.[/yellow]")
        return 0

    console.print(f"[cyan]📬 Generating Recruiter & Referral Outreach Packets for {len(jobs)} top jobs...[/cyan]")
    count = 0
    for job in jobs:
        clean_company = "".join(c for c in job.get("company", "Company") if c.isalnum() or c in ("-", "_")).rstrip()
        job_id = job.get("job_id", "job")
        
        outreach_file = os.path.join(OUTPUT_OUTREACH_DIR, f"{clean_company}_{job_id}_outreach.json")
        data = generate_outreach_copy(job, profile)
        
        with open(outreach_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

        update_job_outreach(job["job_id"], data)
        console.print(f"  • [green]✓[/green] [bold]{job.get('company')}[/] ({job.get('title')[:30]}): Saved outreach packet.")
        count += 1

    console.print(f"[bold green]🎉 Generated {count} recruiter & referral packets in output/outreach/![/bold green]")
    return count


def display_outreach_for_job(job_id: str):
    """Displays the outreach options for a single job."""
    from src.db import get_all_jobs
    all_jobs = get_all_jobs()
    matching = [j for j in all_jobs if j.get("job_id") == job_id or str(j.get("id")) == job_id]
    
    if not matching:
        console.print(f"[red]Job with ID '{job_id}' not found.[/red]")
        return

    job = matching[0]
    outreach_raw = job.get("outreach_data")
    if not outreach_raw:
        profile = load_master_profile()
        data = generate_outreach_copy(job, profile)
        update_job_outreach(job["job_id"], data)
    else:
        data = json.loads(outreach_raw)

    console.print(Panel(
        f"[bold cyan]{job.get('title')}[/bold cyan] at [bold green]{job.get('company')}[/bold green]\n"
        f"Match Score: [bold]{int(job.get('match_score') or 0)}%[/bold] | Status: {job.get('status')}",
        title="🤝 Recruiter & Referral Hub"
    ))

    # Links table
    urls = data.get("linkedin_search_urls", {})
    t = Table(title="1-Click People Finder (LinkedIn)", show_lines=True)
    t.add_column("Target Persona", style="bold")
    t.add_column("LinkedIn Search Link", style="cyan")
    t.add_row("Recruiters / Talent Acquisition", urls.get("recruiters", ""))
    t.add_row("Engineering Managers & Leads", urls.get("engineering_managers", ""))
    t.add_row("Peer Full Stack / AI Engineers", urls.get("peer_engineers", ""))
    console.print(t)

    # Message Variants
    console.print(Panel(data.get("linkedin_connection_note", ""), title="[bold]Variant 1: LinkedIn Connection Note (<= 300 chars)[/bold]", border_style="blue"))
    console.print(Panel(data.get("peer_referral_message", ""), title="[bold]Variant 2: Peer Referral Request (For Engineers / Alumni)[/bold]", border_style="green"))
    console.print(Panel(data.get("recruiter_cold_email", ""), title="[bold]Variant 3: Cold Email / InMail to Hiring Manager[/bold]", border_style="magenta"))


if __name__ == "__main__":
    generate_outreach_packets()
