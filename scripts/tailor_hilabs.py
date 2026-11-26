"""
Generates tailored single-page ATS PDF resume and tailored cover letter specifically
for the HiLabs AI Engineering opening.
"""

import os
import json
from datetime import datetime
from jinja2 import Environment, FileSystemLoader
from rich.console import Console

from src.tailor import convert_html_to_pdf

console = Console()
PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))
TEMPLATE_DIR = os.path.join(PROJECT_ROOT, "templates")
OUTPUT_RESUMES_DIR = os.path.join(PROJECT_ROOT, "output", "resumes")
OUTPUT_COVERS_DIR = os.path.join(PROJECT_ROOT, "output", "cover_letters")

os.makedirs(OUTPUT_RESUMES_DIR, exist_ok=True)
os.makedirs(OUTPUT_COVERS_DIR, exist_ok=True)

jinja_env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))

# Tailored Profile for HiLabs AI Engineering
hilabs_profile = {
    "personal": {
        "full_name": "Deepanshu Taikwani",
        "title": "AI Engineer | Agentic AI & Full Stack",
        "phone": "+91 9982082656",
        "email": "deepanshutaikwani456@gmail.com",
        "linkedin": "https://linkedin.com/in/deepanshutaikwani",
        "github": "https://github.com/deepanshutaikwani",
        "location": "Hyderabad, Telangana, India"
    },
    "tailored_title": "AI Engineer (Agentic AI, Full Stack & GenAI)",
    "tailored_summary": "Full-spectrum AI Engineer with 2.5+ years of experience architecting production multi-agent LLM systems, scalable data platforms, and high-performance healthcare/biopharma interfaces. Architected an agentic platform orchestrating 13+ complex domain tools with Next.js and Node.js for 60+ scientists across 3+ enterprise biopharma clients, cutting workflow configuration time by 25%. Built autonomous research-monitoring agents using Google ADK and Gemini API. Highly proficient across Frontend (React 18, Next.js, TypeScript), Backend (Python, FastAPI, Node.js, REST APIs), AI Tooling (RAG pipelines, vector DBs, prompt engineering, multi-agent orchestration), and test automation (Playwright).",
    "technical_skills": {
        "AI & GenAI Tooling": [
            "Agentic Workflows", "Multi-Agent Systems", "LLM Orchestration", "Tool Calling", "RAG Pipelines",
            "Prompt Engineering", "Vector Databases (ChromaDB)", "Embeddings", "Google ADK", "Gemini API",
            "BAML", "LLM Integration", "AI-assisted coding (Cursor, Claude, Copilot)"
        ],
        "Frontend Engineering": [
            "React.js 18", "Next.js", "TypeScript", "JavaScript", "Tailwind CSS", "shadcn/ui", "Vite",
            "React Query", "Zustand", "Responsive UI", "State Management"
        ],
        "Backend & Microservices": [
            "Python", "FastAPI", "Node.js", "Express.js", "RESTful APIs", "GraphQL", "SSE Streaming",
            "WebSockets", "Microservices Architecture"
        ],
        "Data & Databases": [
            "PostgreSQL", "MySQL", "MongoDB", "Redis", "SQL Querying", "Data Pipelines"
        ],
        "DevOps, MLOps & Testing": [
            "Docker", "AWS", "Nginx", "GitHub Actions (CI/CD)", "Playwright (E2E Test Automation)",
            "Linux", "Agile/Scrum"
        ]
    },
    "experience": [
        {
            "company": "Aganitha Cognitive Solutions",
            "location": "Hyderabad, India",
            "title": "Junior Agentic AI Developer",
            "period": "Sept 2025 – Present",
            "highlights": [
                "Architected an <strong>agentic AI platform</strong> using Next.js, Node.js, and a multi-agent LLM system to orchestrate <strong>13+ bioinformatics and healthcare tools</strong>, enabling non-engineering scientists to independently run complex multi-step analyses.",
                "Collaborated with domain scientists to define workflow requirements and validate outputs, driving adoption among <strong>60+ active users across 3+ biopharma enterprise clients</strong> and cutting manual workflow configuration time by <strong>25%</strong>.",
                "Engineered a <strong>'Create Micro-app'</strong> feature that automatically transforms LLM-generated research reports into interactive MDX dashboards, cutting dashboard creation time from hours to minutes for enterprise clients."
            ]
        },
        {
            "company": "Aganitha Cognitive Solutions",
            "location": "Hyderabad, India",
            "title": "Junior Web Developer",
            "period": "Sept 2024 – Aug 2025",
            "highlights": [
                "Solely designed and engineered the end-to-end frontend of <strong>DBTIPS</strong>, an enterprise healthcare & bioinformatics SaaS platform (React 18, TypeScript, Vite) serving internal R&D and global pharma clients, handling <strong>50,000+ biological, patent, and patient records</strong>.",
                "Engineered React.lazy, Suspense, and modular code-splitting across 30+ components to achieve a <strong>70% bundle size reduction</strong> and <strong>50% faster FCP</strong>, cutting page load times to sub-500ms across data-heavy modules."
            ]
        },
        {
            "company": "Aganitha Cognitive Solutions",
            "location": "Hyderabad, India",
            "title": "Web Developer Intern",
            "period": "Jan 2024 – Aug 2024",
            "highlights": [
                "Designed and owned ACE (Enzyme Characterization & Optimization Platform) end-to-end from Figma wireframes to a production React frontend supporting deep learning bioinformatics workflows.",
                "Authored automated end-to-end test suites using <strong>Playwright</strong> and JavaScript for React.js web applications, covering critical user paths and preventing regressions."
            ]
        }
    ],
    "projects": [
        {
            "name": "BioWatch",
            "period": "Nov 2025 – Jan 2026",
            "tech_stack": ["Python", "Google ADK", "Gemini API", "FastAPI", "Celery", "Redis", "Docker"],
            "highlights": [
                "Built an autonomous biopharma/healthcare research monitoring agent using <strong>Google ADK and Gemini API</strong> that interprets natural language queries, retrieves domain literature & clinical news, and generates structured MDX reports with citations.",
                "Designed a multi-step LLM pipeline for <strong>intent parsing, query refinement, and output validation</strong>, optimizing RAG retrieval accuracy and eliminating hallucinations.",
                "Implemented a subscription monitoring system with scheduled execution using <strong>Celery and Redis</strong>, enabling automated research tracking and real-time notifications."
            ]
        }
    ],
    "education": [
        {
            "institution": "University of Hyderabad",
            "degree": "Master of Computer Applications (MCA)",
            "gpa": "8.4 / 10",
            "location": "Hyderabad, Telangana",
            "period": "Nov 2022 – May 2024"
        }
    ]
}

