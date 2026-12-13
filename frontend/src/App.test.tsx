import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import { validateSurveyDraft, validateSurveyResponse } from "./validation";

describe("Dual-side client validation helpers", () => {
  it("rejects short survey titles and choice questions with duplicate options", () => {
    const result = validateSurveyDraft("Hi", "", "UX", [
      {
        localId: "q1",
        prompt: "Pick a color",
        question_type: "single_choice",
        required: true,
        options: ["Blue", "blue"],
      },
    ]);

    expect(result.valid).toBe(false);
    expect(result.formErrors.title).toMatch(/3 and 120/);
    expect(result.questionErrors.q1).toMatch(/distinct/i);
  });

  it("rejects email-like personal handles and missing required answers", () => {
    const result = validateSurveyResponse(
      "user@example.com",
      [
        {
          id: "q_1",
          position: 0,
          prompt: "Rate clarity",
          question_type: "rating",
          required: true,
          options: [],
        },
      ],
      { q_1: null }
    );

    expect(result.valid).toBe(false);
    expect(result.aliasError).toMatch(/email/i);
    expect(result.fieldErrors.q_1).toMatch(/1 to 5/);
  });
});

describe("PulseCraft UI & RBAC flows", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("shows empty state when zero surveys exist and restricts builder for respondent role", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => [],
    } as Response);

    render(<App />);

    await waitFor(() => {
      expect(screen.getByTestId("empty-surveys-state")).toBeInTheDocument();
    });

    // Switch to simulated Respondent role
    fireEvent.click(screen.getByRole("button", { name: /Respondent/i }));

    await waitFor(() => {
      expect(screen.getByTestId("empty-surveys-state")).toBeInTheDocument();
    });

    // Try navigating to Create Survey -> blocked with Creator Access Required card
    fireEvent.click(screen.getByRole("button", { name: /Create Survey/i }));
    expect(screen.getByTestId("creator-restricted-view")).toBeInTheDocument();
  });

  it("supports creating a survey and collecting a response end-to-end in UI", async () => {
    const createdSurvey = {
      id: "srv_ui_1",
      title: "Studio Lighting Check",
      description: "Quick lighting pulse",
      category: "Workspace",
      status: "published",
      question_count: 1,
      response_count: 0,
      created_at: "2026-12-13T10:00:00Z",
      updated_at: "2026-12-13T10:00:00Z",
      questions: [
        {
          id: "q_ui_1",
          position: 0,
          prompt: "How bright is the studio?",
          question_type: "rating",
          required: true,
          options: [],
        },
      ],
    };

    let surveysState: typeof createdSurvey[] = [];
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      const method = init?.method ?? "GET";
      if (url.startsWith("/api/surveys?") && method === "GET") {
        return { ok: true, status: 200, json: async () => surveysState } as Response;
      }
      if (url === "/api/surveys" && method === "POST") {
        surveysState = [createdSurvey];
        return { ok: true, status: 201, json: async () => createdSurvey } as Response;
      }
      if (url === "/api/surveys/srv_ui_1" && method === "GET") {
        return { ok: true, status: 200, json: async () => createdSurvey } as Response;
      }
      if (url === "/api/surveys/srv_ui_1/responses" && method === "POST") {
        return {
          ok: true,
          status: 201,
          json: async () => ({
            id: "resp_ui_1",
            survey_id: "srv_ui_1",
            respondent_alias: "desk-07",
            submitted_at: "2026-12-13T10:05:00Z",
            answers: [],
          }),
        } as Response;
      }
      return { ok: false, status: 404, json: async () => ({ detail: "Not found" }) } as Response;
    });

    render(<App />);
    await waitFor(() => {
      expect(screen.getByTestId("empty-surveys-state")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Create First Survey/i }));
    fireEvent.change(screen.getByLabelText(/Survey Title/i), {
      target: { value: "Studio Lighting Check" },
    });
    fireEvent.change(screen.getByLabelText(/Prompt/i), {
      target: { value: "How bright is the studio?" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Publish Survey/i }));

    await waitFor(() => {
      expect(screen.getByText("Studio Lighting Check")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Take Survey/i }));
    await waitFor(() => {
      expect(screen.getByText(/How bright is the studio\?/i)).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText(/Fictional Handle/i), {
      target: { value: "desk-07" },
    });
    fireEvent.click(screen.getByRole("button", { name: /^5/ }));
    fireEvent.click(screen.getByRole("button", { name: /Submit Response/i }));

    await waitFor(() => {
      expect(screen.getByTestId("response-success-card")).toBeInTheDocument();
    });
    expect(fetchMock).toHaveBeenCalled();
  });
});
