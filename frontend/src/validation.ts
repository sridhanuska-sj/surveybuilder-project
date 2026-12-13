import type { QuestionInput, QuestionOut } from "./types";

const EMAIL_LIKE_RE = /[^\s@]+@[^\s@]+\.[^\s@]+/;

export interface BuilderValidationResult {
  valid: boolean;
  formErrors: {
    title?: string;
    category?: string;
    description?: string;
    questions?: string;
  };
  questionErrors: Record<string, string>;
}

export function validateSurveyDraft(
  title: string,
  description: string,
  category: string,
  questions: QuestionInput[]
): BuilderValidationResult {
  const formErrors: BuilderValidationResult["formErrors"] = {};
  const questionErrors: Record<string, string> = {};

  const cleanTitle = title.trim();
  if (cleanTitle.length < 3 || cleanTitle.length > 120) {
    formErrors.title = "Title must be between 3 and 120 characters.";
  }

  const cleanCategory = category.trim();
  if (cleanCategory.length < 2 || cleanCategory.length > 50) {
    formErrors.category = "Category must be between 2 and 50 characters.";
  }

  if (description.trim().length > 500) {
    formErrors.description = "Description must be 500 characters or fewer.";
  }

  if (questions.length < 1 || questions.length > 10) {
    formErrors.questions = "A short survey must include between 1 and 10 questions.";
  }

  for (const q of questions) {
    const prompt = q.prompt.trim();
    if (prompt.length < 3 || prompt.length > 240) {
      questionErrors[q.localId] = "Question prompt must be 3 to 240 characters.";
      continue;
    }

    if (q.question_type === "single_choice" || q.question_type === "multiple_choice") {
      const cleanedOpts = q.options.map((o) => o.trim()).filter(Boolean);
      if (cleanedOpts.length < 2) {
        questionErrors[q.localId] = "Choice questions require at least 2 non-empty options.";
        continue;
      }
      if (cleanedOpts.length > 8) {
        questionErrors[q.localId] = "Choice questions support at most 8 options.";
        continue;
      }
      const unique = new Set(cleanedOpts.map((o) => o.toLowerCase()));
      if (unique.size !== cleanedOpts.length) {
        questionErrors[q.localId] = "Choice options must be distinct.";
        continue;
      }
      if (cleanedOpts.some((o) => o.length > 100)) {
        questionErrors[q.localId] = "Each option must be 100 characters or fewer.";
      }
    }
  }

  return {
    valid: Object.keys(formErrors).length === 0 && Object.keys(questionErrors).length === 0,
    formErrors,
    questionErrors,
  };
}

export interface ResponseValidationResult {
  valid: boolean;
  aliasError?: string;
  fieldErrors: Record<string, string>;
}

export function validateSurveyResponse(
  alias: string,
  questions: QuestionOut[],
  answers: Record<string, string | number | string[] | null>
): ResponseValidationResult {
  let aliasError: string | undefined;
  const fieldErrors: Record<string, string> = {};

  const trimmedAlias = alias.trim();
  if (trimmedAlias.length > 60) {
    aliasError = "Handle must be 60 characters or fewer.";
  } else if (EMAIL_LIKE_RE.test(trimmedAlias)) {
    aliasError = "Do not enter real email addresses; use a fictional handle like 'desk-14'.";
  }

  for (const q of questions) {
    const val = answers[q.id];
    if (q.question_type === "short_text") {
      const text = typeof val === "string" ? val.trim() : "";
      if (q.required && !text) {
        fieldErrors[q.id] = "This question requires a response.";
      } else if (text.length > 500) {
        fieldErrors[q.id] = "Text response must be 500 characters or fewer.";
      }
    } else if (q.question_type === "rating") {
      if (val === null || val === undefined || val === "") {
        if (q.required) {
          fieldErrors[q.id] = "Please select a rating from 1 to 5.";
        }
      } else if (typeof val !== "number" || val < 1 || val > 5) {
        fieldErrors[q.id] = "Rating must be between 1 and 5.";
      }
    } else if (q.question_type === "single_choice") {
      const choice = typeof val === "string" ? val : "";
      if (q.required && !choice) {
        fieldErrors[q.id] = "Please select one option.";
      } else if (choice && !q.options.includes(choice)) {
        fieldErrors[q.id] = "Selected option is invalid.";
      }
    } else if (q.question_type === "multiple_choice") {
      const list = Array.isArray(val) ? val : [];
      if (q.required && list.length === 0) {
        fieldErrors[q.id] = "Please select at least one option.";
      } else if (list.some((item) => !q.options.includes(item))) {
        fieldErrors[q.id] = "One or more selected options are invalid.";
      }
    }
  }

  return {
    valid: !aliasError && Object.keys(fieldErrors).length === 0,
    aliasError,
    fieldErrors,
  };
}
