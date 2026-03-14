import streamlit as st
import requests
import json

API_URL = "http://localhost:8000"

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="LinkedIn Job Matcher",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Fonts ── */
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:ital,wght@0,400;0,700;1,400&family=Syne:wght@400;600;700;800&display=swap');

/* ── Root palette ── */
:root {
  --bg-deep:     #070b14;
  --bg-card:     #0d1524;
  --bg-card2:    #111d30;
  --border:      #1e2f4a;
  --border-glow: #1e90ff33;
  --cyan:        #00d4ff;
  --cyan-dim:    #00d4ff22;
  --amber:       #f5a623;
  --amber-dim:   #f5a62322;
  --green:       #00e676;
  --green-dim:   #00e67622;
  --red:         #ff4d6d;
  --red-dim:     #ff4d6d22;
  --text-1:      #e8f0fe;
  --text-2:      #8899bb;
  --text-3:      #445577;
  --mono:        'Space Mono', monospace;
  --sans:        'Syne', sans-serif;
}

/* ── Base ── */
html, body, [data-testid="stAppViewContainer"] {
  background: var(--bg-deep) !important;
  color: var(--text-1);
  font-family: var(--sans);
}

[data-testid="stSidebar"] {
  background: #080d18 !important;
  border-right: 1px solid var(--border);
}

[data-testid="stSidebar"] > div {
  padding-top: 1.5rem;
}

/* ── Hide default Streamlit chrome ── */
#MainMenu, footer, header { visibility: hidden; }
[data-testid="stDecoration"] { display: none; }

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: var(--bg-deep); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }

/* ── Headings ── */
h1, h2, h3, h4 { font-family: var(--sans); }

/* ── Inputs ── */
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input {
  background: var(--bg-card2) !important;
  border: 1px solid var(--border) !important;
  border-radius: 8px !important;
  color: var(--text-1) !important;
  font-family: var(--mono) !important;
  font-size: 0.8rem !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stNumberInput"] input:focus {
  border-color: var(--cyan) !important;
  box-shadow: 0 0 0 2px var(--cyan-dim) !important;
}

/* ── File uploader ── */
[data-testid="stFileUploader"] {
  background: var(--bg-card2) !important;
  border: 1px dashed var(--border) !important;
  border-radius: 10px !important;
}
[data-testid="stFileUploader"]:hover {
  border-color: var(--cyan) !important;
}

