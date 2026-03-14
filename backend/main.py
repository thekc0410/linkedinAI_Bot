import os
import re
import json
import time
import random
import asyncio
import httpx
import fitz  # PyMuPDF
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from bs4 import BeautifulSoup
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="LinkedIn Job Matcher API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0",
    "Mozilla/5.0 (Macintdon; Intel Mac OS X 14_3) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.3 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36 Edg/121.0.0.0",
]


def get_headers():
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Cache-Control": "max-age=0",
    }


class ResumeProfile(BaseModel):
    name: str
    skills: List[str]
    years_of_experience: float
    education: List[str]
    experience: List[dict]


class JobSearchRequest(BaseModel):
    profile: ResumeProfile
    job_title: str = "Python Developer"
    location: str = "Bengaluru, Karnataka, India"
    max_results: int = 20


class JobMatch(BaseModel):
    title: str
    company: str
    location: str
    job_url: str
    job_id: str
    description: str
    easy_apply: bool
    score: int
    matched_skills: List[str]
    missing_skills: List[str]
    reason: str


class JobSearchResponse(BaseModel):
    easy_apply_jobs: List[JobMatch]
    other_good_matches: List[JobMatch]


@app.post("/parse-resume")
async def parse_resume(file: UploadFile = File(...)):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    contents = await file.read()

    try:
        doc = fitz.open(stream=contents, filetype="pdf")
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to extract PDF text: {str(e)}")

    if not text.strip():
        raise HTTPException(status_code=400, detail="Could not extract text from the PDF.")

    prompt = f"""Extract structured information from this resume text and return ONLY a valid JSON object with no markdown, no code blocks, no extra text.

Resume text:
{text[:6000]}

Return this exact JSON structure:
{{
  "name": "Full Name",
  "skills": ["skill1", "skill2", "skill3"],
  "years_of_experience": 3.5,
  "education": ["Degree from University, Year"],
  "experience": [
    {{
      "title": "Job Title",
      "company": "Company Name",
      "duration": "Jan 2021 - Present",
      "description": "Brief description"
    }}
  ]
}}

Rules:
- skills: extract all technical and soft skills mentioned
- years_of_experience: calculate total professional experience as a number
- education: list each degree/certification
- experience: list each job role
- Return ONLY the JSON, nothing else"""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=2000,
        )
        raw = response.choices[0].message.content.strip()
        # Strip markdown code blocks if present
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
        profile_data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse AI response as JSON: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Groq API error: {str(e)}")

    return profile_data


def parse_jobs_from_html(html: str, easy_apply: bool) -> List[dict]:
    soup = BeautifulSoup(html, "html.parser")
    jobs = []

    job_cards = soup.find_all("div", class_=re.compile(r"job-search-card|base-card"))
    if not job_cards:
        job_cards = soup.find_all("li", class_=re.compile(r"jobs-search-results__list-item|result-card"))

    for card in job_cards:
        try:
            title_el = card.find(["h3", "h4"], class_=re.compile(r"base-search-card__title|job-result-card__title"))
            company_el = card.find(["h4", "a"], class_=re.compile(r"base-search-card__subtitle|job-result-card__company-name"))
            location_el = card.find(["span", "div"], class_=re.compile(r"job-search-card__location|job-result-card__location"))
            link_el = card.find("a", class_=re.compile(r"base-card__full-link|job-result-card__full-card-link|result-card__full-card-link"))

            if not title_el or not link_el:
                continue

            title = title_el.get_text(strip=True)
            company = company_el.get_text(strip=True) if company_el else "Unknown"
            location = location_el.get_text(strip=True) if location_el else "Unknown"
            job_url = link_el.get("href", "").split("?")[0]
            job_id = ""
            if "/jobs/view/" in job_url:
                job_id = job_url.rstrip("/").split("/")[-1]

            if not title or not job_url:
                continue

            jobs.append({
                "title": title,
                "company": company,
                "location": location,
                "job_url": job_url,
                "job_id": job_id,
                "description": "",
                "easy_apply": easy_apply,
            })
        except Exception:
            continue

    return jobs


async def fetch_job_description(client_http: httpx.AsyncClient, job_url: str) -> str:
    try:
        await asyncio.sleep(random.uniform(1, 2))
        response = await client_http.get(job_url, headers=get_headers(), timeout=10, follow_redirects=True)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, "html.parser")
            desc_el = soup.find("div", class_=re.compile(r"description__text|show-more-less-html"))
            if desc_el:
                return desc_el.get_text(strip=True)[:2000]
    except Exception:
        pass
    return ""


