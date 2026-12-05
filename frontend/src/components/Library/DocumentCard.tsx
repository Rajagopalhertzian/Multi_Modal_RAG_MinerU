import { useState } from 'react';
import { formatFileSize, formatRelativeTime, cn } from '../../utils/format';
import { FileText, Download, Trash2, AlertCircle, CheckCircle, Loader2, Clock, Eye } from 'lucide-react';
import { Button } from '../common/Button';
import { Modal, ConfirmModal } from '../common/Modal';
import { useDeleteDocument } from '../../hooks/useDocuments';
import type { Document } from '../../api/types';

interface DocumentCardProps {
  document: Document;
  onView?: (doc: Document) => void;
}

const statusConfig = {
  pending: { label: 'Pending', icon: Clock, className: 'badge-warning' },
  parsing: { label: 'Parsing', icon: Loader2, className: 'badge-processing' },
  chunking: { label: 'Chunking', icon: Loader2, className: 'badge-processing' },
  captioning: { label: 'Captioning', icon: Loader2, className: 'badge-processing' },
  embedding: { label: 'Embedding', icon: Loader2, className: 'badge-processing' },
  indexing: { label: 'Indexing', icon: Loader2, className: 'badge-processing' },
  completed: { label: 'Completed', icon: CheckCircle, className: 'badge-success' },
  failed: { label: 'Failed', icon: AlertCircle, className: 'badge-error' },
} as const;

export function DocumentCard({ document, onView }: DocumentCardProps) {
  const deleteMutation = useDeleteDocument();
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [showViewModal, setShowViewModal] = useState(false);

  const status = statusConfig[document.status] || statusConfig.pending;
  const StatusIcon = status.icon;

  const handleDelete = async () => {
    await deleteMutation.mutateAsync(document.id);
    setShowDeleteConfirm(false);
  };

  return (
    <div className="card-hover p-4">
      <div className="flex items-start gap-4">
        <div className="flex-shrink-0 w-12 h-12 rounded-lg bg-surface-100 flex items-center justify-center">
          <FileText className="h-6 w-6 text-surface-500" />
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-4">
            <div className="flex-1 min-w-0">
              <h3 className="font-medium text-surface-900 truncate">{document.filename}</h3>
              <div className="flex items-center gap-3 mt-1 text-sm text-surface-500">
                <span>{formatFileSize(document.size_bytes)}</span>
                <span>•</span>
                <span>{document.page_count ? `${document.page_count} pages` : 'Unknown pages'}</span>
                <span>•</span>
                <span>{formatRelativeTime(document.created_at)}</span>
              </div>
              {document.error_message && (
                <p className="mt-2 text-sm text-red-600 flex items-center gap-1">
                  <AlertCircle className="h-4 w-4" />
                  {document.error_message}
                </p>
              )}
            </div>

            <div className="flex items-center gap-2">
              <span className={cn('badge', status.className)}>
                <StatusIcon className="h-3 w-3 mr-1" />
                {status.label}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2 mt-3">
            {document.status === 'completed' && onView && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => onView(document)}
              >
                <Eye className="h-4 w-4" />
                View
              </Button>
            )}
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setShowViewModal(true)}
            >
              <Download className="h-4 w-4" />
              Download
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setShowDeleteConfirm(true)}
              disabled={deleteMutation.isPending}
            >
              <Trash2 className="h-4 w-4" />
              Delete
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}