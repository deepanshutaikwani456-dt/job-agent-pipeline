"""
Intelligent Job Description (JD) parsing and match scoring module.
Uses Google Gemini API (via modern google.genai) with fallback to heuristic matching.
"""

import os
import json
import logging
import re
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv
from rich.console import Console

from src.db import get_unscored_jobs, update_job_score

load_dotenv()
console = Console()
logger = logging.getLogger(__name__)

MASTER_PROFILE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config", "master_profile.json")


def load_master_profile() -> Dict[str, Any]:
    with open(MASTER_PROFILE_PATH, "r") as f:
        return json.load(f)


def _heuristic_match(jd_text: str, profile: Dict[str, Any], job_title: str = "") -> Dict[str, Any]:
    """Fallback matching heuristic based on candidate's technical skills, title fit, and experience."""
    skills = []
    for cat, skl_list in profile.get("technical_skills", {}).items():
        skills.extend(skl_list)

    full_text = f"{job_title} {jd_text}".lower()
    matched = [s for s in skills if re.search(r'\b' + re.escape(s.lower()) + r'\b', full_text)]
    missing = [s for s in skills if s not in matched][:5]

    # Title alignment score
    title_score = 0
    t_lower = job_title.lower()
    if any(k in t_lower for k in ["agentic", "agent", "llm", "ai engineer", "generative ai", "genai"]):
        title_score = 45
    elif any(k in t_lower for k in ["full stack", "fullstack", "software engineer", "frontend", "web developer"]):
        title_score = 40
    elif any(k in t_lower for k in ["ai", "python", "backend"]):
        title_score = 35
    else:
        title_score = 20

    # Skill overlap score
    skill_score = min(int((len(matched) / 10.0) * 50), 50) if matched else 10
    
    total_score = min(title_score + skill_score + 10, 98)

    return {
        "match_score": total_score,
        "key_matching_skills": matched[:8] if matched else ["Agentic AI", "Next.js", "Python"],
        "missing_skills": missing,
        "tailoring_strategy": f"Emphasize experience with {', '.join(matched[:4]) if matched else 'Agentic AI and Full Stack platforms'} and highlight enterprise SaaS impact.",
        "summary_pitch": f"Agentic AI Developer & Full Stack Engineer with 2.5+ years of experience building multi-agent LLM systems, tool-calling pipelines, and production platforms in {', '.join(matched[:3]) if matched else 'modern AI and web technologies'}."
    }


def analyze_job_with_gemini(jd_text: str, job_title: str, company: str, profile: Dict[str, Any]) -> Dict[str, Any]:
    """Uses Gemini 2.5 Flash to deeply analyze candidate alignment with the JD."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        console.print("[yellow]⚠️  GEMINI_API_KEY not set. Using smart heuristic matcher. (Set GEMINI_API_KEY in .env for deep AI analysis)[/yellow]")
        return _heuristic_match(jd_text, profile, job_title)

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        
        prompt = f"""
You are an expert technical recruiter and ATS specialist.
Analyze this Job Description against the candidate's Master Profile.

CANDIDATE MASTER PROFILE:
{json.dumps(profile, indent=2)}

JOB DETAILS:
Title: {job_title}
Company: {company}
Description:
{jd_text[:4000]}

Evaluate fit across:
1. Core Technical Skills match (Languages, Frameworks, Architecture)
2. Relevant experience & project depth (Full Stack, LLM/AI, Performance)
3. Scope & seniority alignment

Respond ONLY with a valid JSON object matching this schema:
{{
  "match_score": <integer from 0 to 100>,
  "key_matching_skills": [<list of key skills matching between candidate and JD>],
  "missing_skills": [<list of skills or requirements from JD that candidate lacks>],
  "tailoring_strategy": "<2-sentence strategy on how the resume should be tailored to maximize interview callback>",
  "summary_pitch": "<2-3 sentence tailored elevator pitch for this specific role and company>"
}}
"""
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
            )
        )
        data = json.loads(response.text)
        return data
    except Exception as e:
        console.print(f"[red]❌ Gemini analysis failed: {e}. Falling back to heuristic.[/red]")
        return _heuristic_match(jd_text, profile, job_title)


def run_scoring(batch_size: int = 25) -> int:
    """Scores all unscored jobs in the database."""
    unscored = get_unscored_jobs(limit=batch_size)
    if not unscored:
        console.print("[green]✓ All jobs in database are already scored.[/green]")
        return 0

    profile = load_master_profile()
    console.print(f"[cyan]🧠 Scoring {len(unscored)} jobs against candidate profile...[/cyan]")

    scored_count = 0
    for job in unscored:
        jd = job.get("description") or job.get("title") or ""
        analysis = analyze_job_with_gemini(
            jd_text=jd,
            job_title=job.get("title", ""),
            company=job.get("company", ""),
            profile=profile
        )
        score = float(analysis.get("match_score", 50))
        update_job_score(job["job_id"], score, analysis)
        
        score_color = "green" if score >= 75 else ("yellow" if score >= 60 else "red")
        console.print(f"  • [{score_color}]{score}%[/] [bold]{job.get('title')}[/] at {job.get('company')}")
        scored_count += 1

    console.print(f"[bold green]✓ Scored {scored_count} jobs successfully![/bold green]")
    return scored_count


if __name__ == "__main__":
    run_scoring()