async def scrape_linkedin_jobs(job_title: str, location: str, max_results: int, easy_apply: bool) -> List[dict]:
    jobs = []
    params = {
        "keywords": job_title,
        "location": location,
        "start": "0",
        "count": str(min(max_results, 25)),
    }
    if easy_apply:
        params["f_AL"] = "true"

    url = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"

    async with httpx.AsyncClient() as client_http:
        try:
            await asyncio.sleep(random.uniform(1, 2))
            response = await client_http.get(url, params=params, headers=get_headers(), timeout=15, follow_redirects=True)

            if response.status_code == 200:
                jobs = parse_jobs_from_html(response.text, easy_apply)
            else:
                # Fallback to main search page
                fallback_url = "https://www.linkedin.com/jobs/search/"
                await asyncio.sleep(random.uniform(1, 2))
                response = await client_http.get(fallback_url, params=params, headers=get_headers(), timeout=15, follow_redirects=True)
                if response.status_code == 200:
                    jobs = parse_jobs_from_html(response.text, easy_apply)
        except Exception:
            pass

        # Fetch descriptions for first N jobs
        jobs = jobs[:max_results]
        for job in jobs[:10]:  # limit description fetches
            if job.get("job_url"):
                job["description"] = await fetch_job_description(client_http, job["job_url"])

    return jobs


def score_job_with_groq(profile: ResumeProfile, job: dict) -> dict:
    skills_str = ", ".join(profile.skills[:30])
    exp_str = json.dumps(profile.experience[:3], indent=2)
    job_desc = job.get("description", "") or f"{job['title']} at {job['company']}"

    prompt = f"""You are a job matching expert. Score how well this candidate matches the job.

CANDIDATE PROFILE:
- Name: {profile.name}
- Skills: {skills_str}
- Years of Experience: {profile.years_of_experience}
- Education: {", ".join(profile.education[:2])}
- Recent Experience: {exp_str}

JOB:
- Title: {job['title']}
- Company: {job['company']}
- Location: {job['location']}
- Description: {job_desc[:1500]}

Return ONLY a valid JSON object (no markdown, no code blocks):
{{
  "score": <integer 1-100>,
  "matched_skills": ["skill1", "skill2"],
  "missing_skills": ["skill3", "skill4"],
  "reason": "One sentence explaining the match quality."
}}

Be strict: 90+ = near perfect, 80-89 = strong, 70-79 = decent, below 70 = poor."""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=500,
        )
        raw = response.choices[0].message.content.strip()
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
        return json.loads(raw)
    except Exception:
        return {"score": 0, "matched_skills": [], "missing_skills": [], "reason": "Could not score this job."}


@app.post("/find-jobs", response_model=JobSearchResponse)
async def find_jobs(request: JobSearchRequest):
    per_side = max(request.max_results // 2, 10)

    easy_jobs_raw, all_jobs_raw = await asyncio.gather(
        scrape_linkedin_jobs(request.job_title, request.location, per_side, easy_apply=True),
        scrape_linkedin_jobs(request.job_title, request.location, per_side, easy_apply=False),
    )

    # Deduplicate all_jobs_raw against easy_jobs
    easy_ids = {j["job_id"] for j in easy_jobs_raw if j["job_id"]}
    other_jobs_raw = [j for j in all_jobs_raw if j["job_id"] not in easy_ids or not j["job_id"]]

    def score_jobs(jobs_raw: List[dict]) -> List[JobMatch]:
        scored = []
        for job in jobs_raw:
            result = score_job_with_groq(request.profile, job)
            score = result.get("score", 0)
            if score >= 70:
                scored.append(JobMatch(
                    title=job["title"],
                    company=job["company"],
                    location=job["location"],
                    job_url=job["job_url"],
                    job_id=job["job_id"],
                    description=job.get("description", ""),
                    easy_apply=job["easy_apply"],
                    score=score,
                    matched_skills=result.get("matched_skills", []),
                    missing_skills=result.get("missing_skills", []),
                    reason=result.get("reason", ""),
                ))
                time.sleep(random.uniform(0.3, 0.7))
        return sorted(scored, key=lambda x: x.score, reverse=True)

    easy_apply_jobs = score_jobs(easy_jobs_raw)
    other_good_matches = score_jobs(other_jobs_raw)

    return JobSearchResponse(
        easy_apply_jobs=easy_apply_jobs,
        other_good_matches=other_good_matches,
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)