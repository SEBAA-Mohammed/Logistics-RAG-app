import { useCallback, useEffect, useRef, useState } from "react";
import { ChatApiError, postChat } from "./api";
import type { ChatMessage, Citation, HistoryItem } from "./types";

function createId(): string {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}

function toHistory(messages: ChatMessage[]): HistoryItem[] {
  return messages.slice(-6).map((msg) => ({
    role: msg.role,
    content: msg.text,
  }));
}

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedSource, setSelectedSource] = useState<Citation | null>(null);

  const lastQuestionRef = useRef<string>("");
  const messagesRef = useRef<ChatMessage[]>([]);
  const sessionRef = useRef<number>(0);
  const abortControllerRef = useRef<AbortController | null>(null);

  messagesRef.current = messages;

  useEffect(() => {
    return () => {
      abortControllerRef.current?.abort();
    };
  }, []);

  const executeRequest = useCallback(
    async (question: string, historySource: ChatMessage[]) => {
      abortControllerRef.current?.abort();
      const controller = new AbortController();
      abortControllerRef.current = controller;
      const currentSession = sessionRef.current;

      setError(null);
      setLoading(true);
      lastQuestionRef.current = question;

      try {
        const result = await postChat(
          question,
          toHistory(historySource),
          controller.signal
        );

        if (sessionRef.current !== currentSession) {
          return;
        }

        const assistantMessage: ChatMessage = {
          id: createId(),
          role: "assistant",
          text: result.answer,
          citations: result.citations,
          grounded: result.grounded,
        };

        setMessages((prev) => [...prev, assistantMessage]);
      } catch (err) {
        if (sessionRef.current !== currentSession || controller.signal.aborted) {
          return;
        }
        const message =
          err instanceof ChatApiError
            ? err.message
            : "Something went wrong. Please try again.";
        setError(message);
      } finally {
        if (sessionRef.current === currentSession) {
          setLoading(false);
        }
      }
    },
    []
  );

  const sendMessage = useCallback(
    (rawQuestion?: string) => {
      const text = (rawQuestion ?? input).trim();
      if (!text || loading) {
        return;
      }

      const historyBeforeUser = messagesRef.current;
      const userMessage: ChatMessage = {
        id: createId(),
        role: "user",
        text,
      };

      setInput("");
      setMessages((prev) => [...prev, userMessage]);
      void executeRequest(text, historyBeforeUser);
    },
    [input, loading, executeRequest]
  );

  const retry = useCallback(() => {
    const lastQuestion = lastQuestionRef.current;
    if (!lastQuestion || loading) {
      return;
    }
    // Exclude the trailing user message from history so we don't duplicate it
    const historyWithoutCurrent = messagesRef.current.slice(0, -1);
    void executeRequest(lastQuestion, historyWithoutCurrent);
  }, [loading, executeRequest]);

  const newChat = useCallback(() => {
    sessionRef.current += 1;
    abortControllerRef.current?.abort();
    abortControllerRef.current = null;
    lastQuestionRef.current = "";
    setMessages([]);
    setInput("");
    setLoading(false);
    setError(null);
    setSelectedSource(null);
  }, []);

  const openSource = useCallback((citation: Citation) => {
    setSelectedSource(citation);
  }, []);

  const closeSource = useCallback(() => {
    setSelectedSource(null);
  }, []);

  return {
    messages,
    input,
    setInput,
    loading,
    error,
    selectedSource,
    sendMessage,
    retry,
    newChat,
    openSource,
    closeSource,
  };
}
