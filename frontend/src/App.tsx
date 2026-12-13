import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { Navbar, type ActiveRoute } from "./components/Navbar";
import { ResponseCollector } from "./components/ResponseCollector";
import { ResultsView } from "./components/ResultsView";
import { SurveyBuilder } from "./components/SurveyBuilder";
import { SurveyList } from "./components/SurveyList";
import type { RoleType, SurveyCreatePayload, SurveyStatus, SurveySummary } from "./types";

const ROLE_STORAGE_KEY = "pulsecraft_simulated_role";

function getInitialRole(): RoleType {
  try {
    const saved = localStorage.getItem(ROLE_STORAGE_KEY);
    if (saved === "creator" || saved === "respondent") return saved;
  } catch {
    // Ignore storage access errors
  }
  return "creator";
}

export function App() {
  const [role, setRole] = useState<RoleType>(getInitialRole);
  const [route, setRoute] = useState<ActiveRoute>({ view: "list" });

  const [surveys, setSurveys] = useState<SurveySummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [toast, setToast] = useState<string | null>(null);

  const showToast = (message: string) => {
    setToast(message);
    window.setTimeout(() => {
      setToast((current) => (current === message ? null : current));
    }, 3500);
  };

  const fetchSurveys = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const effectiveStatus = role === "respondent" ? "published" : statusFilter;
      const data = await api.listSurveys(role, effectiveStatus, searchQuery);
      setSurveys(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch surveys.");
    } finally {
      setLoading(false);
    }
  }, [role, statusFilter, searchQuery]);

  useEffect(() => {
    if (route.view === "list") {
      void fetchSurveys();
    }
  }, [route.view, fetchSurveys]);

  const handleRoleChange = (nextRole: RoleType) => {
    setRole(nextRole);
    try {
      localStorage.setItem(ROLE_STORAGE_KEY, nextRole);
    } catch {
      // Ignore storage errors
    }
    if (nextRole === "respondent") {
      setStatusFilter("all");
    }
    showToast(`Switched simulated role to ${nextRole === "creator" ? "Creator" : "Respondent"}.`);
  };

  const handleCreateSurvey = async (payload: SurveyCreatePayload) => {
    const created = await api.createSurvey(role, payload);
    showToast(`Survey "${created.title}" saved.`);
    setRoute({ view: "list" });
  };

  const handleChangeStatus = async (surveyId: string, nextStatus: SurveyStatus) => {
    try {
      await api.updateSurveyStatus(role, surveyId, nextStatus);
      showToast(`Survey marked as ${nextStatus}.`);
      await fetchSurveys();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update status.");
    }
  };

  const handleDeleteSurvey = async (surveyId: string) => {
    try {
      await api.deleteSurvey(role, surveyId);
      showToast("Survey deleted.");
      await fetchSurveys();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not delete survey.");
    }
  };

  const handleResetDemo = async () => {
    try {
      await api.resetDemoData(role);
      setStatusFilter("all");
      setSearchQuery("");
      showToast("Restored fictional sample surveys.");
      await fetchSurveys();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reset sample data.");
    }
  };

  const handleClearDemo = async () => {
    try {
      await api.clearDemoData(role);
      showToast("Cleared all records to show empty state.");
      await fetchSurveys();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not clear data.");
    }
  };

  return (
    <div className="app-shell">
      <Navbar
        role={role}
        route={route}
        onRoleChange={handleRoleChange}
        onNavigate={setRoute}
      />

      {toast && (
        <div className="toast" role="status">
          {toast}
        </div>
      )}

      <main className="main-container">
        {route.view === "list" && (
          <SurveyList
            role={role}
            surveys={surveys}
            loading={loading}
            error={error}
            statusFilter={statusFilter}
            searchQuery={searchQuery}
            onStatusFilterChange={setStatusFilter}
            onSearchQueryChange={setSearchQuery}
            onCreateClick={() => setRoute({ view: "create" })}
            onTakeSurvey={(surveyId) => setRoute({ view: "respond", surveyId })}
            onViewResults={(surveyId) => setRoute({ view: "results", surveyId })}
            onChangeStatus={handleChangeStatus}
            onDeleteSurvey={handleDeleteSurvey}
            onResetDemo={handleResetDemo}
            onClearDemo={handleClearDemo}
          />
        )}

        {route.view === "create" && (
          <SurveyBuilder
            role={role}
            onBack={() => setRoute({ view: "list" })}
            onSubmitSurvey={handleCreateSurvey}
            onSwitchToCreator={() => handleRoleChange("creator")}
          />
        )}

        {route.view === "respond" && (
          <ResponseCollector
            role={role}
            surveyId={route.surveyId}
            onBack={() => setRoute({ view: "list" })}
            onSubmitted={() => {
              showToast("Response persisted to SQLite.");
            }}
          />
        )}

        {route.view === "results" && (
          <ResultsView
            role={role}
            surveyId={route.surveyId}
            onBack={() => setRoute({ view: "list" })}
            onTakeSurvey={(surveyId) => setRoute({ view: "respond", surveyId })}
            onSwitchToCreator={() => handleRoleChange("creator")}
          />
        )}
      </main>

      <footer className="app-footer">
        PulseCraft Prototype · Fictional Client: Lumina Civic &amp; Product Lab · Synthetic records
        only (no personal data or real credentials).
      </footer>
    </div>
  );
}

export default App;
