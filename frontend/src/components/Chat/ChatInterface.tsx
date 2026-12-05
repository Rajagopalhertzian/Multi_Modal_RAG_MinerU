import { useState, useRef, useEffect, useCallback } from 'react';
import { Send, Mic, Paperclip, X, Loader2 } from 'lucide-react';
import { Button } from '../common/Button';
import { Input, Textarea } from '../common/Input';
import { MessageList } from './MessageList';
import { Spinner } from '../common/Spinner';
import { useChat } from '../../hooks/useChat';
import { useDocuments } from '../../hooks/useDocuments';
import { cn } from '../../utils/format';
import type { ChatMessage, Citation } from '../../api/types';

interface ChatInterfaceProps {
  selectedCollectionIds?: string[];
}

export function ChatInterface({ selectedCollectionIds = [] }: ChatInterfaceProps) {
  const {
    messages,
    isStreaming,
    error,
    sendMessage,
    stopStreaming,
    clearMessages,
    retryLastMessage,
  } = useChat();

  const [inputValue, setInputValue] = useState('');
  const [showCollections, setShowCollections] = useState(false);
  const [streamingContent, setStreamingContent] = useState('');
  const [streamingCitations, setStreamingCitations] = useState<Citation[]>([]);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const { data: collections } = useDocuments(1, 100, 'completed');

  const handleSend = useCallback(() => {
    if (!inputValue.trim() || isStreaming) return;

    const query = inputValue.trim();
    setInputValue('');
    setStreamingContent('');
    setStreamingCitations([]);

    sendMessage({
      query,
      collection_ids: selectedCollectionIds.length > 0 ? selectedCollectionIds : undefined,
    });
  }, [inputValue, isStreaming, sendMessage, selectedCollectionIds]);

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInputValue(e.target.value);
    // Auto-resize textarea
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 200)}px`;
    }
  };

  const handleCitationClick = (citation: Citation) => {
    // This will be handled by the parent to open the evidence panel
    window.dispatchEvent(new CustomEvent('citation-click', { detail: citation }));
  };

  const handleCopy = (text: string) => {
    navigator.clipboard.writeText(text);
  };

  const handleFeedback = (messageId: string, feedback: 'positive' | 'negative') => {
    console.log('Feedback:', messageId, feedback);
  };

  return (
    <div className="flex flex-col h-full bg-white rounded-xl border border-surface-200">
      <div className="p-4 border-b border-surface-200 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-surface-900">Chat</h2>
        <div className="flex items-center gap-2">
          {selectedCollectionIds.length > 0 && (
            <button
              onClick={() => setShowCollections(!showCollections)}
              className="btn-secondary text-xs px-2 py-1"
            >
              {selectedCollectionIds.length} collection{selectedCollectionIds.length > 1 ? 's' : ''} selected
            </button>
          )}
          <Button variant="ghost" size="sm" onClick={clearMessages} disabled={messages.length === 0}>
            <X className="h-4 w-4" />
            Clear
          </Button>
        </div>
      </div>

      {showCollections && collections?.items && (
        <div className="px-4 py-2 border-b border-surface-200 bg-surface-50">
          <p className="text-xs font-medium text-surface-500 mb-2">Filter by collection:</p>
          <div className="flex flex-wrap gap-2">
            {collections.items.map((collection) => (
              <label
                key={collection.id}
                className="flex items-center gap-1 px-2 py-1 rounded bg-white border border-surface-200 text-sm cursor-pointer hover:border-primary-300"
              >
                <input
                  type="checkbox"
                  checked={selectedCollectionIds.includes(collection.id)}
                  onChange={(e) => {
                    if (e.target.checked) {
                      // This would need to be handled by parent state
                    }
                  }}
                  className="rounded border-surface-300 text-primary-600 focus:ring-primary-500"
                />
                <span className="truncate max-w-[150px]">{collection.name}</span>
              </label>
            ))}
          </div>
        </div>
      )}

      <div className="flex-1 overflow-hidden">
        <MessageList
          messages={messages}
          isStreaming={isStreaming}
          streamingContent={streamingContent}
          streamingCitations={streamingCitations}
          onCitationClick={handleCitationClick}
          onCopy={handleCopy}
          onFeedback={handleFeedback}
        />
      </div>

      {error && (
        <div className="p-4 border-t border-surface-200 bg-red-50">
          <p className="text-sm text-red-600 flex items-center gap-2">
            <span className="flex-shrink-0">⚠</span>
            {error}
            <Button variant="ghost" size="sm" onClick={retryLastMessage} className="ml-auto">
              Retry
            </Button>
          </p>
        </div>
      )}

      <div className="p-4 border-t border-surface-200 bg-surface-50">
        <div className="flex items-end gap-2">
          <div className="flex-1 relative">
            <textarea
              ref={textareaRef}
              value={inputValue}
              onChange={handleInputChange}
              onKeyDown={handleKeyDown}
              placeholder="Ask a question... (Shift+Enter for new line)"
              rows={1}
              className="w-full resize-none pr-12"
              style={{ minHeight: '44px', maxHeight: '200px' }}
              disabled={isStreaming}
              aria-label="Chat input"
            />
          </div>
          <div className="flex items-center gap-1">
            <Button
              variant="ghost"
              size="sm"
              disabled={isStreaming}
              aria-label="Attach file"
            >
              <Paperclip className="h-5 w-5" />
            </Button>
            <Button
              variant="ghost"
              size="sm"
              disabled={isStreaming}
              aria-label="Voice input"
            >
              <Mic className="h-5 w-5" />
            </Button>
            {isStreaming ? (
              <Button variant="secondary" size="sm" onClick={stopStreaming}>
                <Loader2 className="h-5 w-5 animate-spin" />
              </Button>
            ) : (
              <Button
                variant="primary"
                size="sm"
                onClick={handleSend}
                disabled={!inputValue.trim()}
                aria-label="Send message"
              >
                <Send className="h-5 w-5" />
              </Button>
            )}
          </div>
        </div>
        <p className="text-xs text-surface-400 text-center mt-2">
          Press Enter to send, Shift+Enter for new line
        </p>
      </div>
    </div>
  );
}