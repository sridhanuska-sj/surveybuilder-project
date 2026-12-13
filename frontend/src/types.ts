export type RoleType = "creator" | "respondent";
export type SurveyStatus = "draft" | "published" | "closed";
export type QuestionType = "short_text" | "single_choice" | "multiple_choice" | "rating";

export interface QuestionInput {
  localId: string;
  prompt: string;
  question_type: QuestionType;
  required: boolean;
  options: string[];
}

export interface QuestionOut {
  id: string;
  position: number;
  prompt: string;
  question_type: QuestionType;
  required: boolean;
  options: string[];
}

export interface SurveySummary {
  id: string;
  title: string;
  description: string;
  category: string;
  status: SurveyStatus;
  question_count: number;
  response_count: number;
  created_at: string;
  updated_at: string;
}

export interface SurveyDetail extends SurveySummary {
  questions: QuestionOut[];
}

export interface SurveyCreatePayload {
  title: string;
  description: string;
  category: string;
  status: "draft" | "published";
  questions: Array<{
    prompt: string;
    question_type: QuestionType;
    required: boolean;
    options: string[];
  }>;
}

export interface AnswerOut {
  question_id: string;
  prompt: string;
  question_type: QuestionType;
  value: string | number | string[] | null;
}

export interface ResponseRecord {
  id: string;
  survey_id: string;
  respondent_alias: string;
  submitted_at: string;
  answers: AnswerOut[];
}

export interface QuestionAnalytics {
  question_id: string;
  prompt: string;
  question_type: QuestionType;
  required: boolean;
  answered_count: number;
  average_rating: number | null;
  rating_distribution: Record<string, number> | null;
  option_counts: Record<string, number> | null;
  text_responses: Array<{
    response_id: string;
    respondent_alias: string;
    submitted_at: string;
    text: string;
  }> | null;
}

export interface SurveyResults {
  survey: SurveyDetail;
  total_responses: number;
  question_analytics: QuestionAnalytics[];
  responses: ResponseRecord[];
}
