import type {
  ResponseRecord,
  RoleType,
  SurveyCreatePayload,
  SurveyDetail,
  SurveyResults,
  SurveyStatus,
  SurveySummary,
} from "./types";

export class ApiError extends Error {
  status: number;
  fieldErrors?: Record<string, string>;

  constructor(status: number, message: string, fieldErrors?: Record<string, string>) {
    super(message);
    this.status = status;
    this.fieldErrors = fieldErrors;
  }
}

const API_BASE = import.meta.env.VITE_API_BASE ?? "/api";

async function request<T>(
  path: string,
  role: RoleType,
  options: RequestInit = {}
): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set("X-Workspace-Role", role);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 204) {
    return undefined as T;
  }

  const data = await res.json().catch(() => null);
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    let fieldErrors: Record<string, string> | undefined;

    if (data && typeof data.detail === "string") {
      message = data.detail;
    } else if (data && Array.isArray(data.detail)) {
      message = data.detail
        .map((item: { msg?: string; loc?: Array<string | number> }) => {
          const loc = Array.isArray(item.loc) ? item.loc.slice(1).join(".") : "";
          return loc ? `${loc}: ${item.msg ?? "Invalid value"}` : item.msg ?? "Invalid input";
        })
        .join(" | ");
    } else if (data && data.detail && typeof data.detail === "object") {
      message = data.detail.message ?? message;
      if (data.detail.fields && typeof data.detail.fields === "object") {
        fieldErrors = data.detail.fields as Record<string, string>;
      }
    }

    throw new ApiError(res.status, message, fieldErrors);
  }

  return data as T;
}

export const api = {
  listSurveys(role: RoleType, status = "all", search = ""): Promise<SurveySummary[]> {
    const params = new URLSearchParams();
    if (status) params.set("status", status);
    if (search.trim()) params.set("search", search.trim());
    return request<SurveySummary[]>(`/surveys?${params.toString()}`, role);
  },

  getSurvey(role: RoleType, surveyId: string): Promise<SurveyDetail> {
    return request<SurveyDetail>(`/surveys/${encodeURIComponent(surveyId)}`, role);
  },

  createSurvey(role: RoleType, payload: SurveyCreatePayload): Promise<SurveyDetail> {
    return request<SurveyDetail>("/surveys", role, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  updateSurveyStatus(
    role: RoleType,
    surveyId: string,
    status: SurveyStatus
  ): Promise<SurveyDetail> {
    return request<SurveyDetail>(`/surveys/${encodeURIComponent(surveyId)}/status`, role, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
  },

  deleteSurvey(role: RoleType, surveyId: string): Promise<void> {
    return request<void>(`/surveys/${encodeURIComponent(surveyId)}`, role, {
      method: "DELETE",
    });
  },

  submitResponse(
    role: RoleType,
    surveyId: string,
    payload: {
      respondent_alias: string;
      answers: Array<{ question_id: string; value: string | number | string[] | null }>;
    }
  ): Promise<ResponseRecord> {
    return request<ResponseRecord>(`/surveys/${encodeURIComponent(surveyId)}/responses`, role, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getSurveyResults(role: RoleType, surveyId: string): Promise<SurveyResults> {
    return request<SurveyResults>(`/surveys/${encodeURIComponent(surveyId)}/responses`, role);
  },

  resetDemoData(role: RoleType): Promise<SurveySummary[]> {
    return request<SurveySummary[]>("/demo/reset", role, { method: "POST" });
  },

  clearDemoData(role: RoleType): Promise<void> {
    return request<void>("/demo/clear", role, { method: "POST" });
  },
};
