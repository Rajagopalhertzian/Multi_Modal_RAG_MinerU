import { create } from 'zustand';
import type { Citation } from '../api/types';

interface UIState {
  evidencePanelOpen: boolean;
  selectedCitation: Citation | null;
  openEvidencePanel: (citations: Citation[], selectedCitation?: Citation) => void;
  closeEvidencePanel: () => void;
  selectCitation: (citation: Citation) => void;
  sidebarOpen: boolean;
  toggleSidebar: () => void;
  setSidebarOpen: (open: boolean) => void;
}

export const useUIStore = create<UIState>((set) => ({
  evidencePanelOpen: false,
  selectedCitation: null,
  sidebarOpen: true,

  openEvidencePanel: (citations, selectedCitation) => {
    set({
      evidencePanelOpen: true,
      selectedCitation: selectedCitation || citations[0] || null,
    });
  },

  closeEvidencePanel: () => {
    set({ evidencePanelOpen: false, selectedCitation: null });
  },

  selectCitation: (citation) => {
    set({ selectedCitation: citation });
  },

  toggleSidebar: () => {
    set((state) => ({ sidebarOpen: !state.sidebarOpen }));
  },

  setSidebarOpen: (open) => {
    set({ sidebarOpen: open });
  },
}));