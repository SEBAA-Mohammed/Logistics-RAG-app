import Constants from "expo-constants";
import type { ChatRequest, ChatResponse, Citation, HistoryItem } from "./types";

const DEFAULT_API_URL = "http://192.168.1.105:8000";
const REQUEST_TIMEOUT_MS = 30_000;

export function getApiUrl(): string {
  const extraUrl = Constants.expoConfig?.extra?.apiUrl as string | undefined;
  const envUrl = process.env.EXPO_PUBLIC_API_URL;
  const raw = extraUrl || envUrl || DEFAULT_API_URL;
  return raw.replace(/\/+$/, "");
}

export type ApiErrorCode =
  | "network"
  | "timeout"
  | "validation"
  | "unavailable"
  | "unknown";

export class ChatApiError extends Error {
  readonly code: ApiErrorCode;
  readonly status?: number;

  constructor(code: ApiErrorCode, message: string, status?: number) {
    super(message);
    this.name = "ChatApiError";
    this.code = code;
    this.status = status;
  }
}

function mapStatusToError(status: number): ChatApiError {
  if (status === 422) {
    return new ChatApiError(
      "validation",
      "Your question could not be processed. Please rephrase and try again.",
      status
    );
  }
  if (status === 503) {
    return new ChatApiError(
      "unavailable",
      "The assistant service is temporarily unavailable. Please try again shortly.",
      status
    );
  }
  return new ChatApiError(
    "unknown",
    "Something went wrong. Please try again.",
    status
  );
}

function normalizeCitation(raw: Partial<Citation>): Citation {
  return {
    id: raw.id,
    title: raw.title ?? "Untitled source",
    reference: raw.reference ?? "",
    page: raw.page ?? null,
    jurisdiction: raw.jurisdiction ?? "INT",
    snippet: raw.snippet ?? "",
  };
}

interface RawChatResponse {
  answer?: string;
  text?: string;
  citations?: Partial<Citation>[];
  grounded?: boolean;
}

export async function postChat(
  question: string,
  history: HistoryItem[],
  externalSignal?: AbortSignal
): Promise<ChatResponse> {
  const controller = new AbortController();
  let timedOut = false;

  const timeoutId = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, REQUEST_TIMEOUT_MS);

  const onExternalAbort = () => controller.abort();
  if (externalSignal) {
    if (externalSignal.aborted) {
      clearTimeout(timeoutId);
      throw new ChatApiError("unknown", "Request was cancelled.");
    }
    externalSignal.addEventListener("abort", onExternalAbort, { once: true });
  }

  const payload: ChatRequest = {
    question,
    history: history.slice(-6),
  };

  try {
    const response = await fetch(`${getApiUrl()}/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });

    if (!response.ok) {
      throw mapStatusToError(response.status);
    }

    const data = (await response.json()) as RawChatResponse;
    const answer = typeof data.answer === "string" ? data.answer : data.text ?? "";
    const citations = Array.isArray(data.citations)
      ? data.citations.map(normalizeCitation)
      : [];
    const grounded = data.grounded !== false;

    return {
      answer,
      citations,
      grounded,
    };
  } catch (err) {
    if (err instanceof ChatApiError) {
      throw err;
    }
    if (timedOut) {
      throw new ChatApiError(
        "timeout",
        "The request timed out after 30 seconds. Please try again."
      );
    }
    if (err instanceof Error && err.name === "AbortError") {
      throw new ChatApiError("unknown", "Request was cancelled.");
    }
    throw new ChatApiError(
      "network",
      "Unable to reach the server. Check your connection and try again."
    );
  } finally {
    clearTimeout(timeoutId);
    externalSignal?.removeEventListener("abort", onExternalAbort);
  }
}
