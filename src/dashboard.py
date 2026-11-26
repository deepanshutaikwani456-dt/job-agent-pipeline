"""
Interactive Terminal Dashboard for Job Discovery, Scoring, and Application Tracking.
Powered by Rich.
"""

import os
from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns

from src.db import get_all_jobs

console = Console()


def export_web_dashboard(output_file: str = "dashboard.html"):
    """Generates a standalone, beautiful HTML dashboard with interactive filtering."""
    jobs = get_all_jobs()
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Job Hunt Pipeline Dashboard</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    body {{ background-color: #0f172a; color: #f8fafc; font-family: system-ui, -apple-system, sans-serif; }}
  </style>
</head>
<body class="p-8">
  <div class="max-w-7xl mx-auto space-y-6">
    <div class="flex items-center justify-between border-b border-slate-800 pb-5">
      <div>
        <h1 class="text-3xl font-bold text-white flex items-center gap-3">
          <span>🎯</span> Job Pipeline & Application Tracker
        </h1>
        <p class="text-slate-400 mt-1">Autonomous candidate matching, resume tailoring & hybrid application assistant</p>
      </div>
      <div class="text-right">
        <span class="inline-flex items-center px-3 py-1 rounded-full text-xs font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
          ● Active Pipeline
        </span>
      </div>
    </div>

    <!-- Quick Stats -->
    <div class="grid grid-cols-1 md:grid-cols-4 gap-4">
      <div class="bg-slate-900 border border-slate-800 p-5 rounded-xl">
        <div class="text-sm text-slate-400">Total Discovered</div>
        <div class="text-3xl font-bold text-cyan-400 mt-1">{len(jobs)}</div>
      </div>
      <div class="bg-slate-900 border border-slate-800 p-5 rounded-xl">
        <div class="text-sm text-slate-400">Scored & Analyzed</div>
        <div class="text-3xl font-bold text-amber-400 mt-1">{sum(1 for j in jobs if j.get('status') in ['SCORED', 'TAILORED', 'APPLIED'])}</div>
      </div>
      <div class="bg-slate-900 border border-slate-800 p-5 rounded-xl">
        <div class="text-sm text-slate-400">Tailored Packets Ready</div>
        <div class="text-3xl font-bold text-purple-400 mt-1">{sum(1 for j in jobs if j.get('status') == 'TAILORED')}</div>
      </div>
      <div class="bg-slate-900 border border-slate-800 p-5 rounded-xl">
        <div class="text-sm text-slate-400">Applications Submitted</div>
        <div class="text-3xl font-bold text-emerald-400 mt-1">{sum(1 for j in jobs if j.get('status') == 'APPLIED')}</div>
      </div>
    </div>

    <!-- Job Table -->
    <div class="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
      <div class="p-5 border-b border-slate-800 flex justify-between items-center">
        <h2 class="text-lg font-semibold text-white">Discovered & Matched Jobs</h2>
        <span class="text-xs text-slate-400">Ranked by ATS Match Score</span>
      </div>
      <div class="overflow-x-auto">
        <table class="w-full text-left text-sm">
          <thead class="bg-slate-950 text-slate-400 uppercase text-xs">
            <tr>
              <th class="p-4 text-center">Score</th>
              <th class="p-4">Role Title</th>
              <th class="p-4">Company</th>
              <th class="p-4">Location</th>
              <th class="p-4">Platform</th>
              <th class="p-4">Status</th>
              <th class="p-4">Tailored Packet</th>
              <th class="p-4">Recruiter / Referral</th>
              <th class="p-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-800">
"""
    import urllib.parse
    for job in jobs[:30]:
        score = int(job.get('match_score') or 0)
        badge_color = "bg-emerald-500/10 text-emerald-400 border-emerald-500/20" if score >= 75 else ("bg-amber-500/10 text-amber-400 border-amber-500/20" if score >= 60 else "bg-slate-800 text-slate-400 border-slate-700")
        
        status = job.get('status', 'DISCOVERED')
        resume_path = job.get('tailored_resume_path')
        resume_name = os.path.basename(resume_path) if resume_path else None
        
        company = job.get('company', '')
        encoded_comp = urllib.parse.quote(company.replace("LLC", "").replace("Inc", "").strip())
        recruiter_url = f"https://www.linkedin.com/search/results/people/?keywords={encoded_comp}%20technical%20recruiter"
        lead_url = f"https://www.linkedin.com/search/results/people/?keywords={encoded_comp}%20engineering%20manager"

        html_content += f"""
            <tr class="hover:bg-slate-800/50 transition-colors">
              <td class="p-4 text-center">
                <span class="inline-block px-2.5 py-1 rounded-full text-xs font-bold border {badge_color}">
                  {score}%
                </span>
              </td>
              <td class="p-4 font-medium text-white">{job.get('title')}</td>
              <td class="p-4 text-slate-300">{company}</td>
              <td class="p-4 text-slate-400">{job.get('location')}</td>
              <td class="p-4 text-xs font-mono uppercase text-slate-400">{job.get('site')}</td>
              <td class="p-4">
                <span class="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono">{status}</span>
              </td>
              <td class="p-4 text-xs">
                {f'<span class="text-purple-400 font-mono">📄 {resume_name}</span>' if resume_name else '<span class="text-slate-600 italic">Pending</span>'}
              </td>
              <td class="p-4 text-xs space-y-1">
                <div><a href="{recruiter_url}" target="_blank" class="text-xs text-blue-400 hover:text-blue-300 flex items-center gap-1">🔍 Find Recruiters ↗</a></div>
                <div><a href="{lead_url}" target="_blank" class="text-xs text-amber-400 hover:text-amber-300 flex items-center gap-1">👥 Find Tech Leads ↗</a></div>
              </td>
              <td class="p-4 text-right">
                <a href="{job.get('job_url')}" target="_blank" class="inline-flex items-center text-xs font-medium text-cyan-400 hover:text-cyan-300 underline">
                  Open Job ↗
                </a>
              </td>
            </tr>
"""

    html_content += """
          </tbody>
        </table>
      </div>
    </div>
  </div>
</body>
</html>
"""
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html_content)
    console.print(f"[green]✓ Exported web dashboard to {output_file}[/green]")


def render_dashboard(status_filter: Optional[str] = None):
    """Renders real-time statistics and a ranked table of all jobs in the pipeline."""
    jobs = get_all_jobs(status=status_filter)
    
    total_jobs = len(jobs)
    discovered = sum(1 for j in jobs if j.get("status") == "DISCOVERED")
    scored = sum(1 for j in jobs if j.get("status") == "SCORED")
    tailored = sum(1 for j in jobs if j.get("status") == "TAILORED")
    applied = sum(1 for j in jobs if j.get("status") == "APPLIED")

    # Metrics Summary Cards
    cards = [
        Panel(f"[bold cyan]{total_jobs}[/bold cyan]\nTotal Discovered", border_style="cyan"),
        Panel(f"[bold yellow]{scored}[/bold yellow]\nScored & Filtered", border_style="yellow"),
        Panel(f"[bold magenta]{tailored}[/bold magenta]\nResumes Tailored", border_style="magenta"),
        Panel(f"[bold green]{applied}[/bold green]\nApplications Submitted", border_style="green"),
    ]
    
    console.print(Panel(Columns(cards, equal=True), title="[bold blue]🎯 Job Hunt Pipeline & Application Tracker[/bold blue]", border_style="blue"))

    # Jobs Table
    table = Table(title="Top Matched Job Postings", show_lines=True, header_style="bold cyan")
    table.add_column("Score", justify="center", width=8)
    table.add_column("Title", style="bold", width=28)
    table.add_column("Company", width=20)
    table.add_column("Location", width=18)
    table.add_column("Platform", width=10)
    table.add_column("Status", justify="center", width=12)
    table.add_column("Tailored Resume", width=26)
    table.add_column("Job URL", width=30)

    for job in jobs[:25]:
        score = job.get("match_score", 0)
        score_str = f"[green]{int(score)}%[/green]" if score >= 75 else (f"[yellow]{int(score)}%[/yellow]" if score >= 60 else f"[dim]{int(score)}%[/dim]")
        
        status = job.get("status", "DISCOVERED")
        status_styles = {
            "DISCOVERED": "[dim]DISCOVERED[/dim]",
            "SCORED": "[yellow]SCORED[/yellow]",
            "TAILORED": "[bold magenta]TAILORED[/bold magenta]",
            "APPLIED": "[bold green]✓ APPLIED[/bold green]",
            "SKIPPED": "[dim red]SKIPPED[/dim red]"
        }
        status_formatted = status_styles.get(status, status)
        
        resume_path = job.get("tailored_resume_path")
        resume_display = os.path.basename(resume_path) if resume_path else "[dim]Not generated[/dim]"
        url_display = (job.get("job_url") or "")[:28] + "..." if len(job.get("job_url") or "") > 28 else (job.get("job_url") or "")

        table.add_row(
            score_str,
            job.get("title", "")[:28],
            job.get("company", "")[:20],
            job.get("location", "")[:18],
            job.get("site", "web")[:10],
            status_formatted,
            resume_display,
            url_display
        )

    console.print(table)


if __name__ == "__main__":
    render_dashboard()
