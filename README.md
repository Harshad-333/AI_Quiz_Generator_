# Q.1. AI-Powered Educational Quiz Generator (25 Marks)

Full-stack Educational Quiz Generator built with **Python (FastAPI)**, **Google Gen AI SDK (`google-genai` with Pydantic Structured Outputs)**, and **React**.

## Assignment Rubric Checklist
- **a) Input Handling**: Accepts either a text topic or an uploaded study material file (`.pdf`, `.txt`, `.md`).
- **b) MCQ Generation**: Generates at least 5 multiple-choice questions (configurable 5–15) with 4 distinct options each (`A`, `B`, `C`, `D`).
- **c) Answer Key & Explanations**: Identifies the exact correct answer and provides a concise explanation for every question.
- **d) Interactive Quiz Interface**: Students select answers via radio cards, submit their responses, and inspect per-question correctness.
- **e) Final Score & Performance Feedback**: Calculates exact score, percentage, grade tier, and personalized study feedback.

---

## Project Structure
```text
ai-quiz-generator/
├── backend/
│   ├── main.py              # FastAPI endpoints (/api/health, /api/generate-quiz, /api/evaluate)
│   ├── quiz_engine.py       # PDF/TXT parser, Gemini structured JSON quiz generator, deterministic fallback & scorer
│   ├── requirements.txt     # Python dependencies
│   ├── .env.example         # Environment variable template
│   └── .env                 # Local configuration
├── frontend/
│   ├── index.html           # Entry HTML
│   ├── package.json         # React & Vite dependencies
│   ├── vite.config.js       # Vite proxy to FastAPI backend
│   └── src/
│       ├── main.jsx         # React mount
│       ├── App.jsx          # Complete 3-stage Quiz UI (Setup -> Attempt -> Scorecard & Feedback)
│       └── styles.css       # Clean academic UI styling
├── sample_docs/
│   └── operating_systems_notes.txt # Sample study material for instant upload testing
└── README.md
```

---

## Quick Start Guide

### 1. Backend Setup (FastAPI + Gemini)
```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
```
Set your API key in `backend/.env`:
```env
GEMINI_API_KEY=your_actual_gemini_api_key_here
```
Run the backend server:
```bash
uvicorn main:app --reload --port 8000
```

### 2. Frontend Setup (React + Vite)
Open a second terminal:
```bash
cd frontend
npm install
npm run dev
```
Open **http://localhost:5173** in your browser.
