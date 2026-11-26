"""
Resume & Cover Letter Tailoring Engine.
Generates ATS-optimized single-page PDF resumes and targeted cover letters.
"""

import os
import json
import subprocess
from datetime import datetime
from typing import Dict, Any, Tuple
from jinja2 import Environment, FileSystemLoader
from rich.console import Console

from src.db import get_actionable_jobs, update_job_tailored

console = Console()
PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))
TEMPLATE_DIR = os.path.join(PROJECT_ROOT, "templates")
OUTPUT_RESUMES_DIR = os.path.join(PROJECT_ROOT, "output", "resumes")
OUTPUT_COVERS_DIR = os.path.join(PROJECT_ROOT, "output", "cover_letters")
MASTER_PROFILE_PATH = os.path.join(PROJECT_ROOT, "config", "master_profile.json")

os.makedirs(OUTPUT_RESUMES_DIR, exist_ok=True)
os.makedirs(OUTPUT_COVERS_DIR, exist_ok=True)

jinja_env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))


def load_master_profile() -> Dict[str, Any]:
    with open(MASTER_PROFILE_PATH, "r") as f:
        return json.load(f)


def generate_tailored_content_with_gemini(job: Dict[str, Any], profile: Dict[str, Any]) -> Dict[str, Any]:
    """Uses Gemini API to tailor summary and re-order skills for the specific job."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        # Heuristic tailoring fallback
        title = job.get("title", "Full Stack Developer")
        company = job.get("company", "Company")
        analysis = json.loads(job.get("match_analysis") or "{}")
        pitch = analysis.get("summary_pitch") or f"Full Stack Developer with 3+ years of experience delivering high-performance platforms, agentic AI workflows, and SaaS architectures."
        
        return {
            "tailored_title": title,
            "tailored_summary": pitch,
            "dynamic_cover_paragraph": f"Given your focus on building modern, robust digital experiences at {company}, my extensive background in Next.js, React, Node.js, and agentic workflows aligns directly with your team's objectives."
        }

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        prompt = f"""
You are an expert career coach and ATS optimization specialist.
Tailor the candidate's professional resume highlights and cover letter for this specific job posting.

JOB:
Title: {job.get('title')}
Company: {job.get('company')}
Description:
{job.get('description', '')[:3000]}

CANDIDATE PROFILE:
Name: {profile['personal']['full_name']}
Current Title: {profile['personal']['title']}
Summary: {profile['summary']}

Requirements:
1. tailored_title: Align title to match role (e.g. "Senior Full Stack Engineer", "Software Engineer - Frontend", etc.)
2. tailored_summary: Write an ATS-friendly, high-impact 3-sentence summary emphasizing the exact tech stack and scale requested in the JD without falsifying experience.
3. dynamic_cover_paragraph: Write a compelling 1-paragraph explanation of why the candidate's achievements at Aganitha (agentic AI, 70% bundle reduction, micro-apps) make them the ideal hire for {job.get('company')}.

