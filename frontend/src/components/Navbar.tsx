import { ClipboardList, PlusCircle, ShieldCheck, UserCheck } from "lucide-react";
import type { RoleType } from "../types";

export type ActiveRoute =
  | { view: "list" }
  | { view: "create" }
  | { view: "respond"; surveyId: string }
  | { view: "results"; surveyId: string };

interface NavbarProps {
  role: RoleType;
  route: ActiveRoute;
  onRoleChange: (nextRole: RoleType) => void;
  onNavigate: (next: ActiveRoute) => void;
}

export function Navbar({ role, route, onRoleChange, onNavigate }: NavbarProps) {
  return (
    <header className="topbar">
      <div className="topbar-inner">
        <div className="brand-group" onClick={() => onNavigate({ view: "list" })} role="button" tabIndex={0}>
          <div className="brand-mark">
            <ClipboardList size={20} />
          </div>
          <div>
            <div className="brand-title">
              PulseCraft <span className="env-pill">Simulated Environment</span>
            </div>
            <div className="brand-subtitle">Lumina Civic &amp; Product Lab — Synthetic Data Only</div>
          </div>
        </div>

        <nav className="nav-links" aria-label="Primary navigation">
          <button
            type="button"
            className={`nav-btn ${route.view === "list" ? "active" : ""}`}
            onClick={() => onNavigate({ view: "list" })}
          >
            Survey Directory
          </button>
          <button
            type="button"
            className={`nav-btn ${route.view === "create" ? "active" : ""}`}
            onClick={() => onNavigate({ view: "create" })}
          >
            <PlusCircle size={15} />
            Create Survey
          </button>
        </nav>

        <div className="role-switcher" aria-label="Simulated role selector">
          <span className="role-label">Simulated Role:</span>
          <div className="role-pills">
            <button
              type="button"
              className={`role-pill ${role === "creator" ? "active creator" : ""}`}
              onClick={() => onRoleChange("creator")}
            >
              <ShieldCheck size={14} />
              Creator
            </button>
            <button
              type="button"
              className={`role-pill ${role === "respondent" ? "active respondent" : ""}`}
              onClick={() => onRoleChange("respondent")}
            >
              <UserCheck size={14} />
              Respondent
            </button>
          </div>
        </div>
      </div>
    </header>
  );
}
