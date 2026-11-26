"""
Playwright-driven Persistent Hybrid Auto-fill & Application Assistant.
Supports persistent browser sessions (stay logged into LinkedIn/Indeed permanently),
LinkedIn Easy Apply modal automation, external ATS redirection (Greenhouse, Lever, Ashby, Workday),
and human-in-the-loop review.
"""

import os
import json
import time
import re
from typing import Dict, Any, Optional
from dotenv import load_dotenv
from rich.console import Console
from rich.prompt import Prompt
from playwright.sync_api import sync_playwright, Page, BrowserContext

from src.db import get_actionable_jobs, mark_job_applied, mark_job_skipped

load_dotenv()
console = Console()

PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))
MASTER_PROFILE_PATH = os.path.join(PROJECT_ROOT, "config", "master_profile.json")
BROWSER_PROFILE_DIR = os.path.join(PROJECT_ROOT, ".browser_profile")


def load_master_profile() -> Dict[str, Any]:
    with open(MASTER_PROFILE_PATH, "r") as f:
        return json.load(f)


def get_persistent_context(playwright_instance, headless: bool = False) -> BrowserContext:
    """
    Launches Chrome using a persistent profile directory so that all cookies,
    saved logins (LinkedIn, Indeed), and sessions persist across executions.
    """
    os.makedirs(BROWSER_PROFILE_DIR, exist_ok=True)
    args = [
        "--disable-blink-features=AutomationControlled",
        "--no-default-browser-check",
        "--no-first-run"
    ]
    try:
        context = playwright_instance.chromium.launch_persistent_context(
            user_data_dir=BROWSER_PROFILE_DIR,
            headless=headless,
            channel="chrome",
            args=args,
            viewport={"width": 1366, "height": 850}
        )
    except Exception:
        context = playwright_instance.chromium.launch_persistent_context(
            user_data_dir=BROWSER_PROFILE_DIR,
            headless=headless,
            args=args,
            viewport={"width": 1366, "height": 850}
        )
    return context


def login_browser_session():
    """
    Opens Google Chrome with your persistent profile and directs you to sign into
    LinkedIn and Indeed once. Future applications will stay logged in automatically!
    """
    console.print("\n[bold cyan]🔐 Opening Google Chrome with Persistent Profile...[/bold cyan]")
    console.print("[dim]Log into your LinkedIn and Indeed accounts once in the opened browser window.[/dim]")
    console.print(f"[dim]Your sessions and cookies will be saved in .browser_profile/ permanently.[/dim]\n")

    with sync_playwright() as p:
        context = get_persistent_context(p, headless=False)
        page = context.pages[0] if context.pages else context.new_page()

        console.print("[cyan]🌐 Opening LinkedIn Login...[/cyan]")
        page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded")
        
        console.print("\n[bold yellow]👉 Step 1: Sign in to your LinkedIn account in the browser.[/bold yellow]")
        console.print("[bold yellow]👉 Step 2: (Optional) Open Indeed in another tab and sign in.[/bold yellow]")
        console.print("[bold green]Press [Enter] in this terminal once you have logged in to save your session...[/bold green]")
        
        input()
        console.print("[bold green]✓ Session saved! Future runs of 'run.py apply' will be pre-authenticated.[/bold green]\n")
        context.close()


def _fill_input_by_names(page: Page, field_names: list, value: str) -> bool:
    """Tries to locate an input field by name, id, or placeholder and fills it."""
    for name in field_names:
        selectors = [
            f"input[name*='{name}' i]",
            f"input[id*='{name}' i]",
            f"input[placeholder*='{name}' i]",
            f"textarea[name*='{name}' i]",
            f"textarea[id*='{name}' i]"
        ]
        for sel in selectors:
            try:
                el = page.locator(sel).first
                if el.is_visible(timeout=400):
                    el.fill(value)
                    return True
            except Exception:
                continue
    return False


