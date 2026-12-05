import { useState } from 'react';
import { Search, Filter, ChevronDown, ChevronUp, Loader2 } from 'lucide-react';
import { Button } from '../common/Button';
import { Input } from '../common/Input';
import { Spinner } from '../common/Spinner';
import { DocumentCard } from './DocumentCard';
import { useDocuments } from '../../hooks/useDocuments';
import { cn } from '../../utils/format';
import type { Document } from '../../api/types';

interface DocumentListProps {
  onDocumentSelect?: (document: Document) => void;
}

const STATUS_FILTERS = [
  { value: '', label: 'All Status' },
  { value: 'pending', label: 'Pending' },
  { value: 'parsing', label: 'Parsing' },
  { value: 'chunking', label: 'Chunking' },
  { value: 'captioning', label: 'Captioning' },
  { value: 'embedding', label: 'Embedding' },
  { value: 'indexing', label: 'Indexing' },
  { value: 'completed', label: 'Completed' },
  { value: 'failed', label: 'Failed' },
] as const;

export function DocumentList({ onDocumentSelect }: DocumentListProps) {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');

  const { data, isLoading, isError, error, refetch } = useDocuments(page, pageSize, statusFilter);

  const handleSearch = (query: string) => {
    setSearchQuery(query);
    setPage(1);
  };

  const handleStatusChange = (status: string) => {
    setStatusFilter(status);
    setPage(1);
  };

  const handleSortChange = () => {
    setSortOrder((prev) => (prev === 'asc' ? 'desc' : 'asc'));
  };

  const handlePageChange = (newPage: number) => {
    setPage(newPage);
  };

  const filteredDocuments = data?.items.filter((doc) =>
    doc.filename.toLowerCase().includes(searchQuery.toLowerCase())
  ) || [];

  const sortedDocuments = [...filteredDocuments].sort((a, b) => {
    const dateA = new Date(a.created_at).getTime();
    const dateB = new Date(b.created_at).getTime();
    return sortOrder === 'asc' ? dateA - dateB : dateB - dateA;
  });

  const totalPages = Math.ceil((data?.total || 0) / pageSize);

  if (isLoading && !data) {
    return (
      <div className="card p-8 text-center">
        <Spinner size="lg" />
        <p className="mt-4 text-surface-500">Loading documents...</p>
      </div>
    );
  }

  if (isError) {
    return (
      <div className="card p-8 text-center">
        <p className="text-red-600">Failed to load documents: {error?.message}</p>
        <Button variant="primary" onClick={() => refetch()} className="mt-4">
          Retry
        </Button>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="p-4 border-b border-surface-200">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-surface-400" />
              <Input
                placeholder="Search documents..."
                value={searchQuery}
                onChange={(e) => handleSearch(e.target.value)}
                className="w-64 pl-10"
              />
            </div>
            <select
              value={statusFilter}
              onChange={(e) => handleStatusChange(e.target.value)}
              className="input w-40"
            >
              {STATUS_FILTERS.map((filter) => (
                <option key={filter.value} value={filter.value}>
                  {filter.label}
                </option>
              ))}
            </select>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="sm"
              onClick={handleSortChange}
              aria-label={sortOrder === 'asc' ? 'Sort oldest first' : 'Sort newest first'}
            >
              {sortOrder === 'asc' ? (
                <ChevronUp className="h-4 w-4" />
              ) : (
                <ChevronDown className="h-4 w-4" />
              )}
            </Button>
          </div>
        </div>
      </div>

      {sortedDocuments.length === 0 ? (
        <div className="p-12 text-center">
          <p className="text-surface-500">
            {searchQuery || statusFilter
              ? 'No documents match your filters.'
              : 'No documents yet. Upload your first document to get started.'}
          </p>
        </div>
      ) : (
        <div className="divide-y divide-surface-200">
          {sortedDocuments.map((document) => (
            <DocumentCard
              key={document.id}
              document={document}
              onView={onDocumentSelect}
            />
          ))}
        </div>
      )}

      {totalPages > 1 && (
        <div className="p-4 border-t border-surface-200 flex items-center justify-between">
          <p className="text-sm text-surface-500">
            Page {page} of {totalPages} ({data?.total} total)
          </p>
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => handlePageChange(page - 1)}
              disabled={page === 1}
            >
              Previous
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => handlePageChange(page + 1)}
              disabled={page === totalPages}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}