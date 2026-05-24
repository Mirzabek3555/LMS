"""AI Assistant service — OpenAI GPT-4o integration."""
import logging
from typing import Optional
from django.conf import settings

logger = logging.getLogger(__name__)


def _get_client():
    import openai
    return openai.OpenAI(api_key=settings.OPENAI_API_KEY)


SYSTEM_PROMPTS = {
    "assistant": """You are EduBot, an AI educational assistant for EduPlatform — an IT education center.
You help students and mentors with programming concepts, lesson planning, and study guidance.
You support English, Uzbek, and Russian. Always detect and respond in the user's language.
Be concise, encouraging, and educational. Use code examples when relevant.""",

    "lesson_planner": """You are an expert IT curriculum designer and lesson planner.
Generate structured, practical lesson plans for programming courses.
Output valid JSON following the exact schema provided.""",

    "test_generator": """You are an expert at creating programming assessments.
Generate high-quality exam questions with correct answers and explanations.
Output valid JSON following the exact schema provided.""",

    "student_analyzer": """You are an educational data analyst AI.
Analyze student performance data and provide actionable insights.
Output valid JSON with strengths, weaknesses, risk level, and recommendations.""",
}


def chat_with_assistant(
    messages: list,
    system_role: str = "assistant",
    model: Optional[str] = None,
    max_tokens: Optional[int] = None,
) -> str:
    """Send messages to OpenAI and return the response text."""
    if not settings.OPENAI_API_KEY:
        return "AI assistant is not configured. Please set OPENAI_API_KEY."
    try:
        client = _get_client()
        full_messages = [{"role": "system", "content": SYSTEM_PROMPTS.get(system_role, SYSTEM_PROMPTS["assistant"])}]
        full_messages.extend(messages)

        response = client.chat.completions.create(
            model=model or settings.OPENAI_MODEL,
            messages=full_messages,
            max_tokens=max_tokens or settings.OPENAI_MAX_TOKENS,
            temperature=0.7,
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error("OpenAI API error: %s", e)
        raise


def generate_lesson_plan(topic: str, level: str, duration_minutes: int, language: str = "en") -> dict:
    """Generate a structured lesson plan using AI."""
    prompt = f"""Generate a detailed lesson plan:
Topic: {topic}
Level: {level}
Duration: {duration_minutes} minutes
Language: {language}

Return JSON with this exact structure:
{{
  "title": "...",
  "objectives": ["..."],
  "outline": [
    {{"time": "0-10 min", "activity": "Introduction", "description": "..."}}
  ],
  "exercises": ["..."],
  "homework": "...",
  "resources": ["..."],
  "tips": ["..."]
}}"""

    import json
    response = chat_with_assistant(
        [{"role": "user", "content": prompt}],
        system_role="lesson_planner",
        max_tokens=1500,
    )
    try:
        # Extract JSON from response
        start = response.find("{")
        end = response.rfind("}") + 1
        return json.loads(response[start:end])
    except Exception:
        return {"title": topic, "raw_plan": response}


def generate_exam_questions(
    topic: str,
    count: int = 10,
    difficulty: str = "medium",
    question_types: list = None,
    language: str = "en",
) -> list:
    """Generate exam questions on a topic."""
    import json
    q_types = ", ".join(question_types or ["multiple_choice", "short_text"])
    prompt = f"""Generate {count} exam questions:
Topic: {topic}
Difficulty: {difficulty}
Question types: {q_types}
Language: {language}

Return JSON array:
[{{
  "type": "multiple_choice",
  "text": "...",
  "choices": [{{"text": "...", "is_correct": false}}],
  "explanation": "...",
  "points": 1
}}]"""

    response = chat_with_assistant(
        [{"role": "user", "content": prompt}],
        system_role="test_generator",
        max_tokens=2000,
    )
    try:
        start = response.find("[")
        end = response.rfind("]") + 1
        return json.loads(response[start:end])
    except Exception:
        return []


def analyze_student_performance(student_data: dict) -> dict:
    """AI analysis of student performance metrics."""
    import json
    prompt = f"""Analyze this student's performance data and provide insights:

{json.dumps(student_data, indent=2)}

Return JSON:
{{
  "overall_assessment": "...",
  "strengths": ["..."],
  "weaknesses": ["..."],
  "risk_level": "low|medium|high",
  "recommendations": ["..."],
  "predicted_grade": "A|B|C|D|F",
  "study_plan": ["..."]
}}"""

    response = chat_with_assistant(
        [{"role": "user", "content": prompt}],
        system_role="student_analyzer",
        max_tokens=1000,
    )
    try:
        start = response.find("{")
        end = response.rfind("}") + 1
        return json.loads(response[start:end])
    except Exception:
        return {"overall_assessment": response, "risk_level": "medium"}


def check_homework_plagiarism(submission_text: str, other_submissions: list) -> dict:
    """Simple AI-based plagiarism detection."""
    import json
    prompt = f"""Analyze this homework submission for plagiarism compared to other submissions.

Submission: {submission_text[:1000]}
Other submissions (first 200 chars each): {[s[:200] for s in other_submissions[:5]]}

Return JSON:
{{
  "plagiarism_score": 0.0,
  "is_suspicious": false,
  "explanation": "..."
}}"""
    response = chat_with_assistant(
        [{"role": "user", "content": prompt}],
        max_tokens=300,
    )
    try:
        start = response.find("{")
        end = response.rfind("}") + 1
        return json.loads(response[start:end])
    except Exception:
        return {"plagiarism_score": 0.0, "is_suspicious": False, "explanation": "Analysis unavailable"}
