import google.generativeai as genai

# 🔑 Configure Gemini API key
genai.configure(api_key="AIzaSyA-KFwfw6xY6_mOOFbXt5e7LWy6jGdH-Z4")


def score_resume(resume_text, job_description):
    """
    Rates how well a candidate's resume matches a job description (0–100).

    ✅ Tries Gemini-1.5-Flash first
    ⚙️ Falls back automatically to Chat-Bison for older SDKs
    🧠 Handles bad responses safely
    """
    prompt = f"""
    You are an expert HR evaluator.
    Evaluate how well this resume matches the job description on a scale of 0 to 100.
    Return ONLY the number (no words).

    Job Description:
    {job_description}

    Resume:
    {resume_text}
    """

    try:
        # --- Try Gemini 1.5 Flash first ---
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(prompt)
        score_text = response.text.strip()
        print("✅ Using Gemini 1.5 Flash")

    except Exception as e:
        # --- Fallback for older SDKs (Bison models) ---
        print("⚠️ Gemini 1.5 Flash not available, falling back to Chat-Bison:", e)
        try:
            model = genai.GenerativeModel("models/chat-bison-001")
            response = model.generate_content(prompt)
            score_text = response.text.strip()
            print("✅ Using Chat-Bison fallback")
        except Exception as e2:
            print("❌ Gemini/Bison request failed:", e2)
            return 0.0

    # --- Safely convert the model's text to a number ---
    try:
        score = float(score_text)
        # Clamp weird values
        if score < 0:
            score = 0.0
        elif score > 100:
            score = 100.0
        return score
    except ValueError:
        print("⚠️ Could not parse numeric score from response:", score_text)
        return 0.0
