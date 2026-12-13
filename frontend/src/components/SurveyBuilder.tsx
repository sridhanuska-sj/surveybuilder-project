import { useState } from "react";
import { ArrowDown, ArrowLeft, ArrowUp, Lock, Plus, Save, Sparkles, Trash2 } from "lucide-react";
import { ApiError } from "../api";
import type { QuestionInput, QuestionType, RoleType, SurveyCreatePayload } from "../types";
import { validateSurveyDraft } from "../validation";

interface SurveyBuilderProps {
  role: RoleType;
  onBack: () => void;
  onSubmitSurvey: (payload: SurveyCreatePayload) => Promise<void>;
  onSwitchToCreator: () => void;
}

function makeQuestion(index: number): QuestionInput {
  return {
    localId: `q_${Date.now()}_${index}_${Math.random().toString(36).slice(2, 6)}`,
    prompt: "",
    question_type: "rating",
    required: true,
    options: ["Option A", "Option B"],
  };
}

export function SurveyBuilder({
  role,
  onBack,
  onSubmitSurvey,
  onSwitchToCreator,
}: SurveyBuilderProps) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState("Product");
  const [status, setStatus] = useState<"published" | "draft">("published");
  const [questions, setQuestions] = useState<QuestionInput[]>([makeQuestion(0)]);
  const [submitting, setSubmitting] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [formErrors, setFormErrors] = useState<{
    title?: string;
    category?: string;
    description?: string;
    questions?: string;
  }>({});
  const [questionErrors, setQuestionErrors] = useState<Record<string, string>>({});

  if (role !== "creator") {
    return (
      <section className="page-section">
        <div className="empty-card restricted-card" data-testid="creator-restricted-view">
          <Lock size={36} className="empty-icon" />
          <h2>Creator Access Required</h2>
          <p className="muted">
            Respondents cannot create or edit surveys. Switch to the simulated{" "}
            <strong>Creator</strong> role to build a new survey.
          </p>
          <div className="empty-actions">
            <button type="button" className="btn btn-primary" onClick={onSwitchToCreator}>
              Switch to Creator Role
            </button>
            <button type="button" className="btn btn-secondary" onClick={onBack}>
              Back to Directory
            </button>
          </div>
        </div>
      </section>
    );
  }

  const updateQuestion = (localId: string, patch: Partial<QuestionInput>) => {
    setQuestions((prev) => prev.map((q) => (q.localId === localId ? { ...q, ...patch } : q)));
  };

  const addQuestion = () => {
    if (questions.length >= 10) return;
    setQuestions((prev) => [...prev, makeQuestion(prev.length)]);
  };

  const removeQuestion = (localId: string) => {
    if (questions.length <= 1) return;
    setQuestions((prev) => prev.filter((q) => q.localId !== localId));
  };

  const moveQuestion = (idx: number, direction: -1 | 1) => {
    const target = idx + direction;
    if (target < 0 || target >= questions.length) return;
    setQuestions((prev) => {
      const next = [...prev];
      const [moved] = next.splice(idx, 1);
      next.splice(target, 0, moved);
      return next;
    });
  };

  const handleTypeChange = (localId: string, nextType: QuestionType) => {
    setQuestions((prev) =>
      prev.map((q) => {
        if (q.localId !== localId) return q;
        const needsOptions = nextType === "single_choice" || nextType === "multiple_choice";
        return {
          ...q,
          question_type: nextType,
          options: needsOptions && q.options.length < 2 ? ["Option A", "Option B"] : q.options,
        };
      })
    );
  };

  const updateOption = (localId: string, optIdx: number, val: string) => {
    setQuestions((prev) =>
      prev.map((q) => {
        if (q.localId !== localId) return q;
        const nextOpts = [...q.options];
        nextOpts[optIdx] = val;
        return { ...q, options: nextOpts };
      })
    );
  };

  const addOption = (localId: string) => {
    setQuestions((prev) =>
      prev.map((q) => {
        if (q.localId !== localId || q.options.length >= 8) return q;
        return { ...q, options: [...q.options, `Option ${q.options.length + 1}`] };
      })
    );
  };

  const removeOption = (localId: string, optIdx: number) => {
    setQuestions((prev) =>
      prev.map((q) => {
        if (q.localId !== localId || q.options.length <= 2) return q;
        return { ...q, options: q.options.filter((_, idx) => idx !== optIdx) };
      })
    );
  };

  const loadQuickTemplate = () => {
    setTitle("Sprint Retro Quick Check");
    setDescription("3-question synthetic pulse to capture sprint pacing and tooling clarity.");
    setCategory("Engineering");
    setStatus("published");
    setQuestions([
      {
        localId: "tpl_1",
        prompt: "How manageable was the sprint workload?",
        question_type: "rating",
        required: true,
        options: [],
      },
      {
        localId: "tpl_2",
        prompt: "Which ritual added the most clarity?",
        question_type: "single_choice",
        required: true,
        options: ["Async Standup", "Design Pairing", "Midweek Demo"],
      },
      {
        localId: "tpl_3",
        prompt: "One takeaway for next sprint?",
        question_type: "short_text",
        required: false,
        options: [],
      },
    ]);
    setFormErrors({});
    setQuestionErrors({});
    setServerError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setServerError(null);

    const validation = validateSurveyDraft(title, description, category, questions);
    setFormErrors(validation.formErrors);
    setQuestionErrors(validation.questionErrors);
    if (!validation.valid) return;

    const payload: SurveyCreatePayload = {
      title: title.trim(),
      description: description.trim(),
      category: category.trim(),
      status,
      questions: questions.map((q) => ({
        prompt: q.prompt.trim(),
        question_type: q.question_type,
        required: q.required,
        options:
          q.question_type === "single_choice" || q.question_type === "multiple_choice"
            ? q.options.map((o) => o.trim()).filter(Boolean)
            : [],
      })),
    };

    setSubmitting(true);
    try {
      await onSubmitSurvey(payload);
    } catch (err) {
      if (err instanceof ApiError) {
        setServerError(err.message);
      } else {
        setServerError("Unexpected error while saving survey.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="page-section">
      <div className="hero-header">
        <div>
          <button type="button" className="btn-link" onClick={onBack}>
            <ArrowLeft size={15} /> Back to Survey Directory
          </button>
          <h1>Create Short Survey</h1>
          <p className="muted">
            Build 1 to 10 questions. Inputs are validated both client-side and server-side before
            saving to SQLite.
          </p>
        </div>

        <button type="button" className="btn btn-secondary btn-sm" onClick={loadQuickTemplate}>
          <Sparkles size={14} />
          Fill Sample Template
        </button>
      </div>

      {serverError && <div className="alert alert-error">{serverError}</div>}

      <div className="builder-layout">
        <form className="builder-form" onSubmit={handleSubmit} noValidate>
          <div className="panel">
            <h2>Survey Details</h2>

            <div className="field-group">
              <label htmlFor="survey-title">
                Survey Title <span className="req">*</span>
              </label>
              <input
                id="survey-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Studio Acoustic Pod Pulse"
                maxLength={120}
              />
              {formErrors.title && <span className="field-error">{formErrors.title}</span>}
            </div>

            <div className="field-row">
              <div className="field-group">
                <label htmlFor="survey-category">
                  Category <span className="req">*</span>
                </label>
                <input
                  id="survey-category"
                  type="text"
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  placeholder="Product, Civic Design..."
                  maxLength={50}
                />
                {formErrors.category && <span className="field-error">{formErrors.category}</span>}
              </div>

              <div className="field-group">
                <label htmlFor="survey-status">Initial Status</label>
                <select
                  id="survey-status"
                  value={status}
                  onChange={(e) => setStatus(e.target.value as "published" | "draft")}
                >
                  <option value="published">Published (Accepting Responses)</option>
                  <option value="draft">Draft (Creator Only)</option>
                </select>
              </div>
            </div>

            <div className="field-group">
              <label htmlFor="survey-description">Description</label>
              <textarea
                id="survey-description"
                rows={2}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Brief context for respondents (synthetic/non-personal data only)..."
                maxLength={500}
              />
              {formErrors.description && (
                <span className="field-error">{formErrors.description}</span>
              )}
            </div>
          </div>

          <div className="panel">
            <div className="panel-header">
              <h2>Questions ({questions.length}/10)</h2>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={addQuestion}
                disabled={questions.length >= 10}
              >
                <Plus size={14} />
                Add Question
              </button>
            </div>
            {formErrors.questions && <div className="alert alert-error">{formErrors.questions}</div>}

            <div className="question-editor-list">
              {questions.map((q, idx) => (
                <div key={q.localId} className="question-editor-card">
                  <div className="question-editor-head">
                    <span className="question-index">Q{idx + 1}</span>
                    <div className="question-order-btns">
                      <button
                        type="button"
                        className="icon-btn"
                        onClick={() => moveQuestion(idx, -1)}
                        disabled={idx === 0}
                        aria-label={`Move question ${idx + 1} up`}
                      >
                        <ArrowUp size={14} />
                      </button>
                      <button
                        type="button"
                        className="icon-btn"
                        onClick={() => moveQuestion(idx, 1)}
                        disabled={idx === questions.length - 1}
                        aria-label={`Move question ${idx + 1} down`}
                      >
                        <ArrowDown size={14} />
                      </button>
                      <button
                        type="button"
                        className="icon-btn danger"
                        onClick={() => removeQuestion(q.localId)}
                        disabled={questions.length <= 1}
                        aria-label={`Remove question ${idx + 1}`}
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </div>

                  <div className="field-group">
                    <label htmlFor={`q-prompt-${q.localId}`}>
                      Prompt <span className="req">*</span>
                    </label>
                    <input
                      id={`q-prompt-${q.localId}`}
                      type="text"
                      value={q.prompt}
                      onChange={(e) => updateQuestion(q.localId, { prompt: e.target.value })}
                      placeholder="Ask a concise question..."
                      maxLength={240}
                    />
                  </div>

                  <div className="field-row">
                    <div className="field-group">
                      <label htmlFor={`q-type-${q.localId}`}>Type</label>
                      <select
                        id={`q-type-${q.localId}`}
                        value={q.question_type}
                        onChange={(e) =>
                          handleTypeChange(q.localId, e.target.value as QuestionType)
                        }
                      >
                        <option value="rating">Rating (1–5)</option>
                        <option value="single_choice">Single Choice</option>
                        <option value="multiple_choice">Multiple Choice</option>
                        <option value="short_text">Short Text</option>
                      </select>
                    </div>

                    <div className="field-group checkbox-inline">
                      <label className="toggle-label">
                        <input
                          type="checkbox"
                          checked={q.required}
                          onChange={(e) =>
                            updateQuestion(q.localId, { required: e.target.checked })
                          }
                        />
                        Required question
                      </label>
                    </div>
                  </div>

                  {(q.question_type === "single_choice" ||
                    q.question_type === "multiple_choice") && (
                    <div className="options-editor">
                      <span className="options-label">Options (2 to 8 distinct values)</span>
                      {q.options.map((opt, optIdx) => (
                        <div key={optIdx} className="option-row">
                          <input
                            type="text"
                            value={opt}
                            onChange={(e) => updateOption(q.localId, optIdx, e.target.value)}
                            placeholder={`Option ${optIdx + 1}`}
                            maxLength={100}
                          />
                          <button
                            type="button"
                            className="icon-btn danger"
                            onClick={() => removeOption(q.localId, optIdx)}
                            disabled={q.options.length <= 2}
                            aria-label={`Remove option ${optIdx + 1}`}
                          >
                            <Trash2 size={13} />
                          </button>
                        </div>
                      ))}
                      {q.options.length < 8 && (
                        <button
                          type="button"
                          className="btn-link"
                          onClick={() => addOption(q.localId)}
                        >
                          <Plus size={13} /> Add Option
                        </button>
                      )}
                    </div>
                  )}

                  {questionErrors[q.localId] && (
                    <span className="field-error">{questionErrors[q.localId]}</span>
                  )}
                </div>
              ))}
            </div>
          </div>

          <div className="form-footer">
            <button type="button" className="btn btn-secondary" onClick={onBack}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              <Save size={16} />
              {submitting ? "Saving..." : status === "published" ? "Publish Survey" : "Save Draft"}
            </button>
          </div>
        </form>

        <aside className="builder-preview panel">
          <div className="preview-tag">Live Respondent Preview</div>
          <h3>{title.trim() || "Untitled Survey"}</h3>
          <p className="muted">
            {description.trim() || "Your survey description will appear here."}
          </p>
          <div className="preview-questions">
            {questions.map((q, idx) => (
              <div key={q.localId} className="preview-q">
                <div className="preview-q-title">
                  {idx + 1}. {q.prompt.trim() || "Question prompt preview"}
                  {q.required && <span className="req"> *</span>}
                </div>
                {q.question_type === "rating" && (
                  <div className="preview-rating">
                    {[1, 2, 3, 4, 5].map((n) => (
                      <span key={n} className="preview-pill">
                        {n}
                      </span>
                    ))}
                  </div>
                )}
                {(q.question_type === "single_choice" ||
                  q.question_type === "multiple_choice") && (
                  <ul className="preview-options">
                    {q.options.map((o, i) => (
                      <li key={i}>
                        <span className={q.question_type === "single_choice" ? "dot" : "box"} />
                        {o.trim() || `Option ${i + 1}`}
                      </li>
                    ))}
                  </ul>
                )}
                {q.question_type === "short_text" && (
                  <div className="preview-text-box">Short text answer...</div>
                )}
              </div>
            ))}
          </div>
        </aside>
      </div>
    </section>
  );
}
