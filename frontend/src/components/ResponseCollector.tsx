import { useEffect, useState } from "react";
import { ArrowLeft, CheckCircle2, Lock, Send } from "lucide-react";
import { ApiError, api } from "../api";
import type { RoleType, SurveyDetail } from "../types";
import { validateSurveyResponse } from "../validation";

interface ResponseCollectorProps {
  role: RoleType;
  surveyId: string;
  onBack: () => void;
  onSubmitted: () => void;
}

export function ResponseCollector({
  role,
  surveyId,
  onBack,
  onSubmitted,
}: ResponseCollectorProps) {
  const [survey, setSurvey] = useState<SurveyDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [alias, setAlias] = useState("");
  const [answers, setAnswers] = useState<Record<string, string | number | string[] | null>>({});
  const [aliasError, setAliasError] = useState<string | undefined>();
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [submittedId, setSubmittedId] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setLoadError(null);
    setSubmittedId(null);

    api
      .getSurvey(role, surveyId)
      .then((data) => {
        if (!active) return;
        setSurvey(data);
        const initial: Record<string, string | number | string[] | null> = {};
        for (const q of data.questions) {
          initial[q.id] = q.question_type === "multiple_choice" ? [] : q.question_type === "rating" ? null : "";
        }
        setAnswers(initial);
      })
      .catch((err) => {
        if (!active) return;
        setLoadError(err instanceof Error ? err.message : "Failed to load survey.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [role, surveyId]);

  const toggleMultiOption = (questionId: string, option: string) => {
    setAnswers((prev) => {
      const current = Array.isArray(prev[questionId]) ? (prev[questionId] as string[]) : [];
      const next = current.includes(option)
        ? current.filter((item) => item !== option)
        : [...current, option];
      return { ...prev, [questionId]: next };
    });
  };

  const resetFormForAnother = () => {
    if (!survey) return;
    const initial: Record<string, string | number | string[] | null> = {};
    for (const q of survey.questions) {
      initial[q.id] = q.question_type === "multiple_choice" ? [] : q.question_type === "rating" ? null : "";
    }
    setAnswers(initial);
    setAlias("");
    setAliasError(undefined);
    setFieldErrors({});
    setSubmitError(null);
    setSubmittedId(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!survey) return;

    setSubmitError(null);
    const check = validateSurveyResponse(alias, survey.questions, answers);
    setAliasError(check.aliasError);
    setFieldErrors(check.fieldErrors);
    if (!check.valid) return;

    setSubmitting(true);
    try {
      const result = await api.submitResponse(role, survey.id, {
        respondent_alias: alias.trim() || "anonymous",
        answers: survey.questions.map((q) => ({
          question_id: q.id,
          value: answers[q.id] ?? null,
        })),
      });
      setSubmittedId(result.id);
      onSubmitted();
    } catch (err) {
      if (err instanceof ApiError) {
        setSubmitError(err.message);
        if (err.fieldErrors) {
          setFieldErrors(err.fieldErrors);
        }
      } else {
        setSubmitError("Could not submit response.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <section className="page-section narrow">
        <div className="empty-card">
          <p className="muted">Loading survey...</p>
        </div>
      </section>
    );
  }

  if (loadError || !survey) {
    return (
      <section className="page-section narrow">
        <div className="empty-card restricted-card">
          <Lock size={32} className="empty-icon" />
          <h2>Survey Unavailable</h2>
          <p className="muted">{loadError ?? "The requested survey could not be loaded."}</p>
          <button type="button" className="btn btn-secondary" onClick={onBack}>
            Back to Survey Directory
          </button>
        </div>
      </section>
    );
  }

  if (submittedId) {
    return (
      <section className="page-section narrow">
        <div className="empty-card success-card" data-testid="response-success-card">
          <CheckCircle2 size={42} className="success-icon" />
          <h2>Response Recorded</h2>
          <p className="muted">
            Thank you! Your synthetic response (<code>{submittedId}</code>) has been persisted to
            SQLite for <strong>{survey.title}</strong>.
          </p>
          <div className="empty-actions">
            <button type="button" className="btn btn-primary" onClick={resetFormForAnother}>
              Submit Another Response
            </button>
            <button type="button" className="btn btn-secondary" onClick={onBack}>
              Back to Survey Directory
            </button>
          </div>
        </div>
      </section>
    );
  }

  return (
    <section className="page-section narrow">
      <button type="button" className="btn-link" onClick={onBack}>
        <ArrowLeft size={15} /> Back to Survey Directory
      </button>

      <div className="panel survey-take-header">
        <div className="survey-card-top">
          <span className="category-chip">{survey.category}</span>
          <span className={`status-badge status-${survey.status}`}>{survey.status}</span>
        </div>
        <h1>{survey.title}</h1>
        {survey.description && <p className="muted">{survey.description}</p>}
      </div>

      {survey.status !== "published" ? (
        <div className="empty-card restricted-card">
          <Lock size={32} className="empty-icon" />
          <h2>Survey Not Accepting Responses</h2>
          <p className="muted">
            This survey is currently marked as <strong>{survey.status}</strong>. Only published
            surveys can collect responses.
          </p>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="response-form" noValidate>
          {submitError && <div className="alert alert-error">{submitError}</div>}

          <div className="panel">
            <div className="field-group">
              <label htmlFor="respondent-alias">
                Fictional Handle (optional — do not enter real names or emails)
              </label>
              <input
                id="respondent-alias"
                type="text"
                value={alias}
                onChange={(e) => setAlias(e.target.value)}
                placeholder="e.g., desk-14 or visitor-09 (defaults to anonymous)"
                maxLength={60}
              />
              {aliasError && <span className="field-error">{aliasError}</span>}
            </div>
          </div>

          {survey.questions.map((q, idx) => (
            <div key={q.id} className="panel question-card">
              <div className="question-card-title">
                <span>
                  {idx + 1}. {q.prompt}
                </span>
                {q.required ? (
                  <span className="req-badge">Required</span>
                ) : (
                  <span className="opt-badge">Optional</span>
                )}
              </div>

              {q.question_type === "rating" && (
                <div className="rating-row" role="radiogroup" aria-label={q.prompt}>
                  {[1, 2, 3, 4, 5].map((score) => {
                    const active = answers[q.id] === score;
                    return (
                      <button
                        key={score}
                        type="button"
                        className={`rating-btn ${active ? "selected" : ""}`}
                        onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: score }))}
                        aria-pressed={active}
                      >
                        <strong>{score}</strong>
                        <span>
                          {score === 1
                            ? "Low"
                            : score === 3
                              ? "Neutral"
                              : score === 5
                                ? "High"
                                : ""}
                        </span>
                      </button>
                    );
                  })}
                </div>
              )}

              {q.question_type === "single_choice" && (
                <div className="choice-list">
                  {q.options.map((opt) => {
                    const active = answers[q.id] === opt;
                    return (
                      <label key={opt} className={`choice-card ${active ? "selected" : ""}`}>
                        <input
                          type="radio"
                          name={`q_${q.id}`}
                          value={opt}
                          checked={active}
                          onChange={() => setAnswers((prev) => ({ ...prev, [q.id]: opt }))}
                        />
                        <span>{opt}</span>
                      </label>
                    );
                  })}
                </div>
              )}

              {q.question_type === "multiple_choice" && (
                <div className="choice-list">
                  {q.options.map((opt) => {
                    const selected = Array.isArray(answers[q.id])
                      ? (answers[q.id] as string[]).includes(opt)
                      : false;
                    return (
                      <label key={opt} className={`choice-card ${selected ? "selected" : ""}`}>
                        <input
                          type="checkbox"
                          checked={selected}
                          onChange={() => toggleMultiOption(q.id, opt)}
                        />
                        <span>{opt}</span>
                      </label>
                    );
                  })}
                </div>
              )}

              {q.question_type === "short_text" && (
                <div className="field-group">
                  <textarea
                    rows={3}
                    value={typeof answers[q.id] === "string" ? (answers[q.id] as string) : ""}
                    onChange={(e) => setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
                    placeholder="Enter brief synthetic feedback (max 500 characters)..."
                    maxLength={500}
                  />
                  <div className="char-count">
                    {(typeof answers[q.id] === "string" ? (answers[q.id] as string).length : 0)} /
                    500
                  </div>
                </div>
              )}

              {fieldErrors[q.id] && <span className="field-error">{fieldErrors[q.id]}</span>}
            </div>
          ))}

          <div className="form-footer">
            <button type="button" className="btn btn-secondary" onClick={onBack}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              <Send size={15} />
              {submitting ? "Submitting..." : "Submit Response"}
            </button>
          </div>
        </form>
      )}
    </section>
  );
}