/* ── Primary button ── */
[data-testid="stButton"] > button[kind="primary"],
[data-testid="stButton"] > button {
  background: linear-gradient(135deg, #0066cc, #00aaff) !important;
  border: none !important;
  border-radius: 8px !important;
  color: #fff !important;
  font-family: var(--sans) !important;
  font-weight: 700 !important;
  font-size: 0.9rem !important;
  letter-spacing: 0.04em !important;
  padding: 0.6rem 1.4rem !important;
  transition: all 0.2s ease !important;
  width: 100% !important;
}
[data-testid="stButton"] > button:hover {
  background: linear-gradient(135deg, #0077ee, #00ccff) !important;
  box-shadow: 0 0 20px #0099ff44 !important;
  transform: translateY(-1px) !important;
}

/* ── Tab bar ── */
[data-testid="stTabs"] [role="tablist"] {
  background: var(--bg-card) !important;
  border: 1px solid var(--border) !important;
  border-radius: 10px !important;
  padding: 4px !important;
  gap: 4px !important;
}
[data-testid="stTabs"] [role="tab"] {
  background: transparent !important;
  border-radius: 8px !important;
  color: var(--text-2) !important;
  font-family: var(--sans) !important;
  font-weight: 600 !important;
  padding: 0.5rem 1.5rem !important;
  border: none !important;
}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {
  background: linear-gradient(135deg, #0066cc22, #00aaff22) !important;
  color: var(--cyan) !important;
  border: 1px solid var(--border-glow) !important;
}

/* ── Spinner ── */
[data-testid="stSpinner"] { color: var(--cyan) !important; }

/* ── Divider ── */
hr { border-color: var(--border) !important; }

/* ── Sidebar labels ── */
.sidebar-section-label {
  font-family: var(--mono);
  font-size: 0.65rem;
  letter-spacing: 0.15em;
  color: var(--text-3);
  text-transform: uppercase;
  margin: 1.2rem 0 0.4rem 0;
}

/* ── Skill tags ── */
.tag {
  display: inline-block;
  border-radius: 5px;
  font-family: var(--mono);
  font-size: 0.7rem;
  padding: 2px 8px;
  margin: 2px 2px;
  font-weight: 700;
  letter-spacing: 0.03em;
}
.tag-green  { background: var(--green-dim);  color: var(--green);  border: 1px solid var(--green)44; }
.tag-red    { background: var(--red-dim);    color: var(--red);    border: 1px solid var(--red)44; }
.tag-cyan   { background: var(--cyan-dim);   color: var(--cyan);   border: 1px solid var(--cyan)44; }
.tag-amber  { background: var(--amber-dim);  color: var(--amber);  border: 1px solid var(--amber)44; }

/* ── Score badge ── */
.score-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 52px; height: 52px;
  border-radius: 50%;
  font-family: var(--mono);
  font-size: 1.05rem;
  font-weight: 700;
  flex-shrink: 0;
}
.score-green  { background: var(--green-dim);  color: var(--green);  border: 2px solid var(--green); box-shadow: 0 0 12px var(--green-dim); }
.score-yellow { background: var(--amber-dim);  color: var(--amber);  border: 2px solid var(--amber); box-shadow: 0 0 12px var(--amber-dim); }

/* ── Job card ── */
.job-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 1.25rem 1.4rem;
  margin-bottom: 1rem;
  transition: border-color 0.2s, box-shadow 0.2s;
  position: relative;
  overflow: hidden;
}
.job-card::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 2px;
  background: linear-gradient(90deg, transparent, var(--cyan), transparent);
  opacity: 0;
  transition: opacity 0.3s;
}
.job-card:hover {
  border-color: var(--border-glow);
  box-shadow: 0 4px 24px #0066ff11;
}
.job-card:hover::before { opacity: 1; }