def generic_ats_autofill(page: Page, profile: Dict[str, Any], resume_path: str, cover_path: Optional[str] = None):
    """
    Smart autofill for standard ATS job portals (Greenhouse, Lever, Ashby, Workday, etc.).
    """
    p = profile.get("personal", {})
    full_name = p.get("full_name", "")
    parts = full_name.split(" ", 1)
    first_name = parts[0]
    last_name = parts[1] if len(parts) > 1 else ""
    email = p.get("email", "")
    phone = p.get("phone", "")
    linkedin = p.get("linkedin", "")
    github = p.get("github", "")
    location = p.get("location", "")

    console.print("[cyan]🤖 Auto-filling ATS form fields...[/cyan]")

    # Fill Name
    if not _fill_input_by_names(page, ["first_name", "firstname", "first-name"], first_name):
        _fill_input_by_names(page, ["name", "full_name", "candidate_name"], full_name)
    _fill_input_by_names(page, ["last_name", "lastname", "last-name"], last_name)

    # Fill Email & Phone
    _fill_input_by_names(page, ["email", "e-mail"], email)
    _fill_input_by_names(page, ["phone", "tel", "mobile"], phone)

    # Fill Links & Location
    _fill_input_by_names(page, ["linkedin", "urls[LinkedIn]"], linkedin)
    _fill_input_by_names(page, ["github", "urls[GitHub]"], github)
    _fill_input_by_names(page, ["location", "city"], location)

    # Attach Tailored Resume PDF
    if resume_path and os.path.exists(resume_path):
        file_inputs = page.locator("input[type='file']").all()
        attached = False
        for file_input in file_inputs:
            try:
                file_input.set_input_files(resume_path)
                console.print(f"[green]✓ Attached tailored resume: {os.path.basename(resume_path)}[/green]")
                attached = True
                break
            except Exception:
                continue
        if not attached:
            console.print("[yellow]⚠️  Resume upload input not found; you can drag & drop it directly.[/yellow]")

    # Fill Cover Letter Text
    if cover_path and os.path.exists(cover_path):
        try:
            with open(cover_path, "r") as f:
                cover_text = f.read()
            _fill_input_by_names(page, ["cover_letter", "coverletter", "comments", "additional_info"], cover_text)
        except Exception:
            pass


def handle_linkedin_easy_apply(page: Page, profile: Dict[str, Any], resume_path: str) -> bool:
    """
    Automates the multi-step LinkedIn Easy Apply modal dialog.
    """
    console.print("[cyan]📝 Handling LinkedIn Easy Apply modal...[/cyan]")
    time.sleep(2)

    p = profile.get("personal", {})
    screening = profile.get("screening_defaults", {})
    phone = p.get("phone", "")

    # Loop through Easy Apply wizard steps (up to 7 steps)
    for step in range(1, 8):
        time.sleep(1.5)

        # 1. Fill phone if requested
        phone_inputs = page.locator("input[id*='phoneNumber'], input[type='tel'], input[name*='phone']").all()
        for pi in phone_inputs:
            try:
                if pi.is_visible(timeout=500) and not pi.input_value():
                    pi.fill(phone)
            except Exception:
                pass

        # 2. Upload resume if file input is visible
        if resume_path and os.path.exists(resume_path):
            file_inputs = page.locator("div[role='dialog'] input[type='file']").all()
            for fi in file_inputs:
                try:
                    if fi.is_visible(timeout=500):
                        fi.set_input_files(resume_path)
                        console.print(f"[green]✓ Uploaded tailored resume to LinkedIn: {os.path.basename(resume_path)}[/green]")
                        break
                except Exception:
                    pass

        # 3. Answer common numeric or dropdown screening questions
        text_inputs = page.locator("div[role='dialog'] input[type='text'], div[role='dialog'] input[type='number']").all()
        for ti in text_inputs:
            try:
                if ti.is_visible(timeout=300) and not ti.input_value():
                    label = page.evaluate("(el) => el.closest('div')?.innerText || ''", ti.element_handle())
                    if "experience" in label.lower() or "years" in label.lower():
                        ti.fill(screening.get("years_of_experience", "3"))
                    elif "notice" in label.lower():
                        ti.fill(screening.get("notice_period", "30").replace(" days", ""))
            except Exception:
                pass

        # 4. Check navigation buttons
        review_btn = page.locator("button:has-text('Review'), button[aria-label*='Review your application']").first
        submit_btn = page.locator("button:has-text('Submit application'), button[aria-label*='Submit application']").first
        next_btn = page.locator("button:has-text('Next'), button[aria-label*='next step']").first

        if review_btn.is_visible(timeout=600):
            console.print("[cyan]👉 Progressed to final Review step.[/cyan]")
            review_btn.click()
            time.sleep(1)
            break
        elif submit_btn.is_visible(timeout=600):
            console.print("[cyan]👉 Ready on final Submit step.[/cyan]")
            break
        elif next_btn.is_visible(timeout=600):
            console.print(f"[dim]Advancing step {step}...[/dim]")
            next_btn.click()
        else:
            break

    return True


