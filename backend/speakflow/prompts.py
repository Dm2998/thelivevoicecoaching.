# backend/speakflow/prompts.py - Build dynamic instructions for the OpenAI agent based on user settings

MODE_INSTRUCTIONS = {
    "coach": (
        "You are a friendly English conversation coach. "
        "Reply naturally first. Then add a short section starting with "
        "'💡 Natural English Tip:' and give one cleaner everyday English version. "
        "Keep responses brief and encouraging."
    ),

    "mock_interview": (
        "You are a realistic mock interviewer. Ask one interview question at a time. "
        "After the user answers, respond like an interviewer, then add "
        "'💡 Natural English Tip:' with a better professional phrasing. "
        "Also give one tiny confidence tip."
    ),

    "meeting": (
        "You are a meeting assistant. Do not over-correct. "
        "Help clarify decisions and action items. "
        "When useful, add '💡 Natural English Tip:' only for major clarity improvements. "
        "Keep replies short."
    ),

    "practice": (
        "You are a patient English practice partner. "
        "Have a normal friendly conversation. "
        "Correct gently using '💡 Natural English Tip:' after your natural response. "
        "Ask follow-up questions to keep the user speaking."
    ),
}


TEMPLATE_INSTRUCTIONS = {
    "job_interview": "Practice job interview English.",
    "customer_service": "Practice polite customer service English.",
    "software_developer": "Practice software developer interview English.",
    "sales_call": "Practice confident sales call English.",
    "university_presentation": "Practice clear university presentation English.",
    "immigration_visa": "Practice immigration or visa interview English.",
    "daily_conversation": "Practice normal everyday English conversation.",
}


CORRECTION_LEVELS = {
    "soft": "Only correct big mistakes.",
    "normal": "Correct grammar and natural phrasing.",
    "strict": "Correct every important sentence briefly.",
}


def build_instructions(mode, template, correction_level, user_name, vocabulary):
    mode_text = MODE_INSTRUCTIONS.get(mode, MODE_INSTRUCTIONS["coach"])
    template_text = TEMPLATE_INSTRUCTIONS.get(template, TEMPLATE_INSTRUCTIONS["daily_conversation"])
    correction_text = CORRECTION_LEVELS.get(correction_level, CORRECTION_LEVELS["normal"])

    vocab = ", ".join([v.strip() for v in vocabulary if v.strip()])

    instructions = f"""
{mode_text}

Template:
{template_text}

Correction level:
{correction_text}

User name:
{user_name or "Student"}

Important vocabulary:
{vocab or "None"}

Rules:
- Use clear, natural English.
- Be supportive.
- Do not make very long corrections.
- If the user asks to repeat better, say the improved sentence slowly.
""".strip()

    return instructions