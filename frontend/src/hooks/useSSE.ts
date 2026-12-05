import { useEffect, useRef, useState, useCallback } from 'react';

interface UseSSEReturn<T> {
  data: T | null;
  error: Error | null;
  isConnected: boolean;
  reconnect: () => void;
  disconnect: () => void;
}

export function useSSE<T>(
  url: string | null,
  options?: {
    onMessage?: (data: T) => void;
    onError?: (error: Error) => void;
    onOpen?: () => void;
    reconnectInterval?: number;
    maxRetries?: number;
  }
): UseSSEReturn<T> {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const eventSourceRef = useRef<EventSource | null>(null);
  const retryCountRef = useRef(0);
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout>>();

  const {
    onMessage,
    onError,
    onOpen,
    reconnectInterval = 3000,
    maxRetries = 5,
  } = options || {};

  const connect = useCallback(() => {
    if (!url) return;

    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }

    const eventSource = new EventSource(url);
    eventSourceRef.current = eventSource;

    eventSource.onopen = () => {
      setIsConnected(true);
      setError(null);
      retryCountRef.current = 0;
      onOpen?.();
    };

    eventSource.onmessage = (event) => {
      try {
        const parsed = JSON.parse(event.data) as T;
        setData(parsed);
        onMessage?.(parsed);
      } catch (err) {
        console.warn('Failed to parse SSE message:', event.data);
      }
    };

    eventSource.onerror = (err) => {
      setIsConnected(false);
      const error = new Error('EventSource connection failed');
      setError(error);
      onError?.(error);

      if (retryCountRef.current < maxRetries) {
        retryCountRef.current += 1;
        reconnectTimeoutRef.current = setTimeout(() => {
          connect();
        }, reconnectInterval * retryCountRef.current);
      }
    };
  }, [url, onMessage, onError, onOpen, reconnectInterval, maxRetries]);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
    setIsConnected(false);
  }, []);

  const reconnect = useCallback(() => {
    retryCountRef.current = 0;
    connect();
  }, [connect]);

  useEffect(() => {
    connect();
    return () => disconnect();
  }, [connect, disconnect]);

  return { data, error, isConnected, reconnect, disconnect };
}