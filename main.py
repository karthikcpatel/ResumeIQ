"""
main.py
-------
FastAPI application for ResumeIQ — QA Resume Screener.

Routes:
  GET  /          → Serves the HTML frontend
  POST /analyze   → Accepts resume (text or file) + config, returns JSON result
"""

import os
from dotenv import load_dotenv

load_dotenv()   # Load ANTHROPIC_API_KEY from .env before anything else
print("KEY LOADED:", os.getenv("ANTHROPIC_API_KEY") is not None)

from fastapi import FastAPI, File, Form, Request, UploadFile, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from parser import extract_text
from screener import analyze_resume


# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="ResumeIQ",
    description="AI-powered QA resume screening utility",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Serve the main screening UI."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/analyze")
async def analyze(
    resume_text: str       = Form(default=""),
    role:        str       = Form(default="QA Engineer"),
    keywords:    str       = Form(default=""),   # comma-separated
    threshold:   int       = Form(default=60),
    exp_level:   str       = Form(default="any"),
    file:        UploadFile = File(default=None),
):
    """
    Main analysis endpoint.

    Accepts either:
      - A plain-text resume in the `resume_text` form field, OR
      - A PDF / DOC / DOCX file upload in the `file` field.

    Returns a JSON object with score, verdict, keyword hits/misses,
    breakdown scores, and a recruiter summary.
    """

    # ── 1. Get resume text ──────────────────────────────────────────────────
    extracted_text = resume_text.strip()

    if file and file.filename:
        try:
            file_bytes = await file.read()
            extracted_text = extract_text(file_bytes, file.filename)
        except ValueError as e:
            raise HTTPException(status_code=422, detail=str(e))

    if not extracted_text:
        raise HTTPException(
            status_code=400,
            detail="No resume content provided. Upload a file or paste resume text."
        )

    # ── 2. Parse keywords ───────────────────────────────────────────────────
    keyword_list = [k.strip() for k in keywords.split(",") if k.strip()]

    if not keyword_list:
        raise HTTPException(
            status_code=400,
            detail="No keywords provided. Please add at least one keyword."
        )

    # ── 3. Run AI screening ─────────────────────────────────────────────────
    try:
        result = analyze_resume(
            resume_text=extracted_text,
            role=role,
            keywords=keyword_list,
            threshold=threshold,
            exp_level=exp_level,
        )
    except ValueError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Screening failed: {str(e)}"
        )

    return JSONResponse(content=result)


# ---------------------------------------------------------------------------
# Health check (useful for load balancers / Docker health checks)
# ---------------------------------------------------------------------------

@app.get("/health")
async def health():
    return {"status": "ok"}