.job-header {
  display: flex;
  align-items: flex-start;
  gap: 1rem;
  margin-bottom: 0.75rem;
}
.job-title {
  font-family: var(--sans);
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--text-1);
  line-height: 1.2;
  margin: 0 0 0.2rem 0;
}
.job-company {
  font-family: var(--mono);
  font-size: 0.75rem;
  color: var(--cyan);
  margin: 0 0 0.15rem 0;
}
.job-location {
  font-family: var(--mono);
  font-size: 0.7rem;
  color: var(--text-3);
}
.job-reason {
  font-size: 0.8rem;
  color: var(--text-2);
  font-style: italic;
  margin: 0.6rem 0 0.75rem 0;
  padding-left: 0.75rem;
  border-left: 2px solid var(--border);
  line-height: 1.5;
}
.skills-row {
  margin-bottom: 0.4rem;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 2px;
}
.skills-label {
  font-family: var(--mono);
  font-size: 0.6rem;
  color: var(--text-3);
  text-transform: uppercase;
  letter-spacing: 0.1em;
  margin-right: 4px;
  flex-shrink: 0;
}
.apply-btn {
  display: inline-block;
  margin-top: 0.85rem;
  background: linear-gradient(135deg, #0055aa, #0088dd);
  color: #fff !important;
  font-family: var(--sans);
  font-size: 0.78rem;
  font-weight: 700;
  letter-spacing: 0.05em;
  padding: 6px 18px;
  border-radius: 6px;
  text-decoration: none !important;
  transition: all 0.2s;
  border: none;
}
.apply-btn:hover {
  background: linear-gradient(135deg, #0066cc, #00aaff);
  box-shadow: 0 0 14px #0099ff55;
  transform: translateY(-1px);
}

/* ── Hero area ── */
.hero {
  text-align: center;
  padding: 3rem 1rem 2rem 1rem;
}
.hero-eyebrow {
  font-family: var(--mono);
  font-size: 0.7rem;
  letter-spacing: 0.25em;
  color: var(--cyan);
  text-transform: uppercase;
  margin-bottom: 0.75rem;
}
.hero-title {
  font-family: var(--sans);
  font-size: clamp(2.2rem, 5vw, 3.5rem);
  font-weight: 800;
  line-height: 1.05;
  margin: 0 0 0.75rem 0;
  background: linear-gradient(135deg, #e8f0fe 0%, #00d4ff 60%, #f5a623 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
.hero-sub {
  font-size: 0.9rem;
  color: var(--text-2);
  max-width: 480px;
  margin: 0 auto 1.5rem auto;
  line-height: 1.7;
}

/* ── Stat pill ── */
.stat-row {
  display: flex;
  justify-content: center;
  gap: 1rem;
  flex-wrap: wrap;
  margin-top: 1rem;
}
.stat-pill {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 5px 14px;
  font-family: var(--mono);
  font-size: 0.72rem;
  color: var(--text-2);
}
.stat-pill span { color: var(--cyan); font-weight: 700; }

/* ── Profile card in sidebar ── */
.profile-card {
  background: var(--bg-card2);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 1rem;
  margin-top: 0.75rem;
}
.profile-name {
  font-family: var(--sans);
  font-weight: 800;
  font-size: 1rem;
  color: var(--text-1);
  margin: 0 0 0.25rem 0;
}
.profile-exp {
  font-family: var(--mono);
  font-size: 0.72rem;
  color: var(--amber);
  margin-bottom: 0.6rem;
}

/* ── Empty state ── */
.empty-state {
  text-align: center;
  padding: 4rem 2rem;
  color: var(--text-3);
}
.empty-icon { font-size: 2.5rem; margin-bottom: 0.75rem; }
.empty-text { font-family: var(--mono); font-size: 0.8rem; line-height: 1.7; }

/* ── Sidebar logo ── */
.sidebar-logo {
  font-family: var(--sans);
  font-weight: 800;
  font-size: 1.15rem;
  color: var(--text-1);
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 0 1rem 0;
  border-bottom: 1px solid var(--border);
  margin-bottom: 0.5rem;
}
.sidebar-logo .dot { color: var(--cyan); }

/* ── Count badge ── */
.count-badge {
  display: inline-block;
  background: var(--cyan-dim);
  color: var(--cyan);
  border: 1px solid var(--cyan)33;
  border-radius: 999px;
  font-family: var(--mono);
  font-size: 0.65rem;
  padding: 1px 8px;
  margin-left: 6px;
  vertical-align: middle;
}

/* ── Section header ── */
.section-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 1.25rem;
}
.section-header-title {
  font-family: var(--sans);
  font-weight: 700;
  font-size: 1rem;
  color: var(--text-2);
  letter-spacing: 0.02em;
}
</style>
""", unsafe_allow_html=True)


# ── Helpers ────────────────────────────────────────────────────────────────────

def score_class(score: int) -> str:
    return "score-green" if score >= 85 else "score-yellow"


def tags_html(skills: list, cls: str) -> str:
    return " ".join(f'<span class="tag {cls}">{s}</span>' for s in skills)


def render_job_card(job: dict):
    sc = job["score"]
    badge_cls = score_class(sc)
    matched = tags_html(job.get("matched_skills", [])[:8], "tag-green")
    missing = tags_html(job.get("missing_skills", [])[:6], "tag-red")
    reason = job.get("reason", "")
    location = job.get("location", "")
    url = job.get("job_url", "#")

    st.markdown(f"""
<div class="job-card">
  <div class="job-header">
    <div class="score-badge {badge_cls}">{sc}</div>
    <div style="flex:1; min-width:0;">
      <p class="job-title">{job['title']}</p>
      <p class="job-company">🏢 {job['company']}</p>
      <p class="job-location">📍 {location}</p>
    </div>
  </div>
  <p class="job-reason">"{reason}"</p>
  <div class="skills-row">
    <span class="skills-label">Matched</span>
    {matched if matched else '<span style="color:var(--text-3);font-size:0.72rem;font-family:var(--mono)">—</span>'}
  </div>
  <div class="skills-row">
    <span class="skills-label">Missing</span>
    {missing if missing else '<span style="color:var(--text-3);font-size:0.72rem;font-family:var(--mono)">none</span>'}
  </div>
  <a href="{url}" target="_blank" class="apply-btn">View Job →</a>
</div>
""", unsafe_allow_html=True)


def render_profile_sidebar(profile: dict):
    name = profile.get("name", "Unknown")
    yoe = profile.get("years_of_experience", 0)
    skills = profile.get("skills", [])
    education = profile.get("education", [])

    st.markdown(f"""
<div class="profile-card">
  <p class="profile-name">👤 {name}</p>
  <p class="profile-exp">⏱ {yoe} yrs experience</p>
  <div style="margin-bottom:0.5rem;">
    {''.join(f'<span class="tag tag-cyan">{s}</span>' for s in skills[:15])}
    {'<span class="tag tag-amber">+more</span>' if len(skills) > 15 else ''}
  </div>
  {'<p style="font-family:var(--mono);font-size:0.65rem;color:var(--text-3);margin-top:0.5rem;">' + ' · '.join(education[:2]) + '</p>' if education else ''}
</div>
""", unsafe_allow_html=True)


# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
<div class="sidebar-logo">
  <span>⚡</span>
  <span>Job<span class="dot">Matcher</span></span>
</div>
""", unsafe_allow_html=True)

    st.markdown('<p class="sidebar-section-label">01 · Resume</p>', unsafe_allow_html=True)
    uploaded_file = st.file_uploader("Upload your PDF resume", type=["pdf"], label_visibility="collapsed")

    # Parse resume on upload
    if uploaded_file is not None:
        if "profile" not in st.session_state or st.session_state.get("last_file") != uploaded_file.name:
            with st.spinner("Parsing resume…"):
                try:
                    res = requests.post(
                        f"{API_URL}/parse-resume",
                        files={"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")},
                        timeout=60,
                    )
                    if res.status_code == 200:
                        st.session_state["profile"] = res.json()
                        st.session_state["last_file"] = uploaded_file.name
                    else:
                        st.error(f"Parse error: {res.text[:200]}")
                except Exception as e:
                    st.error(f"Could not reach backend: {e}")

    if "profile" in st.session_state:
        render_profile_sidebar(st.session_state["profile"])

    st.markdown('<p class="sidebar-section-label">02 · Search</p>', unsafe_allow_html=True)
    job_title = st.text_input("Job title", value="Python Developer", label_visibility="collapsed",
                              placeholder="Job title (e.g. Python Developer)")
    location = st.text_input("Location", value="Bengaluru, Karnataka, India", label_visibility="collapsed",
                             placeholder="Location")
    max_results = st.number_input("Max results", min_value=5, max_value=50, value=20, step=5,
                                  label_visibility="collapsed")

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)
    find_clicked = st.button("⚡  Find Matching Jobs", use_container_width=True)

    st.markdown("""
<div style="margin-top:2rem; padding-top:1rem; border-top:1px solid var(--border);">
  <p style="font-family:var(--mono);font-size:0.62rem;color:var(--text-3);line-height:1.8;">
    Scrapes LinkedIn public pages<br>
    AI-scored via Groq LLaMA 3.3 70B<br>
    Filters to ≥70 match score only
  </p>
</div>
""", unsafe_allow_html=True)


