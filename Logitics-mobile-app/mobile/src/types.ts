export type ChatRole = "user" | "assistant";

export interface Citation {
  id?: string;
  title: string;
  reference: string;
  page?: number | string | null;
  jurisdiction: string;
  snippet: string;
}

export interface ChatMessage {
  id: string;
  role: ChatRole;
  text: string;
  citations?: Citation[];
  grounded?: boolean;
}

export interface HistoryItem {
  role: ChatRole;
  content: string;
}

export interface ChatRequest {
  question: string;
  history: HistoryItem[];
}

export interface ChatResponse {
  answer: string;
  citations: Citation[];
  grounded: boolean;
}

export type SuggestionIconName = "document" | "container" | "truck" | "hazard";

export interface SuggestionItem {
  icon: SuggestionIconName;
  text: string;
}
