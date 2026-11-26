#!/usr/bin/env python3
"""
Main CLI entry point for the Job Agent Pipeline.
Execute individual stages or the entire autonomous pipeline.
"""

import sys
import click
from rich.console import Console

from src.scraper import run_discovery
from src.matcher import run_scoring
from src.tailor import run_tailoring
from src.apply_bot import run_applications, login_browser_session
from src.dashboard import render_dashboard, export_web_dashboard
from src.outreach import generate_outreach_packets, display_outreach_for_job
from src.email_sender import send_recruiter_email

console = Console()


@click.group()
def cli():
    """🚀 Autonomous Job Search, Resume Tailoring, and Application Pipeline."""
    pass


@cli.command("search")
@click.option("--role", "-r", multiple=True, help="Specific role(s) to search (overrides config).")
@click.option("--location", "-l", multiple=True, help="Specific location(s) to search.")
def search_cmd(role, location):
    """1. Scrape & aggregate job listings across LinkedIn, Indeed, Glassdoor, etc."""
    roles_list = list(role) if role else None
    locs_list = list(location) if location else None
    run_discovery(roles_override=roles_list, locations_override=locs_list)


@cli.command("score")
@click.option("--limit", "-n", default=25, help="Number of unscored jobs to evaluate.")
def score_cmd(limit):
    """2. Parse job descriptions and score fit against your master profile using Gemini AI."""
    run_scoring(batch_size=limit)


@cli.command("tailor")
@click.option("--min-score", "-s", default=70.0, help="Minimum match score required to tailor resume.")
@click.option("--limit", "-n", default=10, help="Max jobs to tailor in this run.")
def tailor_cmd(min_score, limit):
    """3. Generate ATS-optimized single-page PDF resumes and targeted cover letters."""
    run_tailoring(min_score=min_score, limit=limit)


@cli.command("apply")
@click.option("--limit", "-n", default=5, help="Max jobs to review and apply to.")
def apply_cmd(limit):
    """4. Launch the Hybrid Playwright bot to auto-fill applications with human review."""
    run_applications(limit=limit)


@cli.command("login")
def login_cmd():
    """Sign into LinkedIn and Indeed once to save your session forever for auto-apply."""
    login_browser_session()


@cli.command("dashboard")
@click.option("--status", "-s", default=None, help="Filter by status (DISCOVERED, SCORED, TAILORED, APPLIED).")
@click.option("--web", is_flag=True, default=False, help="Export a standalone HTML web dashboard.")
def dashboard_cmd(status, web):
    """5. View interactive dashboard with job rankings, match scores, and status."""
    render_dashboard(status_filter=status)
    if web:
        export_web_dashboard()


@cli.command("outreach")
@click.option("--min-score", "-s", default=80.0, help="Minimum match score to generate outreach packets.")
@click.option("--limit", "-n", default=5, help="Number of jobs to generate outreach packets for.")
@click.option("--job-id", "-j", default=None, help="Display outreach copy and recruiter links for a specific job.")
def outreach_cmd(min_score, limit, job_id):
    """6. Generate Recruiter & Peer Referral outreach messages and 1-click LinkedIn search links."""
    if job_id:
        display_outreach_for_job(job_id)
    else:
        generate_outreach_packets(min_score=min_score, limit=limit)


@cli.command("send-email")
@click.option("--job-id", "-j", required=True, help="Job ID to send outreach for.")
@click.option("--to", "-t", required=True, help="Recipient email address (recruiter or employee).")
@click.option("--dry-run", is_flag=True, default=False, help="Preview the email and attachment without sending.")
def send_email_cmd(job_id, to, dry_run):
    """7. Send a personalized outreach email with your tailored PDF resume attached."""
    from src.db import get_all_jobs
    import json

    jobs = get_all_jobs()
    matching = [j for j in jobs if j.get("job_id") == job_id or str(j.get("id")) == job_id]
    if not matching:
        console.print(f"[red]Job '{job_id}' not found.[/red]")
        return

    job = matching[0]
    outreach_raw = job.get("outreach_data")
    if not outreach_raw:
        from src.outreach import generate_outreach_copy, load_master_profile
        profile = load_master_profile()
        data = generate_outreach_copy(job, profile)
    else:
        data = json.loads(outreach_raw)

    raw_email = data.get("recruiter_cold_email", "")
    lines = raw_email.split("\n", 2)
    subject = lines[0].replace("Subject:", "").strip() if lines and lines[0].startswith("Subject:") else f"Application: {job.get('title')} - Deepanshu Taikwani"
    body = lines[2] if len(lines) > 2 else raw_email

    resume_pdf = job.get("tailored_resume_path")

    send_recruiter_email(
        to_email=to,
        subject=subject,
        body_text=body,
        resume_pdf_path=resume_pdf,
        job_id=job.get("job_id"),
        dry_run=dry_run
    )


@cli.command("all")
@click.option("--min-score", "-s", default=70.0, help="Minimum match score required to tailor resume.")
@click.option("--apply-now", is_flag=True, default=False, help="Prompt to apply immediately after tailoring.")
def all_cmd(min_score, apply_now):
    """Run full automated pipeline: Search -> Score -> Tailor -> Dashboard."""
    console.print("[bold blue]======================================================[/bold blue]")
    console.print("[bold cyan]🚀 Starting End-to-End Job Search & Tailoring Pipeline[/bold cyan]")
    console.print("[bold blue]======================================================[/bold blue]\n")
    
    # 1. Search
    console.print("[bold]Step 1: Discovering Jobs...[/bold]")
    run_discovery()
    
    # 2. Score
    console.print("\n[bold]Step 2: Scoring Jobs with Gemini AI...[/bold]")
    run_scoring()
    
    # 3. Tailor
    console.print("\n[bold]Step 3: Tailoring Resumes & Cover Letters...[/bold]")
    run_tailoring(min_score=min_score)
    
    # 4. Dashboard
    console.print("\n[bold]Step 4: Pipeline Overview[/bold]")
    render_dashboard()
    
    # 5. Optional Apply
    if apply_now:
        console.print("\n[bold]Step 5: Launching Application Assistant...[/bold]")
        run_applications()


if __name__ == "__main__":
    cli()
