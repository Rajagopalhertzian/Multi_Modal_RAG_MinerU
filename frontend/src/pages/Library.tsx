import { useState } from 'react';
import { Plus, Search, Filter, ChevronDown, Upload } from 'lucide-react';
import { DocumentList } from '../components/Library/DocumentList';
import { UploadDropzone } from '../components/Library/UploadDropzone';
import { Button } from '../components/common/Button';
import { Modal } from '../components/common/Modal';
import { cn } from '../utils/format';
import { formatFileSize, formatDate } from '../utils/format';

export function Library() {
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [selectedDocument, setSelectedDocument] = useState<any>(null);

  const handleUploadComplete = () => {
    setShowUploadModal(false);
  };

  const handleDocumentSelect = (document: any) => {
    setSelectedDocument(document);
  };

  return (
    <div className="h-full flex flex-col">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-surface-900">Library</h1>
          <p className="text-surface-500 mt-1">Manage your documents and collections</p>
        </div>
        <Button
          variant="primary"
          onClick={() => setShowUploadModal(true)}
          className="gap-2"
        >
          <Upload className="h-4 w-4" />
          Upload Documents
        </Button>
      </div>

      <div className="flex-1 overflow-hidden">
        <DocumentList onDocumentSelect={handleDocumentSelect} />
      </div>

      <Modal
        isOpen={showUploadModal}
        onClose={() => setShowUploadModal(false)}
        title="Upload Documents"
        size="lg"
      >
        <UploadDropzone onUploadComplete={handleUploadComplete} />
      </Modal>

      {selectedDocument && (
        <DocumentDetailModal
          document={selectedDocument}
          onClose={() => setSelectedDocument(null)}
        />
      )}
    </div>
  );
}

function DocumentDetailModal({ document, onClose }: { document: any; onClose: () => void }) {
  return (
    <Modal
      isOpen={true}
      onClose={onClose}
      title={document.filename}
      size="lg"
    >
      <div className="space-y-6">
        <div className="grid grid-cols-2 gap-4">
          <div>
            <p className="text-sm text-surface-500">Status</p>
            <p className="font-medium capitalize">{document.status}</p>
          </div>
          <div>
            <p className="text-sm text-surface-500">Size</p>
            <p className="font-medium">
              {formatFileSize(document.size_bytes)}
            </p>
          </div>
          <div>
            <p className="text-sm text-surface-500">Pages</p>
            <p className="font-medium">{document.page_count || 'Unknown'}</p>
          </div>
          <div>
            <p className="text-sm text-surface-500">Uploaded</p>
            <p className="font-medium">{formatDate(document.created_at)}</p>
          </div>
        </div>

        {document.error_message && (
          <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
            <p className="text-sm font-medium text-red-700">Error</p>
            <p className="text-sm text-red-600 mt-1">{document.error_message}</p>
          </div>
        )}

        <div className="flex justify-end gap-3 pt-4 border-t">
          <Button variant="secondary" onClick={onClose}>
            Close
          </Button>
        </div>
      </div>
    </Modal>
  );
}