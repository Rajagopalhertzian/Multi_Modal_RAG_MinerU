import { useState } from 'react';
import { cn } from '../../utils/format';
import { Copy, Check, Expand, Minimize2, Image } from 'lucide-react';
import { Button } from '../common/Button';
import { Modal } from '../common/Modal';
import 'katex/dist/katex.min.css';
import katex from 'katex';
import type { Citation } from '../../api/types';

interface FormulaRendererProps {
  citation: Citation;
}

export function FormulaRenderer({ citation }: FormulaRendererProps) {
  const [copied, setCopied] = useState(false);
  const [showModal, setShowModal] = useState(false);
  const [renderError, setRenderError] = useState<string | null>(null);

  const latex = citation.metadata?.latex as string | undefined || citation.text;
  const latexDisplay = citation.metadata?.latex_display as string | undefined;

  const handleCopy = () => {
    navigator.clipboard.writeText(latex);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const renderLatex = (latexStr: string, displayMode = false) => {
    try {
      setRenderError(null);
      return katex.renderToString(latexStr, {
        displayMode,
        throwOnError: false,
        strict: false,
        trust: true,
      });
    } catch (error) {
      setRenderError(error instanceof Error ? error.message : 'Failed to render LaTeX');
      return `<span class="text-red-500">Error: ${error instanceof Error ? error.message : 'Unknown error'}</span>`;
    }
  };

  const inlineHtml = renderLatex(latex, false);
  const displayHtml = latexDisplay ? renderLatex(latexDisplay, true) : null;

  return (
    <div className="flex-1 flex flex-col">
      <div className="p-4 border-b border-surface-200 flex items-center justify-between">
        <h3 className="font-semibold text-surface-900">Formula Renderer</h3>
        <div className="flex items-center gap-2">
          <Button variant="ghost" size="sm" onClick={handleCopy}>
            {copied ? <Check className="h-4 w-4 text-green-500" /> : <Copy className="h-4 w-4" />}
          </Button>
          <Button variant="ghost" size="sm" onClick={() => setShowModal(true)}>
            <Expand className="h-4 w-4" />
          </Button>
        </div>
      </div>

      <div className="flex-1 overflow-auto p-4 space-y-6">
        <div>
          <label className="block text-sm font-medium text-surface-700 mb-2">Inline LaTeX</label>
          <div className="bg-surface-100 rounded-lg p-4 font-mono text-sm overflow-x-auto">
            <code>{latex}</code>
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-surface-700 mb-2">Rendered (Inline)</label>
          <div
            className="bg-white border border-surface-200 rounded-lg p-4 min-h-[60px]"
            dangerouslySetInnerHTML={{ __html: inlineHtml }}
          />
        </div>

        {displayHtml && (
          <div>
            <label className="block text-sm font-medium text-surface-700 mb-2">Rendered (Display Mode)</label>
            <div
              className="bg-white border border-surface-200 rounded-lg p-4 min-h-[80px]"
              dangerouslySetInnerHTML={{ __html: displayHtml }}
            />
          </div>
        )}

        {citation.metadata?.image_url && (
          <div>
            <label className="block text-sm font-medium text-surface-700 mb-2">Rendered Image</label>
            <div className="bg-white border border-surface-200 rounded-lg p-4">
              <img
                src={citation.metadata.image_url as string}
                alt="Formula rendering"
                className="max-w-full h-auto mx-auto"
              />
            </div>
          </div>
        )}

        {renderError && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">
            <p className="font-medium">Rendering Error:</p>
            <pre className="mt-2 text-sm overflow-auto">{renderError}</pre>
          </div>
        )}
      </div>

      <Modal
        isOpen={showModal}
        onClose={() => setShowModal(false)}
        title="Formula - Fullscreen"
        size="lg"
      >
        <div className="space-y-6">
          <div>
            <label className="block text-sm font-medium text-surface-700 mb-2">LaTeX Source</label>
            <div className="bg-surface-100 rounded-lg p-4 font-mono text-sm overflow-x-auto">
              <code>{latexDisplay || latex}</code>
            </div>
          </div>
          <div>
            <label className="block text-sm font-medium text-surface-700 mb-2">Rendered (Display Mode)</label>
            <div
              className="bg-white border border-surface-200 rounded-lg p-8 min-h-[120px] text-center"
              dangerouslySetInnerHTML={{ __html: displayHtml || inlineHtml }}
            />
          </div>
        </div>
      </Modal>
    </div>
  );
}