import { useState } from 'react';
import { formatDate, cn } from '../../utils/format';
import { Copy, Check, CheckCheck, Loader2, ThumbsUp, ThumbsDown, Flag } from 'lucide-react';
import { Button } from '../common/Button';
import { Modal } from '../common/Modal';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import type { ChatMessage, Citation } from '../../api/types';

interface MessageBubbleProps {
  message: ChatMessage;
  isStreaming?: boolean;
  onCitationClick?: (citation: Citation) => void;
  onCopy?: (text: string) => void;
  onFeedback?: (messageId: string, feedback: 'positive' | 'negative') => void;
}

export function MessageBubble({
  message,
  isStreaming = false,
  onCitationClick,
  onCopy,
  onFeedback,
}: MessageBubbleProps) {
  const [showFeedback, setShowFeedback] = useState(false);
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    if (onCopy) {
      onCopy(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleFeedback = (feedback: 'positive' | 'negative') => {
    if (onFeedback) {
      // Generate a simple ID for the message
      const messageId = message.content.slice(0, 50);
      onFeedback(messageId, feedback);
    }
    setShowFeedback(false);
  };

  return (
    <div
      className={cn(
        'flex gap-3',
        message.role === 'user' ? 'justify-end' : 'justify-start'
      )}
    >
      {message.role === 'assistant' && (
        <div className="flex-shrink-0 w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center">
          <svg className="h-5 w-5 text-primary-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.734-.988-2.386l-.548-.547z" />
          </svg>
        </div>
      )}

      <div
        className={cn(
          'max-w-[80%] rounded-2xl px-4 py-3',
          message.role === 'user'
            ? 'bg-primary-600 text-white rounded-br-md'
            : 'bg-surface-100 text-surface-900 rounded-bl-md'
        )}
      >
        <div className="prose prose-sm max-w-none">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            rehypePlugins={[[rehypeKatex, { output: 'mathml' }]]}
            components={{
              code: ({ node, children, ...props }) => {
                const isInline = !node.lang;
                if (isInline) {
                  return (
                    <code
                      {...props}
                      className={cn(
                        'bg-surface-200 px-1.5 py-0.5 rounded text-sm font-mono',
                        message.role === 'user' && 'bg-primary-700'
                      )}
                    >
                      {children}
                    </code>
                  );
                }
                return (
                  <pre {...props} className="bg-surface-900 rounded-lg p-4 overflow-x-auto">
                    <code className="text-surface-100 font-mono text-sm">{children}</code>
                  </pre>
                );
              },
            }}
          >
            {message.content}
          </ReactMarkdown>
        </div>

        {message.citations && message.citations.length > 0 && (
          <div className="mt-3 pt-3 border-t border-surface-200/50">
            <p className="text-xs font-medium text-surface-500 mb-2">Sources:</p>
            <div className="flex flex-wrap gap-1">
              {message.citations.map((citation, index) => (
                <button
                  key={`${citation.chunk_id}-${index}`}
                  onClick={() => onCitationClick?.(citation)}
                  className={cn(
                    'inline-flex items-center gap-1 px-2 py-1 rounded text-xs font-medium transition-colors',
                    message.role === 'user'
                      ? 'bg-primary-700 text-white hover:bg-primary-800'
                      : 'bg-surface-200 text-surface-700 hover:bg-surface-300'
                  )}
                  title={`${citation.document_filename}, page ${citation.page_number || 'N/A'}`
                >
                  [{index + 1}]
                </button>
              ))}
            </div>
          </div>
        )}

        <div className="flex items-center gap-2 mt-3">
          <span className="text-xs text-surface-500">
            {formatDate(new Date().toISOString())}
          </span>
          {message.role === 'assistant' && !isStreaming && (
            <div className="flex items-center gap-1 ml-auto">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => handleFeedback('positive')}
                aria-label="Helpful"
              >
                <ThumbsUp className="h-4 w-4" />
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => handleFeedback('negative')}
                aria-label="Not helpful"
              >
                <ThumbsDown className="h-4 w-4" />
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={handleCopy}
                aria-label={copied ? 'Copied!' : 'Copy'}
              >
                {copied ? <CheckCheck className="h-4 w-4 text-green-500" /> : <Copy className="h-4 w-4" />}
              </Button>
            </div>
          )}
        </div>
      </div>

      {message.role === 'user' && (
        <div className="flex-shrink-0 w-8 h-8 rounded-full bg-surface-100 flex items-center justify-center">
          <svg className="h-5 w-5 text-surface-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
          </svg>
        </div>
      )}
    </div>
  );
}