# ── Main content ───────────────────────────────────────────────────────────────

if "results" not in st.session_state:
    # Hero / landing state
    st.markdown("""
<div class="hero">
  <p class="hero-eyebrow">AI-Powered · Real-time · LinkedIn</p>
  <h1 class="hero-title">Find jobs that<br>actually match you.</h1>
  <p class="hero-sub">
    Upload your resume. We extract your profile with AI,
    scrape LinkedIn, and score every job against your skills —
    so you only see the ones worth applying to.
  </p>
  <div class="stat-row">
    <span class="stat-pill"><span>LLaMA 3.3 70B</span> scoring engine</span>
    <span class="stat-pill"><span>≥70</span> match threshold</span>
    <span class="stat-pill"><span>⚡</span> Easy Apply filter</span>
  </div>
</div>
""", unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    cards = [
        ("📄", "Upload Resume", "Drop your PDF and we extract your skills, experience, and education automatically."),
        ("🔍", "AI Job Matching", "Every job is scored 1–100 against your profile. You see matched & missing skills."),
        ("⚡", "Easy Apply First", "Jobs are split into Easy Apply and all other good matches — so you can move fast."),
    ]
    for col, (icon, title, desc) in zip([col1, col2, col3], cards):
        with col:
            st.markdown(f"""
<div style="background:var(--bg-card);border:1px solid var(--border);border-radius:14px;padding:1.5rem;text-align:center;height:100%;">
  <div style="font-size:2rem;margin-bottom:0.75rem;">{icon}</div>
  <p style="font-family:var(--sans);font-weight:700;font-size:0.95rem;color:var(--text-1);margin-bottom:0.5rem;">{title}</p>
  <p style="font-size:0.78rem;color:var(--text-2);line-height:1.7;">{desc}</p>
</div>
""", unsafe_allow_html=True)

else:
    # Results view
    easy = st.session_state["results"].get("easy_apply_jobs", [])
    other = st.session_state["results"].get("other_good_matches", [])

    # Summary bar
    total = len(easy) + len(other)
    avg_score = (
        round(sum(j["score"] for j in easy + other) / total)
        if total else 0
    )
    st.markdown(f"""
<div style="display:flex;align-items:center;gap:1rem;flex-wrap:wrap;
            background:var(--bg-card);border:1px solid var(--border);border-radius:12px;
            padding:0.9rem 1.2rem;margin-bottom:1.5rem;">
  <span style="font-family:var(--sans);font-weight:700;font-size:0.95rem;color:var(--text-1);">
    Results for <span style="color:var(--cyan);">{st.session_state.get('search_title','')}</span>
    &nbsp;·&nbsp; <span style="color:var(--text-2);font-weight:400;">{st.session_state.get('search_location','')}</span>
  </span>
  <span style="margin-left:auto;display:flex;gap:0.6rem;flex-wrap:wrap;">
    <span class="stat-pill"><span>{total}</span> matches found</span>
    <span class="stat-pill">avg score <span>{avg_score}</span></span>
    <span class="stat-pill"><span>{len(easy)}</span> easy apply</span>
  </span>
</div>
""", unsafe_allow_html=True)

    tab1, tab2 = st.tabs([f"⚡ Easy Apply  ({len(easy)})", f"🔍 All Good Matches  ({len(other)})"])

    with tab1:
        if easy:
            for job in easy:
                render_job_card(job)
        else:
            st.markdown("""
<div class="empty-state">
  <div class="empty-icon">⚡</div>
  <div class="empty-text">No Easy Apply jobs above 70% match found.<br>Try a broader job title or different location.</div>
</div>
""", unsafe_allow_html=True)

    with tab2:
        if other:
            for job in other:
                render_job_card(job)
        else:
            st.markdown("""
<div class="empty-state">
  <div class="empty-icon">🔍</div>
  <div class="empty-text">No additional matches found above 70%.<br>Check the Easy Apply tab.</div>
</div>
""", unsafe_allow_html=True)

# ── Trigger search ─────────────────────────────────────────────────────────────
if find_clicked:
    if "profile" not in st.session_state:
        st.error("⚠️ Please upload your resume first.")
    else:
        payload = {
            "profile": st.session_state["profile"],
            "job_title": job_title,
            "location": location,
            "max_results": int(max_results),
        }
        with st.spinner("🔍 Searching LinkedIn and scoring jobs with AI… this may take 30–90 seconds."):
            try:
                res = requests.post(
                    f"{API_URL}/find-jobs",
                    json=payload,
                    timeout=180,
                )
                if res.status_code == 200:
                    st.session_state["results"] = res.json()
                    st.session_state["search_title"] = job_title
                    st.session_state["search_location"] = location
                    st.rerun()
                else:
                    st.error(f"API error {res.status_code}: {res.text[:300]}")
            except requests.exceptions.ConnectionError:
                st.error("❌ Cannot connect to backend. Make sure the FastAPI server is running on localhost:8000.")
            except requests.exceptions.Timeout:
                st.error("⏱ Request timed out. LinkedIn scraping can be slow — try again or reduce max results.")
            except Exception as e:
                st.error(f"Unexpected error: {e}")