import { useState } from 'react';
import { cn } from '../../utils/format';
import { FileText, Table, Image, Sigma, Copy, ExternalLink, ChevronDown, ChevronUp } from 'lucide-react';
import { Button } from '../common/Button';
import { Modal } from '../common/Modal';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import type { Citation, ModalityType } from '../../api/types';

interface EvidenceCardProps {
  citation: Citation;
  index: number;
  onViewDetails?: (citation: Citation) => void;
  onCopy?: (text: string) => void;
}

const modalityIcons = {
  text: FileText,
  table: Table,
  figure: Image,
  chart: Image,
  equation: Sigma,
} as const;

const modalityLabels = {
  text: 'Text',
  table: 'Table',
  figure: 'Figure',
  chart: 'Chart',
  equation: 'Equation',
} as const;

export function EvidenceCard({ citation, index, onViewDetails, onCopy }: EvidenceCardProps) {
  const [expanded, setExpanded] = useState(false);
  const ModalityIcon = modalityIcons[citation.modality] || FileText;

  const handleCopy = () => {
    if (onCopy) {
      onCopy(citation.text);
    }
  };

  return (
    <div className="card p-4 border-surface-200">
      <div className="flex items-start gap-3">
        <div className="flex-shrink-0 w-8 h-8 rounded-lg bg-primary-100 flex items-center justify-center flex-col">
          <ModalityIcon className="h-4 w-4 text-primary-600" />
          <span className="text-[10px] font-medium text-primary-700">{index + 1}</span>
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-2">
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 mb-1">
                <span className="badge badge-info flex items-center gap-1">
                  <ModalityIcon className="h-3 w-3" />
                  {modalityLabels[citation.modality] || citation.modality}
                </span>
                <span className="text-xs text-surface-500">{citation.document_filename}</span>
                {citation.page_number && (
                  <span className="text-xs text-surface-400">p. {citation.page_number}</span>
                )}
              </div>
              <div className="prose prose-sm max-w-none text-surface-700 line-clamp-3">
                <ReactMarkdown
                  remarkPlugins={[remarkGfm]}
                  rehypePlugins={[[rehypeKatex, { output: 'mathml' }]]}
                  components={{
                    code: ({ children, ...props }) => (
                      <code
                        {...props}
                        className="bg-surface-100 px-1 py-0.5 rounded text-sm font-mono text-primary-700"
                      >
                        {children}
                      </code>
                    ),
                  }}
                >
                  {citation.text}
                </ReactMarkdown>
              </div>
            </div>

            <div className="flex items-center gap-1">
              <Button
                variant="ghost"
                size="sm"
                onClick={handleCopy}
                aria-label="Copy text"
              >
                <Copy className="h-4 w-4" />
              </Button>
              {onViewDetails && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => onViewDetails(citation)}
                  aria-label="View details"
                >
                  <ExternalLink className="h-4 w-4" />
                </Button>
              )}
            </div>
          </div>
        </div>
      </div>

      {citation.bbox && expanded && (
        <div className="mt-3 pt-3 border-t border-surface-200">
          <p className="text-xs text-surface-500 font-medium mb-1">Bounding Box:</p>
          <p className="text-xs font-mono text-surface-600 bg-surface-100 px-2 py-1 rounded">
            x0: {citation.bbox.x0.toFixed(2)}, y0: {citation.bbox.y0.toFixed(2)}, x1: {citation.bbox.x1.toFixed(2)}, y1: {citation.bbox.y1.toFixed(2)}
          </p>
        </div>
      )}
    </div>
  );
}