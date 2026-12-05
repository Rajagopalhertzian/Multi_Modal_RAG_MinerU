import { useCallback, useRef, useState } from 'react';
import { api } from '../api/client';
import type { ChatRequest, ChatMessage, SSEEvent, Citation } from '../api/types';

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

  const sendMessage = useCallback(
    async (request: ChatRequest) => {
      setError(null);
      setIsStreaming(true);

      const userMessage: ChatMessage = {
        role: 'user',
        content: request.query,
      };

      setMessages((prev) => [...prev, userMessage]);

      abortControllerRef.current = new AbortController();

      try {
        let assistantContent = '';
        let assistantCitations: Citation[] = [];
        let messageId = Date.now().toString();

        const assistantMessage: ChatMessage = {
          role: 'assistant',
          content: '',
          citations: [],
        };

        setMessages((prev) => [...prev, assistantMessage]);

        for await (const event of api.chatStream(request)) {
          if (abortControllerRef.current?.signal.aborted) break;

          switch (event.type) {
            case 'token':
              assistantContent += event.data as string;
              setMessages((prev) =>
                prev.map((msg, idx) =>
                  idx === prev.length - 1
                    ? { ...msg, content: assistantContent }
                    : msg
                )
              );
              break;

            case 'citation':
              assistantCitations.push(event.data as Citation);
              setMessages((prev) =>
                prev.map((msg, idx) =>
                  idx === prev.length - 1
                    ? { ...msg, citations: assistantCitations }
                    : msg
                )
              );
              break;

            case 'done':
              setIsStreaming(false);
              return;

            case 'error':
              throw new Error(event.data as string);
          }
        }
      } catch (err) {
        if (err instanceof Error && err.name !== 'AbortError') {
          setError(err.message);
          setMessages((prev) =>
            prev.map((msg, idx) =>
              idx === prev.length - 1 && msg.role === 'assistant'
                ? { ...msg, content: `Error: ${err.message}` }
                : msg
            )
          );
        }
        setIsStreaming(false);
      }
    },
    []
  );

  const stopStreaming = useCallback(() => {
    abortControllerRef.current?.abort();
    setIsStreaming(false);
  }, []);

  const clearMessages = useCallback(() => {
    setMessages([]);
    setError(null);
  }, []);

  const retryLastMessage = useCallback(() => {
    const lastUserMessage = [...messages].reverse().find((m) => m.role === 'user');
    if (lastUserMessage) {
      const messagesBeforeLastUser = messages.slice(0, messages.lastIndexOf(lastUserMessage));
      setMessages(messagesBeforeLastUser);
      sendMessage({ query: lastUserMessage.content });
    }
  }, [messages, sendMessage]);

  return {
    messages,
    isStreaming,
    error,
    sendMessage,
    stopStreaming,
    clearMessages,
    retryLastMessage,
    setMessages,
  };
}