Respond strictly in JSON matching:
{{
  "tailored_title": "<string>",
  "tailored_summary": "<string>",
  "dynamic_cover_paragraph": "<string>"
}}
"""
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.3,
            )
        )
        return json.loads(response.text)
    except Exception as e:
        console.print(f"[yellow]⚠️  Gemini tailoring fallback ({e})[/yellow]")
        return {
            "tailored_title": job.get("title", profile["personal"]["title"]),
            "tailored_summary": profile["summary"],
            "dynamic_cover_paragraph": f"My background in full stack development and multi-agent AI systems aligns directly with {job.get('company')}'s goals."
        }


def convert_html_to_pdf(html_path: str, pdf_path: str) -> bool:
    """
    Cross-platform HTML to PDF converter.
    Tries system Google Chrome / Chromium first, then falls back to Playwright.
    """
    import shutil
    import platform

    chrome_candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        shutil.which("google-chrome"),
        shutil.which("google-chrome-stable"),
        shutil.which("chromium"),
        shutil.which("chrome"),
        "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
        "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe"
    ]

    chrome_path = None
    for cand in chrome_candidates:
        if cand and os.path.exists(cand):
            chrome_path = cand
            break

    if chrome_path:
        cmd = [
            chrome_path,
            "--headless",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            f"file://{os.path.abspath(html_path)}"
        ]
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            if os.path.exists(pdf_path):
                return True
        except Exception:
            pass

    # Playwright Fallback (works on any OS)
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(f"file://{os.path.abspath(html_path)}", wait_until="networkidle")
            page.pdf(path=pdf_path, format="Letter", print_background=True, margin={"top": "0.32in", "bottom": "0.32in", "left": "0.42in", "right": "0.42in"})
            browser.close()
            return os.path.exists(pdf_path)
    except Exception as e:
        console.print(f"[red]❌ PDF conversion failed: {e}[/red]")
        return False


def tailor_job_packet(job: Dict[str, Any]) -> Tuple[str, str]:
    """Generates a tailored PDF resume and cover letter for a given job."""
    profile = load_master_profile()
    tailored = generate_tailored_content_with_gemini(job, profile)

    # Render Resume HTML
    resume_template = jinja_env.get_template("resume_template.html")
    rendered_html = resume_template.render(
        personal=profile["personal"],
        tailored_title=tailored.get("tailored_title"),
        tailored_summary=tailored.get("tailored_summary"),
        summary=profile["summary"],
        technical_skills=profile["technical_skills"],
        experience=profile["experience"],
        projects=profile["projects"],
        education=profile["education"]
    )

    clean_company = "".join(c for c in job.get("company", "Company") if c.isalnum() or c in ("-", "_")).rstrip()
    job_id = job.get("job_id", "job")
    
    html_temp_path = os.path.join(OUTPUT_RESUMES_DIR, f"{clean_company}_{job_id}.html")
    pdf_resume_path = os.path.join(OUTPUT_RESUMES_DIR, f"{clean_company}_{job_id}_Resume.pdf")
    cover_letter_path = os.path.join(OUTPUT_COVERS_DIR, f"{clean_company}_{job_id}_CoverLetter.txt")

    # Write HTML and compile to PDF
    with open(html_temp_path, "w", encoding="utf-8") as f:
        f.write(rendered_html)

    convert_html_to_pdf(html_temp_path, pdf_resume_path)
    if os.path.exists(html_temp_path):
        os.remove(html_temp_path)

    # Render Cover Letter
    cover_template = jinja_env.get_template("cover_letter_template.txt")
    rendered_cover = cover_template.render(
        personal=profile["personal"],
        job=job,
        today_date=datetime.now().strftime("%B %d, %Y"),
        dynamic_alignment_paragraph=tailored.get("dynamic_cover_paragraph", "")
    )
    with open(cover_letter_path, "w", encoding="utf-8") as f:
        f.write(rendered_cover)

    update_job_tailored(job["job_id"], pdf_resume_path, cover_letter_path)
    return pdf_resume_path, cover_letter_path


def run_tailoring(min_score: float = 70.0, limit: int = 10) -> int:
    """Finds top scored jobs and generates tailored resume/cover letter packets."""
    jobs = get_actionable_jobs(min_score=min_score)[:limit]
    if not jobs:
        console.print(f"[yellow]No untailored jobs with score >= {min_score}% found.[/yellow]")
        return 0

    console.print(f"[cyan]🎨 Tailoring applications for {len(jobs)} top matching jobs...[/cyan]")
    count = 0
    for job in jobs:
        console.print(f"  • Generating tailored packet for [bold]{job.get('title')}[/] at [bold]{job.get('company')}[/]...")
        pdf_path, cover_path = tailor_job_packet(job)
        console.print(f"    [green]✓ Resume: {os.path.basename(pdf_path)}[/green]")
        console.print(f"    [green]✓ Cover Letter: {os.path.basename(cover_path)}[/green]")
        count += 1

    console.print(f"[bold green]🎉 Tailored {count} application packets successfully![/bold green]")
    return count


if __name__ == "__main__":
    run_tailoring()
