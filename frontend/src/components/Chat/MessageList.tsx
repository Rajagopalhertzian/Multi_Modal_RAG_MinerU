import { useRef, useEffect } from 'react';
import { MessageBubble } from './MessageBubble';
import { StreamingResponse } from './StreamingResponse';
import { Spinner } from '../common/Spinner';
import { cn } from '../../utils/format';
import type { ChatMessage, Citation } from '../../api/types';

interface MessageListProps {
  messages: ChatMessage[];
  isStreaming: boolean;
  streamingContent: string;
  streamingCitations: Citation[];
  onCitationClick?: (citation: Citation) => void;
  onCopy?: (text: string) => void;
  onFeedback?: (messageId: string, feedback: 'positive' | 'negative') => void;
  className?: string;
}

export function MessageList({
  messages,
  isStreaming,
  streamingContent,
  streamingCitations,
  onCitationClick,
  onCopy,
  onFeedback,
  className,
}: MessageListProps) {
  const endRef = useRef<HTMLDivElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isStreaming, streamingContent]);

  return (
    <div
      className={cn(
        'flex flex-col gap-4 overflow-y-auto p-4',
        className
      )}
      role="log"
      aria-live="polite"
      aria-atomic="false"
    >
      {messages.map((message, index) => (
        <MessageBubble
          key={`${message.role}-${index}-${message.content.slice(0, 20)}`}
          message={message}
          isStreaming={isStreaming && index === messages.length - 1 && message.role === 'assistant'}
          onCitationClick={onCitationClick}
          onCopy={onCopy}
          onFeedback={onFeedback}
        />
      ))}

      {isStreaming && (
        <div
          className={cn(
            'flex gap-3',
            'justify-start'
          )}
        >
          <div className="flex-shrink-0 w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center">
            <svg className="h-5 w-5 text-primary-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.734-.988-2.386l-.548-.547z" />
            </svg>
          </div>

          <div className="max-w-[80%] rounded-2xl px-4 py-3 bg-surface-100 text-surface-900 rounded-bl-md">
            <StreamingResponse
              content={streamingContent}
              isStreaming={isStreaming}
              citations={streamingCitations}
              onCitationClick={onCitationClick}
            />
          </div>
        </div>
      )}

      <div ref={endRef} />
      <div ref={messagesEndRef} />
    </div>
  );
}