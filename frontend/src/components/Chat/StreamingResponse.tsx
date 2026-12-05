import { cn } from '../../utils/format';

interface StreamingResponseProps {
  content: string;
  isStreaming: boolean;
  citations?: Array<{
    chunk_id: string;
    document_id: string;
    document_filename: string;
    modality: string;
    text: string;
    page_number: number | null;
    bbox: { x0: number; y0: number; x1: number; y1: number } | null;
  }>;
  onCitationClick?: (citation: any) => void;
}

export function StreamingResponse({
  content,
  isStreaming,
  citations,
  onCitationClick,
}: StreamingResponseProps) {
  return (
    <div className="prose prose-sm max-w-none">
      <div className="whitespace-pre-wrap">
        {content}
        {isStreaming && <span className="streaming-cursor" aria-hidden="true" />}
      </div>

      {citations && citations.length > 0 && (
        <div className="mt-3 pt-3 border-t border-surface-200/50">
          <p className="text-xs font-medium text-surface-500 mb-2">Sources:</p>
          <div className="flex flex-wrap gap-1">
            {citations.map((citation, index) => (
              <button
                key={`${citation.chunk_id}-${index}`}
                onClick={() => onCitationClick?.(citation)}
                className={cn(
                  'inline-flex items-center gap-1 px-2 py-1 rounded text-xs font-medium transition-colors',
                  'bg-surface-200 text-surface-700 hover:bg-surface-300'
                )}
                title={`${citation.document_filename}, page ${citation.page_number || 'N/A'}`
              >
                [{index + 1}]
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}