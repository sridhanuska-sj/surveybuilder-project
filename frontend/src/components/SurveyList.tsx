import {
  BarChart3,
  CheckCircle2,
  FileEdit,
  FolderOpen,
  Lock,
  Play,
  PlusCircle,
  RotateCcw,
  Search,
  Trash2,
} from "lucide-react";
import type { RoleType, SurveyStatus, SurveySummary } from "../types";

interface SurveyListProps {
  role: RoleType;
  surveys: SurveySummary[];
  loading: boolean;
  error: string | null;
  statusFilter: string;
  searchQuery: string;
  onStatusFilterChange: (next: string) => void;
  onSearchQueryChange: (next: string) => void;
  onCreateClick: () => void;
  onTakeSurvey: (surveyId: string) => void;
  onViewResults: (surveyId: string) => void;
  onChangeStatus: (surveyId: string, nextStatus: SurveyStatus) => void;
  onDeleteSurvey: (surveyId: string) => void;
  onResetDemo: () => void;
  onClearDemo: () => void;
}

export function SurveyList({
  role,
  surveys,
  loading,
  error,
  statusFilter,
  searchQuery,
  onStatusFilterChange,
  onSearchQueryChange,
  onCreateClick,
  onTakeSurvey,
  onViewResults,
  onChangeStatus,
  onDeleteSurvey,
  onResetDemo,
  onClearDemo,
}: SurveyListProps) {
  const publishedCount = surveys.filter((s) => s.status === "published").length;
  const totalResponses = surveys.reduce((acc, s) => acc + s.response_count, 0);

  return (
    <section className="page-section">
      <div className="hero-header">
        <div>
          <h1>Survey Directory</h1>
          <p className="muted">
            {role === "creator"
              ? "Manage short surveys, publish links, and inspect aggregated synthetic responses."
              : "Browse published surveys and submit feedback using a fictional handle."}
          </p>
        </div>

        {role === "creator" && (
          <div className="header-actions">
            <button type="button" className="btn btn-secondary btn-sm" onClick={onResetDemo}>
              <RotateCcw size={14} />
              Reset Sample Data
            </button>
            <button type="button" className="btn btn-ghost btn-sm" onClick={onClearDemo}>
              Clear All (Empty State)
            </button>
            <button type="button" className="btn btn-primary" onClick={onCreateClick}>
              <PlusCircle size={16} />
              New Survey
            </button>
          </div>
        )}
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <span className="kpi-label">Visible Surveys</span>
          <strong className="kpi-value">{surveys.length}</strong>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Published &amp; Open</span>
          <strong className="kpi-value">{publishedCount}</strong>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Collected Responses</span>
          <strong className="kpi-value">{totalResponses}</strong>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Active Access Level</span>
          <strong className="kpi-value capitalize">{role}</strong>
        </div>
      </div>

      <div className="toolbar">
        <div className="search-box">
          <Search size={16} />
          <input
            type="text"
            placeholder="Search by title, category, or description..."
            value={searchQuery}
            onChange={(e) => onSearchQueryChange(e.target.value)}
            aria-label="Search surveys"
          />
        </div>

        {role === "creator" && (
          <div className="filter-tabs" role="tablist" aria-label="Survey status filter">
            {(["all", "published", "draft", "closed"] as const).map((tab) => (
              <button
                key={tab}
                type="button"
                className={`filter-tab ${statusFilter === tab ? "active" : ""}`}
                onClick={() => onStatusFilterChange(tab)}
              >
                {tab === "all" ? "All" : tab.charAt(0).toUpperCase() + tab.slice(1)}
              </button>
            ))}
          </div>
        )}
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      {loading ? (
        <div className="empty-card">
          <p className="muted">Loading surveys from SQLite storage...</p>
        </div>
      ) : surveys.length === 0 ? (
        <div className="empty-card" data-testid="empty-surveys-state">
          <FolderOpen size={36} className="empty-icon" />
          <h2>No surveys found</h2>
          <p className="muted">
            {searchQuery || statusFilter !== "all"
              ? "No surveys match the current search or status filter."
              : role === "creator"
                ? "Your workspace is empty. Create a short survey or restore the fictional starter dataset."
                : "There are no published surveys open for responses right now."}
          </p>
          {role === "creator" && (
            <div className="empty-actions">
              <button type="button" className="btn btn-primary" onClick={onCreateClick}>
                <PlusCircle size={16} />
                Create First Survey
              </button>
              <button type="button" className="btn btn-secondary" onClick={onResetDemo}>
                <RotateCcw size={15} />
                Restore Sample Surveys
              </button>
            </div>
          )}
        </div>
      ) : (
        <div className="survey-grid">
          {surveys.map((survey) => (
            <article key={survey.id} className="survey-card">
              <div className="survey-card-top">
                <span className="category-chip">{survey.category}</span>
                <span className={`status-badge status-${survey.status}`}>
                  {survey.status === "published" && <CheckCircle2 size={12} />}
                  {survey.status === "draft" && <FileEdit size={12} />}
                  {survey.status === "closed" && <Lock size={12} />}
                  {survey.status}
                </span>
              </div>

              <h3 className="survey-card-title">{survey.title}</h3>
              <p className="survey-card-desc">
                {survey.description || "No description provided for this survey."}
              </p>

              <div className="survey-meta">
                <span>{survey.question_count} questions</span>
                <span>•</span>
                <span>{survey.response_count} responses</span>
              </div>

              <div className="survey-card-actions">
                {survey.status === "published" ? (
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => onTakeSurvey(survey.id)}
                  >
                    <Play size={14} />
                    Take Survey
                  </button>
                ) : (
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    disabled
                    title="Only published surveys accept responses"
                  >
                    <Lock size={14} />
                    {survey.status === "draft" ? "Draft Only" : "Closed"}
                  </button>
                )}

                {role === "creator" && (
                  <>
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => onViewResults(survey.id)}
                    >
                      <BarChart3 size={14} />
                      Results
                    </button>

                    {survey.status !== "published" ? (
                      <button
                        type="button"
                        className="btn btn-ghost btn-sm"
                        onClick={() => onChangeStatus(survey.id, "published")}
                      >
                        Publish
                      </button>
                    ) : (
                      <button
                        type="button"
                        className="btn btn-ghost btn-sm"
                        onClick={() => onChangeStatus(survey.id, "closed")}
                      >
                        Close
                      </button>
                    )}

                    <button
                      type="button"
                      className="btn btn-danger-ghost btn-sm"
                      onClick={() => onDeleteSurvey(survey.id)}
                      aria-label={`Delete ${survey.title}`}
                    >
                      <Trash2 size={14} />
                    </button>
                  </>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
