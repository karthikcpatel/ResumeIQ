"""
screener.py
-----------
Sends resume text to the Anthropic Claude API and returns a
structured screening result as a Python dict.
"""

import json
import os
import anthropic
from dotenv import load_dotenv

# Load .env first, before the client is instantiated
load_dotenv()

# Initialise client once at module level — reads ANTHROPIC_API_KEY from env
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

SYSTEM_PROMPT = """You are an expert QA/Testing recruitment screener with deep \
knowledge of software quality assurance, test automation, and hiring standards.

Analyze the provided resume against the role requirements and return ONLY a \
valid JSON object — no markdown fences, no explanation, no preamble.

Return exactly this structure:
{
  "score": <integer 0-100, overall fit score>,
  "keyword_hits": [<keywords from the provided list that appear in the resume>],
  "keyword_misses": [<keywords from the provided list NOT found in the resume>],
  "breakdown": {
    "keyword":    <integer 0-100, keyword match score, weight 40%>,
    "experience": <integer 0-100, experience relevance score, weight 30%>,
    "tools":      <integer 0-100, tool proficiency score, weight 20%>,
    "certs":      <integer 0-100, certifications score, weight 10%>
  },
  "verdict": "<one of: STRONG FIT | GOOD FIT | PARTIAL FIT | WEAK FIT>",
  "summary": "<2-3 sentence recruiter-friendly summary of fit, key strengths, and gaps>"
}"""


def analyze_resume(
    resume_text: str,
    role: str,
    keywords: list[str],
    threshold: int,
    exp_level: str,
) -> dict:
    user_prompt = f"""Role: {role}
Experience level required: {exp_level}
Must-have keywords to check: {', '.join(keywords)}
Shortlist threshold: {threshold}%

Resume:
---
{resume_text}
---

Analyze this resume and return the JSON screening result."""

    message = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )

    raw_text = message.content[0].text.strip()
    raw_text = raw_text.removeprefix("```json").removeprefix("```")
    raw_text = raw_text.removesuffix("```").strip()

    try:
        return json.loads(raw_text)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Claude returned invalid JSON: {e}\nRaw response:\n{raw_text}"
        )