"""
Substack Weekly Reminder
------------------------
Calls Claude API to generate 10 fresh AI/ML article ideas,
then emails them to you via Gmail OAuth.

Runs automatically every Monday at 9am IST via GitHub Actions.
"""

import os
import sys
import json
import base64
import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Ensure UTF-8 output encoding for consoles that default to CP1252/etc (e.g. Windows CMD/PowerShell)
if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, IOError):
        pass


from google import genai
from google.genai import types
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build


# Load .env file if it exists at the module level
if os.path.exists(".env"):
    with open(".env", "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, val = line.split("=", 1)
                os.environ[key.strip()] = val.strip()

# Lazy environment config helpers
def get_config():
    return {
        "GEMINI_API_KEY": os.environ.get("GEMINI_API_KEY", ""),
        "GMAIL_CLIENT_ID": os.environ.get("GMAIL_CLIENT_ID", ""),
        "GMAIL_CLIENT_SECRET": os.environ.get("GMAIL_CLIENT_SECRET", ""),
        "GMAIL_REFRESH_TOKEN": os.environ.get("GMAIL_REFRESH_TOKEN", ""),
        "YOUR_EMAIL": os.environ.get("YOUR_EMAIL", ""),
        "WRITE_DAY": os.environ.get("WRITE_DAY", "Wednesday"),
        "NICHE": os.environ.get("NICHE", "AI/ML engineering, MLOps, LLMs, research papers, practical tutorials"),
        "AUDIENCE": os.environ.get("AUDIENCE", "ML engineers and practitioners")
    }



def get_week_number():
    now = datetime.date.today()
    return now.isocalendar()[1]


def generate_ideas() -> dict:
    """Call Gemini to generate 10 article ideas + 4 short post ideas."""
    config = get_config()
    client = genai.Client(api_key=config["GEMINI_API_KEY"])

    week = get_week_number()
    year = datetime.date.today().year

    prompt = f"""Generate 10 unique, specific, high-quality Substack article ideas for an AI/ML engineer.

Niche: {config['NICHE']}
Target audience: {config['AUDIENCE']}
Week: {week} of {year}

Make ideas timely, opinionated, and specific — not generic. Mix:
- Deep technical tutorials
- Opinion/perspective pieces  
- Paper breakdowns
- Career/industry takes
- Practical how-tos

Return ONLY valid JSON with this exact shape:
{{
  "topics": [
    {{"title": "Article title (under 12 words)", "desc": "One compelling sentence on why this is worth writing."}}
  ],
  "post_ideas": [
    "Short punchy post idea (1-2 lines, works as a standalone Substack note)"
  ],
  "email_intro": "Two warm, motivating sentences introducing this week's ideas. Address me as Shubham."
}}"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        )
    )

    raw = response.text.strip()
    return json.loads(raw)


def build_email_html(data: dict) -> tuple[str, str]:
    """Return (subject, html_body) for the weekly email."""
    config = get_config()
    write_day = config["WRITE_DAY"]
    today = datetime.date.today().strftime("%B %d, %Y")
    week  = get_week_number()

    subject = f"📝 Week {week} Substack ideas — write on {write_day}!"

    topics_html = "\n".join(
        f"""<tr>
          <td style="padding:12px 0; border-bottom:1px solid #f0f0f0; vertical-align:top;">
            <span style="display:inline-block;background:#fff3ee;color:#ff6b35;
              font-size:11px;font-weight:700;padding:2px 8px;border-radius:4px;
              margin-bottom:6px;letter-spacing:0.05em;">0{i+1}</span><br>
            <strong style="font-size:15px;color:#111;">{t['title']}</strong><br>
            <span style="font-size:13px;color:#666;line-height:1.5;">{t['desc']}</span>
          </td>
        </tr>"""
        for i, t in enumerate(data["topics"])
    )

    posts_html = "\n".join(
        f'<li style="margin-bottom:8px;font-size:14px;color:#333;">{p}</li>'
        for p in data.get("post_ideas", [])
    )

    html = f"""<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"></head>
<body style="margin:0;padding:0;background:#f9f9f7;font-family:'Helvetica Neue',Arial,sans-serif;">
  <div style="max-width:600px;margin:32px auto;background:#fff;border-radius:12px;
    overflow:hidden;border:1px solid #eee;">

    <!-- Header -->
    <div style="background:#0d0d0d;padding:32px 36px;">
      <div style="font-size:11px;color:#ff6b35;font-weight:700;letter-spacing:0.12em;
        text-transform:uppercase;margin-bottom:8px;">Weekly Writing Reminder</div>
      <h1 style="margin:0;font-size:26px;color:#fff;font-weight:400;line-height:1.2;">
        Your ideas for<br><em style="color:#ff6b35;">Week {week}</em>
      </h1>
      <p style="margin:12px 0 0;font-size:13px;color:#888;">{today} · Write on {write_day}</p>
    </div>

    <!-- Intro -->
    <div style="padding:24px 36px 0;">
      <p style="font-size:15px;color:#333;line-height:1.7;margin:0;">
        {data['email_intro']}
      </p>
    </div>

    <!-- Article Ideas -->
    <div style="padding:24px 36px;">
      <div style="font-size:11px;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;
        color:#999;margin-bottom:16px;">📰 10 Article Ideas — pick one for {write_day}</div>
      <table style="width:100%;border-collapse:collapse;">
        {topics_html}
      </table>
    </div>

    <!-- Post Ideas -->
    <div style="padding:0 36px 32px;">
      <div style="background:#f9f9f7;border-radius:10px;padding:20px 24px;">
        <div style="font-size:11px;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;
          color:#999;margin-bottom:14px;">💬 Short Post Ideas — pick 2 this week</div>
        <ol style="margin:0;padding-left:20px;">
          {posts_html}
        </ol>
      </div>
    </div>

    <!-- Footer -->
    <div style="background:#f0ede8;padding:20px 36px;text-align:center;">
      <p style="margin:0;font-size:13px;color:#888;">
        Consistency is the only moat. Happy writing 🚀<br>
        <span style="font-size:11px;color:#bbb;">Auto-generated · 
        <a href="https://github.com" style="color:#bbb;">substack-reminder</a></span>
      </p>
    </div>
  </div>
</body>
</html>"""

    return subject, html


def get_gmail_service():
    """Build an authenticated Gmail service using stored OAuth credentials."""
    config = get_config()
    creds = Credentials(
        token=None,
        refresh_token=config["GMAIL_REFRESH_TOKEN"],
        client_id=config["GMAIL_CLIENT_ID"],
        client_secret=config["GMAIL_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token",
        scopes=["https://www.googleapis.com/auth/gmail.send"]
    )
    # Refresh to get a valid access token
    creds.refresh(Request())
    return build("gmail", "v1", credentials=creds)


def send_email(subject: str, html_body: str):
    """Send the email via Gmail API."""
    config = get_config()
    service = get_gmail_service()

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = config["YOUR_EMAIL"]
    msg["To"]      = config["YOUR_EMAIL"]

    msg.attach(MIMEText(html_body, "html"))

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    service.users().messages().send(
        userId="me",
        body={"raw": raw}
    ).execute()

    print(f"✓ Email sent to {config['YOUR_EMAIL']}: {subject}")


def main():
    import sys
    import webbrowser

    # Simple CLI arguments
    dry_run = "--dry-run" in sys.argv or "--mock" in sys.argv

    print("── Substack Weekly Reminder ──")

    # Check environment variables if not a dry run
    if not dry_run:
        missing_vars = []
        for var in ["GEMINI_API_KEY", "GMAIL_CLIENT_ID", "GMAIL_CLIENT_SECRET", "GMAIL_REFRESH_TOKEN", "YOUR_EMAIL"]:
            if var not in os.environ:
                missing_vars.append(var)
        if missing_vars:
            print(f"Error: Missing environment variables: {', '.join(missing_vars)}")
            print("Please copy .env.example to .env and configure them, or run with --dry-run / --mock to test.")
            sys.exit(1)

    print(f"Generating ideas for week {get_week_number()}…")

    if dry_run:
        print("Using mock data (Dry Run mode)...")
        data = {
            "topics": [
                {"title": "Building a Real-time Feature Store with Redis and Hopsworks", "desc": "Step-by-step tutorial on setting up low-latency features for online ML inference models."},
                {"title": "Why LLM Agents Fail in Production: 3 Hard Lessons", "desc": "An opinionated look at the gap between demo-ready agents and reliable production systems."},
                {"title": "Paper Breakdown: 'Attention Is All You Need' - 10 Years Later", "desc": "A retrospective analysis of the transformer architecture's long-term impacts and current evolutionary paths."},
                {"title": "The Rise of Small Language Models (SLMs) on the Edge", "desc": "Exploring how models like Phi-3 and Llama-3-8B are changing local deployment economics."},
                {"title": "Implementing DSPy: Programmatic Prompt Engineering in Practice", "desc": "A practical guide to moving away from hand-crafted prompt templates to compiler-driven prompts."},
                {"title": "MLOps vs LLMOps: What's the Real Difference?", "desc": "An analysis of how infrastructure requirements change when managing generative vs predictive models."},
                {"title": "Fine-Tuning Llama 3 on a Single GPU with QLoRA", "desc": "A hands-on walk-through using Hugging Face TRL and PEFT libraries to optimize memory usage."},
                {"title": "Vector Databases in 2026: Choosing Between pgvector, Qdrant, and Pinecone", "desc": "A comprehensive comparison focusing on scaling performance, ease of hosting, and costs."},
                {"title": "How to Build a Retrieval-Augmented Generation (RAG) Evaluation Pipeline", "desc": "Using Ragas and TruLens to objectively measure RAG precision, recall, and faithfulness."},
                {"title": "Career Guide: The Shift from ML Engineer to AI Engineer", "desc": "A pragmatic look at how the skills required in the industry are changing in the generative AI era."}
            ],
            "post_ideas": [
                "Prompt engineering is just software engineering with a high-variance compiler. Discuss.",
                "In 2026, the best ML models are no longer the ones with the most parameters, but the ones with the cleanest data pipelines.",
                "If your RAG system is hallucinating, 90% of the time it's a chunking/indexing problem, not a LLM capabilities problem.",
                "Just implemented DSPy on a project. Writing raw prompts now feels like writing raw assembly code."
            ],
            "email_intro": "Hey Shubham! Here is your curated list of timely, high-quality article ideas for this week. Pick one to write on Wednesday to keep your Substack growing."
        }
    else:
        data = generate_ideas()

    print(f"✓ Generated {len(data['topics'])} article ideas")

    subject, html = build_email_html(data)
    print(f"✓ Built email: {subject}")

    if dry_run:
        preview_file = "preview_email.html"
        with open(preview_file, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"✓ Saved email preview to {preview_file}")

        # Open in default web browser
        abs_path = os.path.abspath(preview_file)
        webbrowser.open(f"file:///{abs_path}")
        print("✓ Opened preview in browser")
    else:
        send_email(subject, html)

    print("── Done ──")


if __name__ == "__main__":
    main()
