import React, { useEffect, useState } from 'react';

const OPTION_LABELS = ['A', 'B', 'C', 'D'];

export default function App() {
  const [health, setHealth] = useState(null);

  // Step 1: Input state
  const [topic, setTopic] = useState('');
  const [file, setFile] = useState(null);
  const [numQuestions, setNumQuestions] = useState(5);
  const [difficulty, setDifficulty] = useState('Medium');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Step 2: Quiz state
  const [quiz, setQuiz] = useState(null);
  const [selectedAnswers, setSelectedAnswers] = useState({});

  // Step 3: Evaluation state
  const [evaluation, setEvaluation] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    fetch('/api/health')
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => setHealth(data))
      .catch(() => setHealth(null));
  }, []);

  const handleGenerateQuiz = async (e) => {
    e.preventDefault();
    if (!topic.trim() && !file) {
      setError('Please enter a topic or upload a study material file (.pdf, .txt, .md).');
      return;
    }

    setLoading(true);
    setError('');
    setQuiz(null);
    setEvaluation(null);
    setSelectedAnswers({});

    const formData = new FormData();
    if (topic.trim()) formData.append('topic', topic.trim());
    formData.append('num_questions', String(numQuestions));
    formData.append('difficulty', difficulty);
    if (file) formData.append('file', file);

    try {
      const res = await fetch('/api/generate-quiz', {
        method: 'POST',
        body: formData,
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || 'Failed to generate quiz.');
      }
      setQuiz(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSelectOption = (questionId, optionIndex) => {
    if (evaluation) return; // Lock choices after submission
    setSelectedAnswers((prev) => ({
      ...prev,
      [questionId]: optionIndex,
    }));
  };

  const handleSubmitQuiz = async () => {
    if (!quiz) return;
    setSubmitting(true);
    setError('');

    try {
      const res = await fetch('/api/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          questions: quiz.questions,
          answers: selectedAnswers,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || 'Failed to evaluate answers.');
      }
      setEvaluation(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleReset = () => {
    setQuiz(null);
    setEvaluation(null);
    setSelectedAnswers({});
    setError('');
  };

  const answeredCount = Object.keys(selectedAnswers).length;
  const totalQuestions = quiz?.questions?.length || 0;

  return (
    <div className="container">
      <header className="header">
        <div>
          <span className="tag">Q.1 · Generative AI Practical Application</span>
          <h1>AI-Powered Educational Quiz Generator</h1>
        </div>
        <div className="status-group">
          <span className={`badge ${health?.status === 'ok' ? 'ok' : 'warn'}`}>
            Backend: {health?.status === 'ok' ? 'Connected' : 'Offline'}
          </span>
          <span className={`badge ${health?.gemini_api_configured ? 'ok' : 'warn'}`}>
            Gemini API: {health?.gemini_api_configured ? 'Ready' : 'Fallback Mode'}
          </span>
        </div>
      </header>

      {error && <div className="alert error">{error}</div>}

      {/* Task (a): Input Topic or Study Material */}
      {!quiz && (
        <section className="card">
          <h2>1. Configure Quiz Input</h2>
          <p className="subtitle">
            Enter any academic topic or upload lecture notes / study material (.pdf, .txt, .md) to generate at least 5 MCQs.
          </p>

          <form onSubmit={handleGenerateQuiz} className="form-grid">
            <div className="field full">
              <label htmlFor="topic">Study Topic (or Quiz Title)</label>
              <input
                id="topic"
                type="text"
                placeholder="e.g., Operating System Deadlocks, Python OOP, Database Normalization..."
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
              />
            </div>

            <div className="field full">
              <label htmlFor="study-file">Upload Study Material (Optional if Topic is entered)</label>
              <input
                id="study-file"
                type="file"
                accept=".pdf,.txt,.md"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
              {file && <small className="file-note">Selected file: {file.name}</small>}
            </div>

            <div className="field">
              <label htmlFor="num-q">Number of Questions (Min 5)</label>
              <input
                id="num-q"
                type="number"
                min={5}
                max={15}
                value={numQuestions}
                onChange={(e) => setNumQuestions(Number(e.target.value))}
              />
            </div>

            <div className="field">
              <label htmlFor="difficulty">Difficulty Level</label>
              <select
                id="difficulty"
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
              >
                <option value="Easy">Easy</option>
                <option value="Medium">Medium</option>
                <option value="Hard">Hard</option>
              </select>
            </div>

            <div className="full">
              <button type="submit" className="btn-primary" disabled={loading}>
                {loading ? 'Generating Questions with AI...' : 'Generate Quiz'}
              </button>
            </div>
          </form>
        </section>
      )}

      {/* Tasks (b), (c), (d), (e): Quiz Attempt, Evaluation, Score & Feedback */}
      {quiz && (
        <section className="quiz-workspace">
          <div className="card quiz-banner">
            <div>
              <h2>{quiz.quiz_title}</h2>
              <p className="subtitle">{quiz.source_summary}</p>
            </div>
            <button type="button" className="btn-secondary" onClick={handleReset}>
              + New Quiz
            </button>
          </div>

          {/* Task (e): Final Score & Performance Feedback */}
          {evaluation && (
            <div className="card score-card">
              <div className="score-header">
                <div>
                  <span className="tag">Performance Report</span>
                  <h3>
                    Final Score: {evaluation.score} / {evaluation.total} ({evaluation.percentage}%)
                  </h3>
                </div>
                <span className="grade-pill">{evaluation.grade}</span>
              </div>
              <p className="feedback-text">{evaluation.feedback}</p>
            </div>
          )}

          {/* Task (b) & (d): Multiple Choice Questions */}
          <div className="questions-list">
            {quiz.questions.map((q) => {
              const evalItem = evaluation?.results?.find((r) => r.id === q.id);
              const selectedIdx = selectedAnswers[q.id];

              return (
                <div key={q.id} className="card question-card">
                  <div className="q-header">
                    <span className="q-num">Question {q.id} of {totalQuestions}</span>
                    {evalItem && (
                      <span className={`badge ${evalItem.is_correct ? 'ok' : 'err'}`}>
                        {evalItem.is_correct ? 'Correct' : 'Incorrect'}
                      </span>
                    )}
                  </div>

                  <p className="q-text">{q.question}</p>

                  <div className="options-grid">
                    {q.options.map((opt, idx) => {
                      let stateClass = '';
                      if (evaluation) {
                        if (idx === q.correct_index) stateClass = 'correct';
                        else if (idx === selectedIdx && idx !== q.correct_index) stateClass = 'wrong';
                      } else if (selectedIdx === idx) {
                        stateClass = 'selected';
                      }

                      return (
                        <button
                          key={idx}
                          type="button"
                          className={`option-btn ${stateClass}`}
                          onClick={() => handleSelectOption(q.id, idx)}
                          disabled={Boolean(evaluation)}
                        >
                          <span className="opt-letter">{OPTION_LABELS[idx]}</span>
                          <span>{opt}</span>
                        </button>
                      );
                    })}
                  </div>

                  {/* Task (c): Correct Answer & Brief Explanation */}
                  {evaluation && (
                    <div className="explanation-box">
                      <strong>
                        Correct Answer: {OPTION_LABELS[q.correct_index]}. {q.options[q.correct_index]}
                      </strong>
                      <p>{q.explanation}</p>
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {!evaluation && (
            <div className="submit-bar">
              <span>
                Answered: <strong>{answeredCount}</strong> / {totalQuestions}
              </span>
              <button
                type="button"
                className="btn-primary"
                onClick={handleSubmitQuiz}
                disabled={submitting || answeredCount < totalQuestions}
              >
                {submitting
                  ? 'Evaluating...'
                  : answeredCount < totalQuestions
                  ? `Answer All ${totalQuestions} Questions to Submit`
                  : 'Submit & View Score'}
              </button>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
