import { useState } from 'react';
import { ChatInterface } from '../components/Chat/ChatInterface';
import { EvidencePanel } from '../components/Evidence/EvidencePanel';
import { useUIStore } from '../stores/uiStore';
import type { Citation } from '../api/types';

export function Chat() {
  const { evidencePanelOpen, selectedCitation, closeEvidencePanel, selectCitation } = useUIStore();
  const [citations, setCitations] = useState<Citation[]>([]);

  const handleCitationClick = (citation: Citation) => {
    selectCitation(citation);
    setCitations((prev) => {
      if (!prev.some((c) => c.chunk_id === citation.chunk_id)) {
        return [...prev, citation];
      }
      return prev;
    });
  };

  return (
    <div className="h-full flex flex-col">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-surface-900">Chat</h1>
          <p className="text-surface-500 mt-1">Ask questions about your documents</p>
        </div>
      </div>

      <div className="flex-1 overflow-hidden">
        <ChatInterface
          onCitationClick={handleCitationClick}
        />
      </div>

      <EvidencePanel
        isOpen={evidencePanelOpen}
        onClose={closeEvidencePanel}
        citations={citations}
        selectedCitation={selectedCitation}
        onSelectCitation={selectCitation}
      />
    </div>
  );
}