# frontend/streamlit_app.py
# HRBuddy – AI Resume Ranking (Streamlit UI)
# ------------------------------------------------------------
# NOTE: For Phase 1 we read candidates from CSV.
# TODO: Replace CSV reads with hrbuddy.db queries once your DB is populated.
# ------------------------------------------------------------

import os
import pandas as pd
import streamlit as st

# Keep your existing AI utilities
from backend.utils.file_reader import read_resume
from backend.ai.gemini_ranker import score_resume  # returns (score, matched_skills)

# ---------- Paths ----------
ROOT = os.path.dirname(os.path.dirname(__file__))  # project root
CSV_PATH = os.path.join(ROOT, "frontend", "data.csv")  # current candidate source
DB_PATH  = os.path.join(ROOT, "hrbuddy.db")           # future use
LOGO_TRY = [
    os.path.join(ROOT, "accl.png"),
    os.path.join(ROOT, "frontend", "accl.png"),
]

ACCENT = "#7B68EE"  # matches your screenshot color

# ---------- Page config ----------
st.set_page_config(
    page_title="HRBuddy – AI Resume Ranking",
    page_icon=LOGO_TRY[0] if os.path.exists(LOGO_TRY[0]) else "💼",
    layout="wide",
)

# ---------- Small style tweaks ----------
st.markdown(
    f"""
    <style>
      .hrb-accent {{ color: {ACCENT}; }}
      .stProgress > div > div > div > div {{ background-color: {ACCENT}; }}
      .candidate-card {{
        background: #FFFFFF;
        border: 1px solid #F0F0F3;
        border-radius: 16px;
        padding: 18px 18px 12px 18px;
        margin-bottom: 14px;
        box-shadow: 0 1px 0 rgba(16,24,40,.04);
      }}
      .badge {{
        display: inline-block;
        padding: 4px 10px;
        border-radius: 999px;
        background: #F4F4FF;
        border: 1px solid #ECECFF;
        color: #3F3BDC;
        margin-right: 6px;
        margin-top: 6px;
        font-size: 12px;
      }}
      .sidebar-logo {{
        display:flex; align-items:center; gap:10px; padding:6px 4px 14px 4px;
      }}
      .stButton>button {{ background:{ACCENT}; color:#fff; border-radius:10px; }}
      .stButton>button:hover {{ filter: brightness(0.95); }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Sidebar ----------
with st.sidebar:
    # Logo
    logo_path = next((p for p in LOGO_TRY if os.path.exists(p)), None)
    cols = st.columns([1, 3])
    with cols[0]:
        if logo_path:
            st.image(logo_path, caption=None, use_container_width=True)
        else:
            st.write(":material/bolt:")
    with cols[1]:
        st.markdown('<div class="sidebar-logo"><span class="hrb-accent"><b>HRBuddy</b></span><br/><span style="font-size:12px;color:#6b7280;">Smart HR Assistant</span></div>', unsafe_allow_html=True)

    page = st.radio(
        "Navigation",
        ["Job Listings", "Dashboard", "HR Chatbot", "Employee Portal", "Settings", "Logout"],
        index=0,
    )

# Early exits for placeholder pages
if page != "Job Listings":
    st.title(page)
    st.info("This section is a placeholder. The **Job Listings** page contains the AI resume ranking experience.")
    st.stop()

# ---------- Header ----------
st.title("AI Resume Ranking")
st.caption("Type a new job requirement or pick one you already posted. Click **Rank Candidates** to see AI-matched results.")

# ---------- Helpers ----------
@st.cache_data(show_spinner=False)
def load_candidates_from_csv(csv_path: str) -> pd.DataFrame:
    """
    Reads candidates from CSV (Phase 1).
    Expected columns: name, email, resume_path, skills (optional: phone, experience, education)
    """
    if not os.path.exists(csv_path):
        return pd.DataFrame(columns=["name", "email", "resume_path", "skills"])
    df = pd.read_csv(csv_path)
    # Normalize minimal columns
    for col in ["name", "email", "resume_path", "skills"]:
        if col not in df.columns:
            df[col] = ""
    return df.fillna("")

@st.cache_data(show_spinner=False)
def load_posted_jobs_from_db(db_path: str):
    """
    Attempts to load posted jobs from SQLite.
    Returns a list of dicts: [{id, title, description}, ...]
    Falls back to an empty list if DB or table not present.
    """
    import sqlite3
    jobs = []
    if not os.path.exists(db_path):
        return jobs
    try:
        con = sqlite3.connect(db_path)
        cur = con.cursor()
        cur.execute("SELECT id, title, description FROM jobs ORDER BY id DESC")
        for jid, title, desc in cur.fetchall():
            jobs.append({"id": jid, "title": title or "", "description": desc or ""})
        con.close()
    except Exception:
        pass
    return jobs

def run_ai_score(resume_text: str, job_description: str):
    """
    Wrapper that calls your Gemini ranker.
    If anything fails, returns a safe default to keep UI responsive.
    """
    try:
        score, matched = score_resume(resume_text, job_description)
        # Ensure types
        score = float(score)
        if isinstance(matched, str):
            matched = [s.strip() for s in matched.split(",") if s.strip()]
        elif matched is None:
            matched = []
        return max(0.0, min(100.0, score)), matched
    except Exception as e:
        # Simulated fallback
        return 50.0, ["(simulated)"]


# ---------- Layout: inputs + button ----------
left, mid, right = st.columns([6, 0.5, 4])

with left:
    job_title = st.text_input("Job Title (optional)", placeholder="e.g., Senior Backend Engineer")

    job_desc = st.text_area(
        "Job Description (optional)",
        height=150,
        placeholder="Paste the responsibilities, required skills, and nice-to-haves…",
    )

    # Load posted jobs list from DB if available
    posted_jobs = load_posted_jobs_from_db(DB_PATH)
    job_pick = st.selectbox(
        "Select from Posted Jobs (optional)",
        options=["— None —"] + [f"{j['id']} – {j['title']}" for j in posted_jobs],
        index=0,
    )

with right:
    st.write("")
    st.write("")
    rank_clicked = st.button("Rank Candidates", use_container_width=True)
    st.caption("You can provide ANY of the three inputs. If multiple are given, the **description** has priority; otherwise job title; otherwise the selected posted job.")

# Decide which description to use (priority: text area > title > posted job)
effective_desc = ""
if job_desc.strip():
    effective_desc = job_desc.strip()
elif job_title.strip():
    effective_desc = f"Role: {job_title.strip()}. Evaluate candidates for best fit."
elif posted_jobs and job_pick != "— None —":
    jid = int(job_pick.split("–")[0].strip())
    match = next((j for j in posted_jobs if j["id"] == jid), None)
    if match:
        effective_desc = match["description"].strip()

# ---------- Results area ----------
st.markdown("---")

# Phase 1: load candidates from CSV
cands_df = load_candidates_from_csv(CSV_PATH)

if rank_clicked:
    if cands_df.empty:
        st.warning("No candidates found in `frontend/data.csv`. Add rows (name, email, resume_path, skills) and try again.")
    elif not effective_desc:
        st.info("Please provide at least one input: **Job Description**, **Job Title**, or **Select from Posted Jobs**.")
    else:
        with st.spinner("Ranking candidates with AI…"):
            results = []
            for _, row in cands_df.iterrows():
                name = row.get("name", "")
                email = row.get("email", "")
                resume_path = row.get("resume_path", "")
                # Read resume text (fallback to skills if missing file)
                try:
                    text = read_resume(resume_path) if resume_path and os.path.exists(resume_path) else str(row.get("skills", ""))
                except Exception:
                    text = str(row.get("skills", ""))
                score, matched_skills = run_ai_score(text, effective_desc)
                results.append({
                    "Name": name,
                    "Email": email,
                    "Resume": resume_path,
                    "Score": score,
                    "MatchedSkills": matched_skills,
                    "SkillsRaw": row.get("skills", ""),
                    "Experience": row.get("experience", ""),
                    "Education": row.get("education", ""),
                })

        # Sort by score DESC and show
        results = sorted(results, key=lambda r: r["Score"], reverse=True)

        st.subheader("Top Ranked Candidates")
        st.caption("AI-ranked candidates based on job match analysis")

        for rank, r in enumerate(results, start=1):
            with st.container():
                st.markdown('<div class="candidate-card">', unsafe_allow_html=True)

                header_cols = st.columns([0.08, 0.72, 0.20])
                with header_cols[0]:
                    st.markdown(f"**{rank}**")
                with header_cols[1]:
                    st.markdown(f"**{r['Name']}**")
                    meta_line = []
                    if r["Email"]:
                        meta_line.append(f"📧 {r['Email']}")
                    if r["Education"]:
                        meta_line.append(f"🎓 {r['Education']}")
                    if r["Experience"]:
                        meta_line.append(f"🧭 {r['Experience']}")
                    if meta_line:
                        st.write(" · ".join(meta_line))
                with header_cols[2]:
                    if r["Resume"] and os.path.exists(r["Resume"]):
                        st.link_button("View Resume", r["Resume"], use_container_width=True)
                    else:
                        st.button("View Resume", use_container_width=True, disabled=True)

                st.write(f"**Match Score:** {round(r['Score'])}%")
                st.progress(int(r["Score"]))

                # badges
                skills = r["MatchedSkills"] if r["MatchedSkills"] else []
                if not skills and r["SkillsRaw"]:
                    # fall back to CSV skills text
                    skills = [s.strip() for s in str(r["SkillsRaw"]).split(",") if s.strip()]
                if skills:
                    st.markdown("**Key Matched Skills:**  " + " ".join([f"<span class='badge'>{s}</span>" for s in skills]), unsafe_allow_html=True)

                st.markdown("</div>", unsafe_allow_html=True)

else:
    st.info("Fill at least one input (Job Description / Job Title / Posted Job) and click **Rank Candidates** to see results.")

# ------------------------ Developer Notes ------------------------
st.markdown("""
---
**Developer note**  
• Phase 1 reads candidates from **`frontend/data.csv`**.  
• **TODO**: switch to `hrbuddy.db` once populated (replace `load_candidates_from_csv` with a DB query).
""")
