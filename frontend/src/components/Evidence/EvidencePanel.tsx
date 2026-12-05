import { useState, useEffect } from 'react';
import { X, ChevronLeft, ChevronRight, FileText, Table, Image, Sigma } from 'lucide-react';
import { cn } from '../../utils/format';
import { Button } from '../common/Button';
import { EvidenceCard } from './EvidenceCard';
import { TableViewer } from './TableViewer';
import { FigureViewer } from './FigureViewer';
import { FormulaRenderer } from './FormulaRenderer';
import type { Citation } from '../../api/types';

interface EvidencePanelProps {
  isOpen: boolean;
  onClose: () => void;
  citations: Citation[];
  selectedCitation?: Citation;
  onSelectCitation?: (citation: Citation) => void;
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

export function EvidencePanel({
  isOpen,
  onClose,
  citations,
  selectedCitation,
  onSelectCitation,
}: EvidencePanelProps) {
  const [activeTab, setActiveTab] = useState<'all' | 'text' | 'table' | 'figure' | 'chart' | 'equation'>('all');
  const [detailCitation, setDetailCitation] = useState<Citation | null>(null);
  const [detailView, setDetailView] = useState<'card' | 'full'>('card');

  const filteredCitations = citations.filter((c) => {
    if (activeTab === 'all') return true;
    return c.modality === activeTab;
  });

  const modalityCounts = citations.reduce((acc, c) => {
    acc[c.modality] = (acc[c.modality] || 0) + 1;
    return acc;
  }, {} as Record<string, number>);

  const tabs = [
    { id: 'all', label: 'All', count: citations.length },
    { id: 'text', label: 'Text', count: modalityCounts.text || 0 },
    { id: 'table', label: 'Tables', count: modalityCounts.table || 0 },
    { id: 'figure', label: 'Figures', count: (modalityCounts.figure || 0) + (modalityCounts.chart || 0) },
    { id: 'equation', label: 'Equations', count: modalityCounts.equation || 0 },
  ] as const;

  useEffect(() => {
    if (selectedCitation && !detailCitation) {
      setDetailCitation(selectedCitation);
    }
  }, [selectedCitation, detailCitation]);

  const handleKeyDown = (e: KeyboardEvent) => {
    if (e.key === 'Escape') {
      if (detailView === 'full') {
        setDetailView('card');
        setDetailCitation(null);
      } else {
        onClose();
      }
    }
  };

  useEffect(() => {
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onClose, detailView]);

  const handleCitationClick = (citation: Citation) => {
    setDetailCitation(citation);
    setDetailView('card');
    onSelectCitation?.(citation);
  };

  const handleDetailView = (citation: Citation) => {
    setDetailCitation(citation);
    setDetailView('full');
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex flex-row-reverse">
      <div
        className="absolute inset-0 bg-black/50 backdrop-blur-sm animate-fade-in"
        onClick={onClose}
        aria-hidden="true"
      />
      <div
        className="relative w-full max-w-4xl h-full bg-white shadow-xl animate-slide-in flex flex-col"
        role="dialog"
        aria-modal="true"
        aria-label="Evidence Panel"
      >
        <div className="flex items-center justify-between p-4 border-b border-surface-200 sticky top-0 bg-white z-10">
          <div className="flex items-center gap-2">
            <h2 className="text-lg font-semibold text-surface-900">Evidence</h2>
            <span className="badge badge-info">{citations.length} source{citations.length !== 1 ? 's' : ''}</span>
          </div>
          <Button variant="ghost" size="sm" onClick={onClose} aria-label="Close evidence panel">
            <X className="h-5 w-5" />
          </Button>
        </div>

        <div className="flex-1 overflow-hidden flex flex-col">
          <div className="border-b border-surface-200 sticky top-[56px] bg-white z-10">
            <nav className="flex overflow-x-auto scrollbar-thin -mb-px" role="tablist">
              {tabs.map((tab) => (
                <button
                  key={tab.id}
                  role="tab"
                  aria-selected={activeTab === tab.id}
                  onClick={() => setActiveTab(tab.id as typeof activeTab)}
                  className={cn(
                    'px-4 py-2 text-sm font-medium border-b-2 whitespace-nowrap transition-colors',
                    activeTab === tab.id
                      ? 'border-primary-500 text-primary-600'
                      : 'border-transparent text-surface-500 hover:text-surface-700'
                  )}
                >
                  <span className="flex items-center gap-1">
                    {tab.label}
                    {tab.count > 0 && (
                      <span className="bg-surface-100 text-surface-600 px-1.5 py-0.5 rounded text-xs">
                        {tab.count}
                      </span>
                    )}
                  </span>
                </button>
              ))}
            </nav>
          </div>

          {detailCitation && detailView === 'full' ? (
            <div className="flex-1 overflow-auto p-4">
              <div className="flex items-center justify-between mb-4">
                <Button variant="ghost" size="sm" onClick={() => setDetailView('card')}>
                  <ChevronLeft className="h-4 w-4" />
                  Back
                </Button>
                <span className="text-sm text-surface-500">
                  Source {citations.findIndex((c) => c.chunk_id === detailCitation.chunk_id) + 1} of {citations.length}
                </span>
                <Button variant="ghost" size="sm" onClick={() => {
                  const idx = citations.findIndex((c) => c.chunk_id === detailCitation.chunk_id);
                  if (idx > 0) setDetailCitation(citations[idx - 1]);
                }} disabled={citations.findIndex((c) => c.chunk_id === detailCitation.chunk_id) === 0}>
                  <ChevronLeft className="h-4 w-4" />
                </Button>
                <Button variant="ghost" size="sm" onClick={() => {
                  const idx = citations.findIndex((c) => c.chunk_id === detailCitation.chunk_id);
                  if (idx < citations.length - 1) setDetailCitation(citations[idx + 1]);
                }} disabled={citations.findIndex((c) => c.chunk_id === detailCitation.chunk_id) === citations.length - 1}>
                  <ChevronRight className="h-4 w-4" />
                </Button>
              </div>
              {renderDetailView(detailCitation)}
            </div>
          ) : (
            <div className="flex-1 overflow-y-auto p-4 space-y-3">
              {filteredCitations.length === 0 ? (
                <div className="text-center py-12 text-surface-500">
                  <p>No {activeTab === 'all' ? 'citations' : activeTab} found</p>
                </div>
              ) : (
                filteredCitations.map((citation, index) => (
                  <EvidenceCard
                    key={citation.chunk_id}
                    citation={citation}
                    index={citations.findIndex((c) => c.chunk_id === citation.chunk_id)}
                    onViewDetails={() => handleDetailView(citation)}
                  />
                ))
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function renderDetailView(citation: Citation) {
  switch (citation.modality) {
    case 'table':
      return <TableViewer citation={citation} />;
    case 'figure':
    case 'chart':
      return <FigureViewer citation={citation} />;
    case 'equation':
      return <FormulaRenderer citation={citation} />;
    default:
      return (
        <div className="prose prose-sm max-w-none">
          <h4 className="font-medium text-surface-900 mb-2">Text Content</h4>
          <p className="whitespace-pre-wrap text-surface-700">{citation.text}</p>
          {citation.metadata && (
            <details className="mt-4">
              <summary className="text-sm font-medium text-surface-600 cursor-pointer">Metadata</summary>
              <pre className="mt-2 text-xs bg-surface-100 p-4 rounded overflow-auto">
                {JSON.stringify(citation.metadata, null, 2)}
              </pre>
            </details>
          )}
        </div>
      );
  }
}