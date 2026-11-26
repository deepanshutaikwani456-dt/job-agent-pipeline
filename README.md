# 🚀 Autonomous AI Job Search, ATS Resume Tailoring & Application Pipeline

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Package Manager](https://img.shields.io/badge/uv-Astral-purple.svg)](https://github.com/astral-sh/uv)
[![Browser Automation](https://img.shields.io/badge/Playwright-Chromium-green.svg)](https://playwright.dev/)
[![AI Engine](https://img.shields.io/badge/Gemini-2.5%20Flash-orange.svg)](https://aistudio.google.com/)
[![License](https://img.shields.io/badge/License-MIT-lightgrey.svg)](LICENSE)

An intelligent, local-first autonomous pipeline that searches job postings across multiple platforms, scores them against your experience using Gemini AI, tailors single-page ATS-optimized PDF resumes and cover letters, auto-fills application forms with human approval, and generates 1-click recruiter referral outreach packets.

---

## 📑 Table of Contents

- [Architecture Overview](#-architecture-overview)
- [Key Features](#-key-features)
- [Prerequisites](#-prerequisites)
- [⚡ 2-Minute Quickstart](#-2-minute-quickstart)
- [Configuration Guide](#-configuration-guide)
- [CLI Command Reference](#-cli-command-reference)
- [Deep Dive into Pipeline Stages](#-deep-dive-into-pipeline-stages)
  - [1. Job Discovery & Aggregation](#1-job-discovery--aggregation)
  - [2. Semantic Fit & ATS Scoring](#2-semantic-fit--ats-scoring)
  - [3. Single-Page ATS Resume Generation](#3-single-page-ats-resume-generation)
  - [4. Persistent Browser Auto-Apply](#4-persistent-browser-auto-apply)
  - [5. Recruiter & Referral Outreach](#5-recruiter--referral-outreach)
- [Security & Privacy](#-security--privacy)

---

## 🏛 Architecture Overview

```
                                 ┌──────────────────────────────┐
                                 │   config/master_profile.json │
                                 │   (Your Experience & Skills) │
                                 └──────────────┬───────────────┘
                                                │
┌───────────────────────────┐                   │
│   1. Job Discovery Engine │                   ▼
│   - LinkedIn, Indeed,     ├──────► ┌──────────────────────────────┐
│     Glassdoor, ZipRecr.   │        │ 2. AI Semantic Match Scorer  │
│   - Multi-role & Location │        │ - Skills Gap Analysis (0-100)│
└───────────────────────────┘        │ - Gemini 2.5 Flash / Rules   │
                                     └──────────────┬───────────────┘
                                                    │
                                                    ▼
                                     ┌──────────────────────────────┐
                                     │ 3. Resume & Cover Letter     │
                                     │ - ATS Single-Page Vector PDF │
                                     │ - Targeted Pitch & Keywords  │
                                     └──────────────┬───────────────┘
                                                    │
                                                    ▼
                                     ┌──────────────────────────────┐
                                     │ 4. Hybrid Application Bot    │
                                     │ - Persistent Browser Profile │
                                     │ - LinkedIn Easy Apply Wizard │
                                     │ - Human-in-the-Loop Review   │
                                     └──────────────┬───────────────┘
                                                    │
                                                    ▼
                                     ┌──────────────────────────────┐
                                     │ 5. Referral & Outreach Hub   │
                                     │ - 1-Click LinkedIn Search    │
                                     │ - <300 Char Connection Notes │
                                     │ - Direct Recruiter SMTP Mail │
                                     └──────────────────────────────┘
```

---

## ✨ Key Features

- **Multi-Board Aggregation**: Scrapes LinkedIn, Indeed, Glassdoor, and ZipRecruiter simultaneously without requiring paid API keys.
- **Semantic Fit Analysis**: Uses Gemini 2.5 Flash to parse job descriptions, identify matching vs. missing skills, and calculate an ATS alignment score (0–100%).
- **Pixel-Perfect Single-Page Resumes**: Compiles clean, ATS-compliant single-page vector PDFs using Chrome's native print engine (no external C-library dependencies).
- **Persistent Browser Context**: Solves the constant LinkedIn/Indeed logout issue. Log in once, and your session cookies are preserved permanently.
- **LinkedIn Easy Apply Automation**: Automatically opens the Easy Apply dialog, fills phone/email, uploads your tailored resume, answers numeric screening questions, and pauses at the final review step.
- **Recruiter Referral Network**: Generates pre-formatted LinkedIn connection notes (<300 characters), peer referral requests, and direct cold emails with your PDF resume attached.
- **Interactive Dashboards**: Terminal dashboard with real-time stats and an exported standalone web dashboard (`dashboard.html`).

---

## 💻 Prerequisites

Works out-of-the-box on **macOS, Linux, and Windows**:

1. **[`uv`](https://github.com/astral-sh/uv)** (Recommended ultra-fast Python manager) or **Python 3.10+**
2. **Google Chrome** (or Chromium via Playwright)
3. *(Optional)* Free **Gemini API Key** from [Google AI Studio](https://aistudio.google.com/) for deep AI JD analysis.

---

## ⚡ 2-Minute Quickstart

### 1. Clone the repository
```bash
git clone https://github.com/deepanshutaikwani456-dt/job-agent-pipeline.git
cd job-agent-pipeline
```

### 2. Install dependencies
```bash
# Automatically sets up virtualenv and installs all packages in ~10 seconds
uv sync
```

### 3. Setup your environment
```bash
cp .env.example .env
```
*(Optionally add your `GEMINI_API_KEY` to `.env` for deep AI analysis)*

### 4. Configure your profile
Edit [`config/master_profile.json`](config/master_profile.json) with your personal experience, education, and technical skills (refer to `config/master_profile.example.json` as a reference).

### 5. Run the full pipeline!
```bash
uv run python run.py all --min-score 75
```

---

## ⚙️ Configuration Guide

### Target Roles & Locations (`config/settings.yaml`)
Customize your search criteria in [`config/settings.yaml`](config/settings.yaml):
```yaml
search:
  roles:
    - "AI Engineer"
    - "Full Stack Developer"
    - "Software Engineer"
  locations:
    - "Remote"
    - "India"
    - "Bangalore"
    - "United States"
  sites:
    - "linkedin"
    - "indeed"
    - "glassdoor"
    - "zip_recruiter"
  results_per_role: 15
  hours_old: 168 # Past 7 days
```

### Candidate Master Profile (`config/master_profile.json`)
The central source of truth for resume tailoring:
- `personal`: Name, title, phone, email, LinkedIn, GitHub, location.
- `summary`: High-level professional value proposition.
- `technical_skills`: Key competencies categorized by domain.
- `experience`: Work history with quantifiable achievements.
- `projects`: Standout personal/production projects.
- `screening_defaults`: Pre-configured answers for common ATS questions (work authorization, sponsorship, notice period, years of experience).

---

## 📖 CLI Command Reference

All commands are executed via `uv run python run.py <command>`:

| Command | Options | Description |
| :--- | :--- | :--- |
| `all` | `--min-score <n>`, `--apply-now` | **End-to-End Pipeline**: Search ➔ Score ➔ Tailor ➔ Dashboard |
| `search` | `-r <role>`, `-l <loc>` | Scrapes fresh postings across configured job boards |
| `score` | `-n <limit>` | Parses job descriptions and calculates match scores (0–100%) |
| `tailor` | `-s <min_score>`, `-n <limit>` | Generates 1-page ATS PDF resumes and tailored cover letters in `output/` |
| `login` | *None* | **One-time Login**: Opens Chrome to log into LinkedIn & Indeed permanently |
| `apply` | `-n <limit>` | Launches Playwright auto-fill bot with human review before final submit |
| `outreach` | `-j <job_id>`, `-s <min_score>` | Displays 1-click recruiter links & tailored networking messages |
| `send-email` | `-j <job_id>`, `-t <email>`, `--dry-run` | Sends cold email with tailored resume PDF attached via Gmail SMTP |
| `dashboard` | `-s <status>`, `--web` | Renders terminal summary table and exports `dashboard.html` |

---

## 🔍 Deep Dive into Pipeline Stages

### 1. Job Discovery & Aggregation
Uses `python-jobspy` to query postings across LinkedIn, Indeed, Glassdoor, and ZipRecruiter.
```bash
# Search specific roles and locations on the fly:
uv run python run.py search -r "AI Engineer" -r "Full Stack Developer" -l "Remote"
```
Jobs are cleaned, deduplicated, and stored locally in [`jobs.db`](jobs.db).

### 2. Semantic Fit & ATS Scoring
Compares each job description against your master profile using Gemini 2.5 Flash:
```bash
uv run python run.py score --limit 25
```
Evaluates:
- Core technical skills overlap (40%)
- Domain & project relevance (30%)
- Seniority & scope alignment (20%)
- Screening/education fit (10%)

### 3. Single-Page ATS Resume Generation
Generates a strictly single-page, ATS-optimized vector PDF with responsive typography and semantic hierarchy:
```bash
uv run python run.py tailor --min-score 80
```
Outputs:
- Resumes: `output/resumes/<Company>_<JobId>_Resume.pdf`
- Cover Letters: `output/cover_letters/<Company>_<JobId>_CoverLetter.txt`

### 4. Persistent Browser Auto-Apply
Prevents anti-bot lockouts and repetitive sign-in prompts using Playwright persistent profiles:

1. **One-Time Setup**:
   ```bash
   uv run python run.py login
   ```
   Sign into LinkedIn (and Indeed) once in the opened Chrome window and press Enter. Your cookies are saved locally in `.browser_profile/`.

2. **Auto-Fill Application**:
   ```bash
   uv run python run.py apply --limit 5
   ```
   - Automatically navigates to the job.
   - For **LinkedIn Easy Apply**: Opens the dialog, fills phone/email, attaches your tailored resume, answers standard questions, and advances to the Review step.
   - For **External ATS** (Greenhouse, Lever, etc.): Follows the redirect and autofills all fields.
   - **Human-in-the-Loop Pause**: Allows you to review everything in Chrome before pressing `[Enter]` to submit.

### 5. Recruiter & Referral Outreach
Referrals yield **4x to 10x higher response rates** than cold applications:
```bash
# View 1-click people finder links and copy-paste notes for any job:
uv run python run.py outreach -j <job_id>

# Send cold email with tailored resume attached directly:
uv run python run.py send-email -j <job_id> -t recruiter@company.com
```

---

## 🔒 Security & Privacy

- **100% Local**: All scraped listings, match scores, resumes, and candidate details reside entirely on your machine in `jobs.db`.
- **Zero Credential Leaks**: Credentials in `.env` and `.browser_profile/` are strictly ignored by `.gitignore`.
- **Safe Automation**: Human-in-the-loop confirmation ensures you retain complete control over every submitted application.

---

## 📄 License

Distributed under the MIT License. Feel free to use, modify, and distribute.