def generate_hilabs_packet():
    # Render Resume HTML
    resume_template = jinja_env.get_template("resume_template.html")
    rendered_html = resume_template.render(
        personal=hilabs_profile["personal"],
        tailored_title=hilabs_profile["tailored_title"],
        tailored_summary=hilabs_profile["tailored_summary"],
        technical_skills=hilabs_profile["technical_skills"],
        experience=hilabs_profile["experience"],
        projects=hilabs_profile["projects"],
        education=hilabs_profile["education"]
    )

    html_path = os.path.join(OUTPUT_RESUMES_DIR, "HiLabs_AI_Engineer_Resume.html")
    pdf_path = os.path.join(OUTPUT_RESUMES_DIR, "HiLabs_AI_Engineer_Resume.pdf")
    cover_path = os.path.join(OUTPUT_COVERS_DIR, "HiLabs_AI_Engineer_CoverLetter.txt")

    with open(html_path, "w", encoding="utf-8") as f:
        f.write(rendered_html)

    console.print(f"[cyan]🎨 Generating PDF for HiLabs AI Engineering role...[/cyan]")
    convert_html_to_pdf(html_path, pdf_path)
    if os.path.exists(html_path):
        os.remove(html_path)

    # Generate Tailored Cover Letter
    cover_letter_content = f"""Deepanshu Taikwani
Hyderabad, Telangana, India
+91 9982082656 | deepanshutaikwani456@gmail.com
https://linkedin.com/in/deepanshutaikwani

Date: {datetime.now().strftime("%B %d, %Y")}

Hiring Team, AI Engineering
HiLabs

Subject: Application for AI Engineering (Junior AI Engineer) position

Dear Hiring Manager and Engineering Team,

I am writing to express my strong enthusiasm for the AI Engineering opportunity at HiLabs. Having closely followed HiLabs' mission to transform healthcare data quality and payer outcomes through AI-first innovations, I am eager to contribute my 2.5+ years of production experience in agentic AI architectures, full-spectrum engineering, and complex healthcare data platforms.

Your role specifically seeks full-spectrum engineers proficient in at least three key pillars across Frontend, Backend, AI Tools, and Automation. My background bridges four of these core areas with demonstrated production impact:

1. AI Tools & GenAI: At Aganitha Cognitive Solutions, I architected an agentic AI platform using multi-agent LLM systems to orchestrate 13+ domain tools for 60+ scientists across 3+ enterprise biopharma clients, cutting manual workflow configuration time by 25%. In addition, I built BioWatch—an autonomous research agent using Google ADK, Gemini API, FastAPI, Celery, and Redis for intent parsing, query refinement, and citation-backed MDX reporting.
2. Frontend & Responsive UI: I solely engineered the end-to-end frontend of DBTIPS (React 18, TypeScript, Vite) managing 50,000+ complex biological, patent, and patient records. By implementing React.lazy, Suspense, and modular code-splitting across 30+ components, I achieved a 70% bundle size reduction and sub-500ms load times across data-heavy modules.
3. Backend & Microservices: I have built production-grade REST APIs, asynchronous pipelines, and real-time streaming services utilizing Python, FastAPI, Node.js, Express, and Redis.
4. Automation & Testing: I have authored comprehensive automated end-to-end test suites using Playwright and JavaScript, covering critical user paths and preventing regressions in mission-critical applications.

With a Master of Computer Applications (MCA) from the University of Hyderabad (GPA: 8.4/10), proven domain experience in biopharma/healthcare data platforms, and a high-ownership mindset, I am prepared to step in and immediately contribute to shipping scalable, HIPAA-compliant AI products at HiLabs.

Thank you for your time and consideration. I welcome the opportunity to discuss how my technical expertise in agentic AI and full-stack systems can support HiLabs' ongoing mission.

Sincerely,

Deepanshu Taikwani
"""
    with open(cover_path, "w", encoding="utf-8") as f:
        f.write(cover_letter_content)

    console.print(f"[bold green]✓ Successfully generated HiLabs tailored packet![/bold green]")
    console.print(f"  • PDF Resume: {pdf_path}")
    console.print(f"  • Cover Letter: {cover_path}")
    return pdf_path, cover_path

if __name__ == "__main__":
    generate_hilabs_packet()
