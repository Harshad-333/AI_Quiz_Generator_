import os
import re
from pathlib import Path
from typing import Dict, List, Literal, Optional

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from pypdf import PdfReader

load_dotenv()

GENERATION_MODEL = os.getenv("GENERATION_MODEL", "gemini-2.5-flash")


class MCQItem(BaseModel):
    id: int = Field(description="1-based sequential question number")
    question: str = Field(description="Clear multiple-choice question stem")
    options: List[str] = Field(
        min_length=4,
        max_length=4,
        description="Exactly four distinct answer choices",
    )
    correct_index: int = Field(
        ge=0,
        le=3,
        description="0-based index (0 to 3) of the correct option in the options list",
    )
    explanation: str = Field(
        description="Brief, clear explanation of why the correct option is right"
    )


class GeneratedQuiz(BaseModel):
    quiz_title: str = Field(description="Concise title for the generated quiz")
    source_summary: str = Field(description="One-sentence summary of the covered material")
    questions: List[MCQItem] = Field(
        min_length=5,
        description="List of at least 5 multiple-choice questions",
    )


class QuizEngine:
    def _get_client(self) -> genai.Client:
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key or api_key == "your_gemini_api_key_here":
            raise ValueError("GEMINI_API_KEY is not configured in backend/.env")
        return genai.Client(api_key=api_key)

    @staticmethod
    def extract_text_from_file(file_path: Path, filename: str) -> str:
        ext = Path(filename).suffix.lower()
        if ext == ".pdf":
            reader = PdfReader(str(file_path))
            pages = [page.extract_text() or "" for page in reader.pages]
            text = "\n".join(pages)
        elif ext in {".txt", ".md"}:
            text = file_path.read_text(encoding="utf-8", errors="ignore")
        else:
            raise ValueError("Unsupported file format. Please upload a .pdf, .txt, or .md file.")

        cleaned = re.sub(r"\s+", " ", text).strip()
        if not cleaned:
            raise ValueError("No readable text could be extracted from the uploaded file.")
        return cleaned[:15000]  # Keep within clean prompt context window

    def generate_quiz(
        self,
        topic: Optional[str] = None,
        study_text: Optional[str] = None,
        num_questions: int = 5,
        difficulty: Literal["Easy", "Medium", "Hard"] = "Medium",
    ) -> Dict:
        num_questions = max(5, min(15, num_questions))

        if study_text and study_text.strip():
            context_block = f"Study Material Content:\n{study_text.strip()}"
            subject_label = topic.strip() if topic and topic.strip() else "Uploaded Study Material"
        elif topic and topic.strip():
            context_block = f"Topic: {topic.strip()}"
            subject_label = topic.strip()
        else:
            raise ValueError("Please provide either a topic or upload study material.")

        prompt = (
            f"Generate an educational multiple-choice quiz with exactly {num_questions} questions "
            f"at '{difficulty}' difficulty based on the following input.\n\n"
            f"{context_block}\n\n"
            "Rules:\n"
            "1. Generate at least 5 distinct multiple-choice questions.\n"
            "2. Each question must have exactly 4 plausible options.\n"
            "3. Set 'correct_index' accurately (0 for first option, 1 for second, 2 for third, 3 for fourth).\n"
            "4. Provide a brief, educational explanation for every question."
        )

        try:
            client = self._get_client()
            response = client.models.generate_content(
                model=GENERATION_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=(
                        "You are an expert academic assessment creator. "
                        "Produce accurate, unambiguous multiple-choice questions strictly adhering to the JSON schema."
                    ),
                    response_mime_type="application/json",
                    response_schema=GeneratedQuiz,
                    temperature=0.3,
                ),
            )
            quiz_obj: GeneratedQuiz = response.parsed
            data = quiz_obj.model_dump()
            # Ensure sequential IDs
            for idx, q in enumerate(data["questions"], start=1):
                q["id"] = idx
            data["mode"] = "gemini_ai"
            return data

        except Exception as exc:
            # Built-in offline fallback so the app still demonstrates full workflow even if API key is missing/invalid
            return self._fallback_quiz(subject_label, num_questions, str(exc))

    @staticmethod
    def _fallback_quiz(subject: str, num_questions: int, reason: str) -> Dict:
        base_questions = [
            {
                "id": 1,
                "question": f"What is the primary objective of studying {subject}?",
                "options": [
                    "Understanding core principles and practical problem-solving techniques",
                    "Memorizing unrelated historical trivia",
                    "Avoiding structured analytical methods",
                    "Eliminating system testing and verification",
                ],
                "correct_index": 0,
                "explanation": f"Studying {subject} focuses on mastering foundational concepts and applying them systematically.",
            },
            {
                "id": 2,
                "question": f"Which practice improves reliability when implementing concepts from {subject}?",
                "options": [
                    "Skipping input validation",
                    "Modular design, testing, and clear documentation",
                    "Hardcoding all configuration values",
                    "Ignoring edge cases during evaluation",
                ],
                "correct_index": 1,
                "explanation": "Modular design, thorough testing, and clear documentation ensure maintainability and accuracy.",
            },
            {
                "id": 3,
                "question": f"How is performance typically evaluated in {subject}?",
                "options": [
                    "By visual appearance alone",
                    "Using measurable accuracy, efficiency, and correctness metrics",
                    "Without comparing against expected outputs",
                    "By disabling error handling",
                ],
                "correct_index": 1,
                "explanation": "Objective evaluation relies on measurable correctness and efficiency benchmarks.",
            },
            {
                "id": 4,
                "question": f"What should happen when invalid input is supplied in a system related to {subject}?",
                "options": [
                    "The application should crash silently",
                    "It should validate input and return a clear error message",
                    "It should corrupt stored records",
                    "It should bypass all checks",
                ],
                "correct_index": 1,
                "explanation": "Graceful input validation prevents runtime failures and guides the user.",
            },
            {
                "id": 5,
                "question": f"Why are explanations included alongside answers in {subject} assessments?",
                "options": [
                    "To increase page count unnecessarily",
                    "To reinforce conceptual understanding and clarify misconceptions",
                    "To hide the correct option",
                    "To replace the question stem",
                ],
                "correct_index": 1,
                "explanation": "Explanations help learners understand why an answer is right and strengthen retention.",
            },
        ]
        return {
            "quiz_title": f"Practice Quiz: {subject}",
            "source_summary": f"Generated in offline fallback mode ({reason}). Add a valid GEMINI_API_KEY in backend/.env for live AI questions.",
            "questions": base_questions[: max(5, len(base_questions))],
            "mode": "fallback_offline",
        }

    @staticmethod
    def evaluate_submission(questions: List[Dict], user_answers: Dict[int, int]) -> Dict:
        total = len(questions)
        correct_count = 0
        breakdown = []

        for q in questions:
            qid = int(q["id"])
            correct_idx = int(q["correct_index"])
            selected_idx = user_answers.get(qid, None)
            is_correct = selected_idx is not None and int(selected_idx) == correct_idx
            if is_correct:
                correct_count += 1

            breakdown.append(
                {
                    "id": qid,
                    "question": q["question"],
                    "options": q["options"],
                    "selected_index": selected_idx,
                    "correct_index": correct_idx,
                    "is_correct": is_correct,
                    "explanation": q["explanation"],
                }
            )

        percentage = round((correct_count / total) * 100, 1) if total > 0 else 0.0

        if percentage >= 85:
            grade = "Excellent (A+)"
            feedback = (
                "Outstanding performance! You demonstrated strong mastery of the core concepts. "
                "Challenge yourself next with Hard difficulty or deeper application problems."
            )
        elif percentage >= 70:
            grade = "Good (A)"
            feedback = (
                "Solid understanding of the material! Review the explanations for the questions you missed "
                "to turn minor gaps into complete mastery."
            )
        elif percentage >= 50:
            grade = "Satisfactory (B)"
            feedback = (
                "You have a foundational grasp of the topic, but several key details need revision. "
                "Re-read the study material and retake the quiz to boost your score."
            )
        else:
            grade = "Needs Improvement (C)"
            feedback = (
                "Keep practicing! Carefully review the study notes and every explanation below, "
                "then generate a fresh quiz to reinforce the fundamentals."
            )

        return {
            "score": correct_count,
            "total": total,
            "percentage": percentage,
            "grade": grade,
            "feedback": feedback,
            "results": breakdown,
        }
