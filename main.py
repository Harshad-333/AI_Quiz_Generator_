import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from quiz_engine import QuizEngine

app = FastAPI(
    title="AI-Powered Educational Quiz Generator API",
    description="Generates MCQs from topics or study materials and evaluates student answers.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = QuizEngine()


class EvaluateRequest(BaseModel):
    questions: List[Dict[str, Any]] = Field(..., min_length=1)
    answers: Dict[int, int] = Field(default_factory=dict)


@app.get("/api/health")
def health_check() -> Dict[str, Any]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    configured = bool(api_key and api_key != "your_gemini_api_key_here")
    return {
        "status": "ok",
        "gemini_api_configured": configured,
    }


@app.post("/api/generate-quiz")
async def generate_quiz(
    topic: Optional[str] = Form(default=None),
    num_questions: int = Form(default=5),
    difficulty: Literal["Easy", "Medium", "Hard"] = Form(default="Medium"),
    file: Optional[UploadFile] = File(default=None),
) -> Dict[str, Any]:
    extracted_text: Optional[str] = None
    tmp_path: Optional[Path] = None

    try:
        if file and file.filename:
            suffix = Path(file.filename).suffix.lower()
            content = await file.read()
            if content:
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                    tmp.write(content)
                    tmp_path = Path(tmp.name)
                extracted_text = engine.extract_text_from_file(tmp_path, file.filename)

        return engine.generate_quiz(
            topic=topic,
            study_text=extracted_text,
            num_questions=num_questions,
            difficulty=difficulty,
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Quiz generation error: {exc}")
    finally:
        if tmp_path and tmp_path.exists():
            tmp_path.unlink()


@app.post("/api/evaluate")
def evaluate_quiz(payload: EvaluateRequest) -> Dict[str, Any]:
    try:
        return engine.evaluate_submission(
            questions=payload.questions,
            user_answers=payload.answers,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Evaluation error: {exc}")
