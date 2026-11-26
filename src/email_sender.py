"""
Email Outreach Module.
Sends personalized recruiter emails with your tailored 1-page ATS PDF resume attached.
Uses standard Gmail SMTP (smtp.gmail.com:587) via Google App Password.
"""

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from typing import Optional, Dict, Any
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

from src.db import mark_outreach_sent

load_dotenv()
console = Console()


def get_email_credentials():
    sender_email = os.getenv("SENDER_EMAIL", "deepanshutaikwani456@gmail.com")
    app_password = os.getenv("GMAIL_APP_PASSWORD", "").strip()
    return sender_email, app_password


def send_recruiter_email(
    to_email: str,
    subject: str,
    body_text: str,
    resume_pdf_path: Optional[str] = None,
    job_id: Optional[str] = None,
    dry_run: bool = False
) -> bool:
    """
    Sends an email to a recruiter or hiring manager with the tailored resume PDF attached.
    """
    sender_email, app_password = get_email_credentials()

    if not to_email:
        console.print("[red]❌ Recipient email address is required.[/red]")
        return False

    console.print(f"\n[cyan]📧 Preparing outreach email...[/cyan]")
    console.print(f"  • [bold]From:[/] {sender_email}")
    console.print(f"  • [bold]To:[/] {to_email}")
    console.print(f"  • [bold]Subject:[/] {subject}")
    if resume_pdf_path and os.path.exists(resume_pdf_path):
        console.print(f"  • [bold]Attachment:[/] {os.path.basename(resume_pdf_path)}")

    if dry_run or not app_password:
        if not app_password:
            console.print("\n[yellow]⚠️  GMAIL_APP_PASSWORD is not set in .env.[/yellow]")
            console.print("[dim]Running in Preview Mode. To enable real sending, generate a 16-character App Password at: https://myaccount.google.com/apppasswords[/dim]")
        else:
            console.print("\n[blue]ℹ️  Dry run active. Email not sent.[/blue]")

        console.print("\n[bold]Preview Body:[/bold]")
        console.print(Panel(body_text, border_style="dim"))
        return True

    # Real Sending via Gmail SMTP
    try:
        msg = MIMEMultipart()
        msg["From"] = f"Deepanshu Taikwani <{sender_email}>"
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body_text, "plain"))

        # Attach PDF Resume
        if resume_pdf_path and os.path.exists(resume_pdf_path):
            with open(resume_pdf_path, "rb") as f:
                part = MIMEApplication(f.read(), Name=os.path.basename(resume_pdf_path))
            part["Content-Disposition"] = f'attachment; filename="{os.path.basename(resume_pdf_path)}"'
            msg.attach(part)

        console.print(f"[cyan]🚀 Connecting to Gmail SMTP server (smtp.gmail.com:587)...[/cyan]")
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.ehlo()
        server.starttls()
        server.login(sender_email, app_password)
        server.sendmail(sender_email, to_email, msg.as_string())
        server.close()

        console.print(f"[bold green]✅ Email successfully sent to {to_email} with attached resume![/bold green]")
        if job_id:
            mark_outreach_sent(job_id, channel="email", notes=f"Sent to {to_email}")
        return True

    except Exception as e:
        console.print(f"[red]❌ Failed to send email via SMTP: {e}[/red]")
        return False
