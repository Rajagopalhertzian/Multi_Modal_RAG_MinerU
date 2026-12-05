import { useState, useMemo } from 'react';
import { cn } from '../../utils/format';
import { Download, Search, ChevronLeft, ChevronRight, Minimize2, Maximize2 } from 'lucide-react';
import { Button } from '../common/Button';
import { Input } from '../common/Input';
import type { Citation } from '../../api/types';

interface TableData {
  headers: string[];
  rows: string[][];
  markdown?: string;
}

function parseMarkdownTable(markdown: string): TableData | null {
  const lines = markdown.trim().split('\n');
  if (lines.length < 3) return null;

  const headerLine = lines[0];
  const separatorLine = lines[1];
  const rowLines = lines.slice(2);

  if (!separatorLine.includes('|') || !separatorLine.includes('---')) return null;

  const headers = headerLine
    .split('|')
    .map((h) => h.trim())
    .filter((h) => h.length > 0);

  const rows = rowLines
    .map((line) =>
      line
        .split('|')
        .map((c) => c.trim())
        .filter((c) => c.length > 0)
    )
    .filter((row) => row.length === headers.length);

  if (rows.length === 0) return null;

  return { headers, rows, markdown };
}

function parseJSONTable(jsonStr: string): TableData | null {
  try {
    const parsed = JSON.parse(jsonStr);
    if (Array.isArray(parsed) && parsed.length > 0) {
      if (typeof parsed[0] === 'object' && parsed[0] !== null) {
        const headers = Object.keys(parsed[0]);
        const rows = parsed.map((row) =>
          headers.map((h) => String(row[h] ?? ''))
        );
        return { headers, rows };
      }
      if (Array.isArray(parsed[0])) {
        const headers = parsed[0].map((_, i) => `Col ${i + 1}`);
        const rows = parsed.slice(1).map((row) => row.map(String));
        return { headers, rows };
      }
    }
    return null;
  } catch {
    return null;
  }
}

export function TableViewer({ citation }: { citation: Citation }) {
  const [searchQuery, setSearchQuery] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [fullscreen, setFullscreen] = useState(false);

  const tableData = useMemo(() => {
    if (citation.metadata?.table_markdown) {
      return parseMarkdownTable(citation.metadata.table_markdown as string);
    }
    if (citation.metadata?.table_json) {
      return parseJSONTable(citation.metadata.table_json as string);
    }
    if (citation.metadata?.table_csv) {
      const lines = (citation.metadata.table_csv as string).trim().split('\n');
      if (lines.length > 1) {
        const headers = lines[0].split(',').map((h) => h.trim());
        const rows = lines.slice(1).map((line) => line.split(',').map((c) => c.trim()));
        return { headers, rows };
      }
    }
    return null;
  }, [citation]);

  const filteredRows = useMemo(() => {
    if (!tableData || !searchQuery) return tableData?.rows || [];
    const query = searchQuery.toLowerCase();
    return tableData.rows.filter((row) =>
      row.some((cell) => cell.toLowerCase().includes(query))
    );
  }, [tableData, searchQuery]);

  const totalPages = Math.ceil(filteredRows.length / pageSize);
  const paginatedRows = filteredRows.slice(
    (currentPage - 1) * pageSize,
    currentPage * pageSize
  );

  const downloadCSV = () => {
    if (!tableData) return;
    const csvContent = [
      tableData.headers.join(','),
      ...filteredRows.map((row) => row.join(',')),
    ].join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = `table-${citation.document_id}-${citation.chunk_id}.csv`;
    link.click();
    URL.revokeObjectURL(link.href);
  };

  if (!tableData) {
    return (
      <div className="p-8 text-center">
        <p className="text-surface-500">Unable to parse table data</p>
        <pre className="mt-4 p-4 bg-surface-100 rounded text-xs overflow-auto max-h-60 text-left">
          {citation.text}
        </pre>
      </div>
    );
  }

  const content = (
    <div className={cn('flex flex-col h-full', fullscreen && 'fixed inset-0 z-50 bg-white rounded-none')}>
      <div className="flex items-center justify-between p-4 border-b border-surface-200 sticky top-0 bg-white z-10">
        <div className="flex items-center gap-4">
          <h3 className="font-semibold text-surface-900">Table Viewer</h3>
          <span className="badge badge-info">{tableData.headers.length} columns × {filteredRows.length} rows</span>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="ghost" size="sm" onClick={downloadCSV}>
            <Download className="h-4 w-4" />
            CSV
          </Button>
          <Button variant="ghost" size="sm" onClick={() => setFullscreen(!fullscreen)}>
            {fullscreen ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
          </Button>
        </div>
      </div>

      <div className="p-4 border-b border-surface-200 sticky top-[56px] bg-white z-10">
        <Input
          placeholder="Search table..."
          value={searchQuery}
          onChange={(e) => {
            setSearchQuery(e.target.value);
            setCurrentPage(1);
          }}
          className="max-w-xs"
        />
      </div>

      <div className="flex-1 overflow-auto p-4">
        {paginatedRows.length === 0 ? (
          <div className="text-center py-12 text-surface-500">
            {searchQuery ? 'No matching rows found' : 'No data'}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-surface-200">
              <thead className="sticky top-0 bg-surface-50">
                <tr>
                  {tableData.headers.map((header, index) => (
                    <th
                      key={index}
                      className="px-3 py-2 text-left text-xs font-semibold text-surface-600 uppercase tracking-wider border-b border-surface-200 whitespace-nowrap"
                    >
                      {header}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-surface-100">
                {paginatedRows.map((row, rowIndex) => (
                  <tr key={rowIndex} className="hover:bg-surface-50">
                    {row.map((cell, cellIndex) => (
                      <td
                        key={cellIndex}
                        className="px-3 py-2 text-sm text-surface-900 whitespace-nowrap max-w-[200px] overflow-hidden text-ellipsis"
                        title={cell}
                      >
                        {cell}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {totalPages > 1 && (
        <div className="p-4 border-t border-surface-200 flex items-center justify-between">
          <p className="text-sm text-surface-500">
            Page {currentPage} of {totalPages} ({filteredRows.length} rows)
          </p>
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
              disabled={currentPage === 1}
            >
              <ChevronLeft className="h-4 w-4" />
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
              disabled={currentPage === totalPages}
            >
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      )}
    </div>
  );

  return content;
}