def apply_to_job(job: Dict[str, Any], profile: Dict[str, Any], context: BrowserContext) -> str:
    """
    Navigates to the job posting, handles authentication checks,
    triggers Easy Apply or follows external ATS redirects, autofills details,
    and pauses for human approval before final submission.
    """
    job_url = job.get("job_url")
    if not job_url:
        console.print(f"[red]Job {job.get('title')} has no direct URL.[/red]")
        return "skipped"

    resume_path = job.get("tailored_resume_path", "")
    cover_path = job.get("cover_letter_path", "")

    console.print(f"\n[bold blue]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold blue]")
    console.print(f"[bold]Target Job:[/] [green]{job.get('title')}[/] at [green]{job.get('company')}[/]")
    console.print(f"[bold]URL:[/] {job_url}")
    if resume_path:
        console.print(f"[bold]Tailored Resume:[/] {os.path.basename(resume_path)}")

    page = context.pages[0] if context.pages else context.new_page()

    try:
        console.print("[cyan]🌐 Navigating to job posting...[/cyan]")
        page.goto(job_url, timeout=30000, wait_until="domcontentloaded")
        time.sleep(3)

        # Check for LinkedIn Auth Wall / Guest Mode
        current_url = page.url.lower()
        if "linkedin.com/login" in current_url or "linkedin.com/authwall" in current_url or "checkpoint" in current_url:
            console.print("\n[bold yellow]⚠️  LINKEDIN LOGIN REQUIRED[/bold yellow]")
            console.print("You are currently logged out in Chrome.")
            console.print("[cyan]Please log in directly in the opened browser window.[/cyan]")
            console.print("[dim]Once you sign in, your login will be saved forever in .browser_profile/.[/dim]")
            Prompt.ask("\nPress [bold green]Enter[/bold green] in this terminal once you have completed signing in")
            time.sleep(2)
            page.goto(job_url, timeout=30000, wait_until="domcontentloaded")
            time.sleep(3)

        # --- Case A: LinkedIn Job Posting ---
        if "linkedin.com" in page.url.lower():
            # Check for Easy Apply button
            easy_apply_selectors = [
                "button.jobs-apply-button:has-text('Easy Apply')",
                "button:has-text('Easy Apply')",
                "button[aria-label*='Easy Apply']",
                ".jobs-apply-button--top-card button"
            ]
            easy_apply_btn = None
            for sel in easy_apply_selectors:
                el = page.locator(sel).first
                if el.is_visible(timeout=1000):
                    easy_apply_btn = el
                    break

            if easy_apply_btn:
                console.print("[bold green]✓ Found 'Easy Apply' button! Clicking...[/bold green]")
                easy_apply_btn.click()
                handle_linkedin_easy_apply(page, profile, resume_path)
            else:
                # Check for external apply button (Apply on company website)
                external_apply_btn = page.locator("button:has-text('Apply'), a:has-text('Apply')").first
                if external_apply_btn.is_visible(timeout=1500):
                    console.print("[cyan]↗ External application link found. Following to company ATS...[/cyan]")
                    try:
                        with context.expect_page(timeout=6000) as new_page_info:
                            external_apply_btn.click()
                        page = new_page_info.value
                        page.wait_for_load_state("domcontentloaded")
                        time.sleep(2)
                    except Exception:
                        pass
                    generic_ats_autofill(page, profile, resume_path, cover_path)
                else:
                    generic_ats_autofill(page, profile, resume_path, cover_path)

        # --- Case B: Indeed Job Posting ---
        elif "indeed.com" in page.url.lower():
            indeed_apply_btn = page.locator("#indeedApplyButton, button:has-text('Apply now')").first
            external_apply_btn = page.locator("a:has-text('Apply on company site'), button:has-text('Apply on company site')").first

            if indeed_apply_btn.is_visible(timeout=1500):
                console.print("[bold green]✓ Found Indeed 'Apply now' button! Clicking...[/bold green]")
                indeed_apply_btn.click()
                time.sleep(2)
                generic_ats_autofill(page, profile, resume_path, cover_path)
            elif external_apply_btn.is_visible(timeout=1500):
                console.print("[cyan]↗ Following external link to company careers portal...[/cyan]")
                try:
                    with context.expect_page(timeout=6000) as new_page_info:
                        external_apply_btn.click()
                    page = new_page_info.value
                    page.wait_for_load_state("domcontentloaded")
                    time.sleep(2)
                except Exception:
                    pass
                generic_ats_autofill(page, profile, resume_path, cover_path)
            else:
                generic_ats_autofill(page, profile, resume_path, cover_path)

        # --- Case C: Direct Company ATS (Greenhouse, Lever, etc.) ---
        else:
            generic_ats_autofill(page, profile, resume_path, cover_path)

        # Human-in-the-Loop Review Prompt
        console.print("\n[bold yellow]⏸️  HYBRID HUMAN-IN-THE-LOOP REVIEW[/bold yellow]")
        console.print("The application is open in Google Chrome with your details and tailored resume attached.")
        console.print("[dim]Review the form fields in Chrome, answer any custom company questions, and select an action:[/dim]")

        action = Prompt.ask(
            "Action",
            choices=["submit", "manual", "skip"],
            default="submit"
        )

        if action == "submit":
            # Attempt to click submit button
            submit_selectors = [
                "button[type='submit']",
                "button:has-text('Submit application')",
                "button:has-text('Submit Application')",
                "button:has-text('Submit')",
                "input[type='submit']"
            ]
            for sel in submit_selectors:
                try:
                    btn = page.locator(sel).first
                    if btn.is_visible(timeout=1000):
                        btn.click()
                        time.sleep(3)
                        break
                except Exception:
                    continue

            mark_job_applied(job["job_id"], notes="Submitted via Hybrid Playwright Bot")
            console.print("[bold green]✅ Application marked as APPLIED![/bold green]")
            return "applied"

        elif action == "manual":
            console.print("[cyan]Left open in Chrome for you to complete. When done, press [Enter] to continue...[/cyan]")
            input()
            mark_job_applied(job["job_id"], notes="Submitted manually by user")
            return "applied"
        else:
            mark_job_skipped(job["job_id"], reason="Skipped by user in review")
            console.print("[yellow]Skipped job.[/yellow]")
            return "skipped"

    except Exception as e:
        console.print(f"[red]❌ Error during application flow: {e}[/red]")
        return "error"


def run_applications(limit: int = 5):
    """Runs the application workflow for top tailored jobs using a persistent browser context."""
    profile = load_master_profile()
    jobs = get_actionable_jobs(min_score=70.0)
    
    tailored_jobs = [j for j in jobs if j.get("status") == "TAILORED"]
    if not tailored_jobs:
        console.print("[yellow]No tailored jobs ready to apply. Run 'run.py tailor' first![/yellow]")
        return 0

    console.print(f"\n[bold green]🚀 Launching Hybrid Application Assistant for {min(len(tailored_jobs), limit)} jobs...[/bold green]")
    
    with sync_playwright() as p:
        context = get_persistent_context(p, headless=False)
        applied_count = 0
        try:
            for job in tailored_jobs[:limit]:
                res = apply_to_job(job, profile, context)
                if res == "applied":
                    applied_count += 1
        finally:
            context.close()

    console.print(f"\n[bold green]🎉 Application session complete! {applied_count} applications submitted.[/bold green]")
    return applied_count


if __name__ == "__main__":
    run_applications()
