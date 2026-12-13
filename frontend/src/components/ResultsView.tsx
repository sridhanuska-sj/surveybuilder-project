import { useEffect, useState } from "react";
import { ArrowLeft, Download, Inbox, Lock, Play, Star } from "lucide-react";
import { api } from "../api";
import type { RoleType, SurveyResults } from "../types";

interface ResultsViewProps {
  role: RoleType;
  surveyId: string;
  onBack: () => void;
  onTakeSurvey: (surveyId: string) => void;
  onSwitchToCreator: () => void;
}

function formatAnswerValue(val: string | number | string[] | null): string {
  if (val === null || val === undefined || val === "") return "—";
  if (Array.isArray(val)) return val.length ? val.join(", ") : "—";
  return String(val);
}

export function ResultsView({
  role,
  surveyId,
  onBack,
  onTakeSurvey,
  onSwitchToCreator,
}: ResultsViewProps) {
  const [results, setResults] = useState<SurveyResults | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (role !== "creator") {
      setLoading(false);
      setResults(null);
      return;
    }

    let active = true;
    setLoading(true);
    setError(null);

    api
      .getSurveyResults(role, surveyId)
      .then((data) => {
        if (active) setResults(data);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load results.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [role, surveyId]);

  if (role !== "creator") {
    return (
      <section className="page-section narrow">
        <div className="empty-card restricted-card" data-testid="results-restricted-view">
          <Lock size={36} className="empty-icon" />
          <h2>Creator Access Required</h2>
          <p className="muted">
            Individual responses and aggregated analytics are restricted to the{" "}
            <strong>Creator</strong> role.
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

  const exportCsv = () => {
    if (!results) return;
    const headers = [
      "Response ID",
      "Handle",
      "Submitted At",
      ...results.survey.questions.map((q) => q.prompt),
    ];
    const rows = results.responses.map((resp) => {
      const answerMap = new Map(resp.answers.map((a) => [a.question_id, formatAnswerValue(a.value)]));
      return [
        resp.id,
        resp.respondent_alias,
        resp.submitted_at,
        ...results.survey.questions.map((q) => answerMap.get(q.id) ?? "—"),
      ];
    });
    const escapeCell = (cell: string) => `"${cell.replace(/"/g, '""')}"`;
    const csv = [headers, ...rows].map((row) => row.map(escapeCell).join(",")).join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${results.survey.id}_responses.csv`;
    link.click();
    URL.revokeObjectURL(url);
  };

  if (loading) {
    return (
      <section className="page-section">
        <div className="empty-card">
          <p className="muted">Loading survey results...</p>
        </div>
      </section>
    );
  }

  if (error || !results) {
    return (
      <section className="page-section narrow">
        <div className="empty-card">
          <h2>Unable to Load Results</h2>
          <p className="muted">{error ?? "Unknown error."}</p>
          <button type="button" className="btn btn-secondary" onClick={onBack}>
            Back to Directory
          </button>
        </div>
      </section>
    );
  }

  const { survey, total_responses, question_analytics, responses } = results;

  return (
    <section className="page-section">
      <div className="hero-header">
        <div>
          <button type="button" className="btn-link" onClick={onBack}>
            <ArrowLeft size={15} /> Back to Survey Directory
          </button>
          <h1>{survey.title} — Results</h1>
          <p className="muted">
            {total_responses} {total_responses === 1 ? "response" : "responses"} collected · Status:{" "}
            <strong className="capitalize">{survey.status}</strong>
          </p>
        </div>

        <div className="header-actions">
          {survey.status === "published" && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => onTakeSurvey(survey.id)}
            >
              <Play size={14} />
              Collect Response
            </button>
          )}
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={exportCsv}
            disabled={total_responses === 0}
          >
            <Download size={14} />
            Export CSV
          </button>
        </div>
      </div>

      {total_responses === 0 ? (
        <div className="empty-card" data-testid="empty-responses-state">
          <Inbox size={36} className="empty-icon" />
          <h2>No responses collected yet</h2>
          <p className="muted">
            This survey has 0 submissions in SQLite. Publish it (if draft) and submit a synthetic
            response to see live charts and table records.
          </p>
          {survey.status === "published" && (
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => onTakeSurvey(survey.id)}
            >
              <Play size={15} />
              Submit First Response
            </button>
          )}
        </div>
      ) : (
        <>
          <div className="analytics-grid">
            {question_analytics.map((qa, idx) => (
              <div key={qa.question_id} className="panel analytics-card">
                <div className="analytics-head">
                  <span className="question-index">Q{idx + 1}</span>
                  <span className="muted small">{qa.answered_count} answered</span>
                </div>
                <h3>{qa.prompt}</h3>

                {qa.question_type === "rating" && qa.rating_distribution && (
                  <div className="rating-analytics">
                    <div className="avg-score">
                      <Star size={20} className="star-icon" />
                      <strong>{qa.average_rating ?? "—"}</strong>
                      <span className="muted">/ 5 average</span>
                    </div>
                    <div className="bars">
                      {[5, 4, 3, 2, 1].map((score) => {
                        const count = qa.rating_distribution?.[String(score)] ?? 0;
                        const pct = qa.answered_count
                          ? Math.round((count / qa.answered_count) * 100)
                          : 0;
                        return (
                          <div key={score} className="bar-row">
                            <span className="bar-label">{score} ★</span>
                            <div className="bar-track">
                              <div className="bar-fill" style={{ width: `${pct}%` }} />
                            </div>
                            <span className="bar-count">
                              {count} ({pct}%)
                            </span>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}

                {(qa.question_type === "single_choice" ||
                  qa.question_type === "multiple_choice") &&
                  qa.option_counts && (
                    <div className="bars">
                      {Object.entries(qa.option_counts).map(([opt, count]) => {
                        const pct = qa.answered_count
                          ? Math.round((count / qa.answered_count) * 100)
                          : 0;
                        return (
                          <div key={opt} className="bar-row wide-label">
                            <span className="bar-label" title={opt}>
                              {opt}
                            </span>
                            <div className="bar-track">
                              <div className="bar-fill accent" style={{ width: `${pct}%` }} />
                            </div>
                            <span className="bar-count">
                              {count} ({pct}%)
                            </span>
                          </div>
                        );
                      })}
                    </div>
                  )}

                {qa.question_type === "short_text" && (
                  <div className="text-feed">
                    {qa.text_responses && qa.text_responses.length > 0 ? (
                      qa.text_responses.map((item) => (
                        <div key={item.response_id} className="text-snippet">
                          <p>“{item.text}”</p>
                          <span className="muted small">— {item.respondent_alias}</span>
                        </div>
                      ))
                    ) : (
                      <p className="muted small">No optional text comments provided.</p>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>

          <div className="panel table-panel">
            <h2>Individual Submissions ({responses.length})</h2>
            <div className="table-scroll">
              <table className="responses-table">
                <thead>
                  <tr>
                    <th>Handle</th>
                    <th>Submitted</th>
                    {survey.questions.map((q, idx) => (
                      <th key={q.id}>Q{idx + 1}: {q.prompt}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {responses.map((resp) => {
                    const ansMap = new Map(resp.answers.map((a) => [a.question_id, a.value]));
                    return (
                      <tr key={resp.id}>
                        <td>
                          <code>{resp.respondent_alias}</code>
                        </td>
                        <td className="muted small">
                          {new Date(resp.submitted_at).toLocaleString()}
                        </td>
                        {survey.questions.map((q) => (
                          <td key={q.id}>{formatAnswerValue(ansMap.get(q.id) ?? null)}</td>
                        ))}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
