import { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, FileText, X, CheckCircle, AlertCircle, Loader2 } from 'lucide-react';
import { Button } from '../common/Button';
import { Spinner } from '../common/Spinner';
import { validateFile, formatFileSize, ALLOWED_FILE_TYPES } from '../../utils/validation';
import { useUploadWithProgress } from '../../hooks/useDocuments';
import { cn } from '../../utils/format';
import type { FileRejection } from 'react-dropzone';

interface UploadDropzoneProps {
  onUploadComplete?: () => void;
  disabled?: boolean;
}

interface PendingFile {
  file: File;
  id: string;
  progress: number;
  status: 'pending' | 'uploading' | 'completed' | 'error';
  error?: string;
}

export function UploadDropzone({ onUploadComplete, disabled = false }: UploadDropzoneProps) {
  const [pendingFiles, setPendingFiles] = useState<PendingFile[]>([]);
  const uploadMutation = useUploadWithProgress();

  const onDrop = useCallback(
    (acceptedFiles: File[], rejectedFiles: FileRejection[]) => {
      const newPendingFiles: PendingFile[] = acceptedFiles.map((file) => {
        const validation = validateFile(file);
        return {
          file,
          id: `${file.name}-${Date.now()}-${Math.random().toString(36).slice(2, 9)}`,
          progress: 0,
          status: validation.valid ? 'pending' : 'error',
          error: validation.error,
        };
      });
      setPendingFiles((prev) => [...prev, ...newPendingFiles]);
    },
    []
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'application/msword': ['.doc'],
      'image/png': ['.png'],
      'image/jpeg': ['.jpg', '.jpeg'],
      'image/gif': ['.gif'],
      'image/webp': ['.webp'],
      'image/tiff': ['.tiff', '.tif'],
    },
    maxSize: 100 * 1024 * 1024,
    disabled: disabled || uploadMutation.isPending,
    noClick: false,
    noKeyboard: false,
  });

  const handleUpload = async (pendingFile: PendingFile) => {
    setPendingFiles((prev) =>
      prev.map((f) => (f.id === pendingFile.id ? { ...f, status: 'uploading' as const } : f))
    );

    try {
      await uploadMutation.mutateAsync({
        file: pendingFile.file,
        onProgress: (progress) => {
          setPendingFiles((prev) =>
            prev.map((f) =>
              f.id === pendingFile.id ? { ...f, progress } : f
            )
          );
        },
      });
      setPendingFiles((prev) =>
        prev.map((f) =>
          f.id === pendingFile.id ? { ...f, status: 'completed' as const, progress: 100 } : f
        )
      );
      onUploadComplete?.();
    } catch (error) {
      setPendingFiles((prev) =>
        prev.map((f) =>
          f.id === pendingFile.id
            ? { ...f, status: 'error' as const, error: error instanceof Error ? error.message : 'Upload failed' }
            : f
        )
      );
    }
  };

  const handleRemove = (id: string) => {
    setPendingFiles((prev) => prev.filter((f) => f.id !== id));
  };

  const handleRetry = (pendingFile: PendingFile) => {
    if (pendingFile.status === 'error') {
      setPendingFiles((prev) =>
        prev.map((f) => (f.id === pendingFile.id ? { ...f, status: 'pending' as const, error: undefined } : f))
      );
    }
  };

  const hasPendingUploads = pendingFiles.some((f) => f.status === 'pending' || f.status === 'uploading');
  const hasErrors = pendingFiles.some((f) => f.status === 'error');

  return (
    <div className="card p-6">
      <div
        {...getRootProps()}
        className={cn(
          'relative border-2 border-dashed rounded-xl transition-colors',
          isDragActive
            ? 'border-primary-500 bg-primary-50'
            : 'border-surface-200 hover:border-surface-300',
          disabled && 'opacity-50 cursor-not-allowed'
        )}
      >
        <input {...getInputProps()} />
        <div className="text-center py-8">
          <div className={cn('mx-auto mb-4', isDragActive ? 'text-primary-600' : 'text-surface-400')}>
            <Upload className="h-12 w-12" />
          </div>
          <p className="text-lg font-medium text-surface-900">
            {isDragActive ? 'Drop files here' : 'Drag & drop files here, or click to browse'}
          </p>
          <p className="mt-1 text-sm text-surface-500">
            PDF, DOCX, DOC, PNG, JPG, GIF, WebP, TIFF (max 100MB each)
          </p>
        </div>
      </div>

      {pendingFiles.length > 0 && (
        <div className="mt-6 space-y-3">
          <h4 className="text-sm font-medium text-surface-700">
            {pendingFiles.length} file{pendingFiles.length > 1 ? 's' : ''} ready to upload
          </h4>
          <div className="space-y-2 max-h-60 overflow-y-auto scrollbar-thin">
            {pendingFiles.map((pendingFile) => (
              <div
                key={pendingFile.id}
                className={cn(
                  'flex items-center gap-3 p-3 rounded-lg border',
                  pendingFile.status === 'error' ? 'border-red-200 bg-red-50' : 'border-surface-200'
                )}
              >
                <div className="flex-shrink-0 w-10 h-10 rounded-lg bg-surface-100 flex items-center justify-center">
                  <FileText className="h-5 w-5 text-surface-500" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-surface-900 truncate">{pendingFile.file.name}</p>
                  <div className="flex items-center gap-2 mt-1 text-xs text-surface-500">
                    <span>{formatFileSize(pendingFile.file.size)}</span>
                    {pendingFile.status === 'uploading' && (
                      <>
                        <span>•</span>
                        <span>{pendingFile.progress}%</span>
                      </>
                    )}
                  </div>
                  {pendingFile.status === 'uploading' && (
                    <div className="mt-2 h-2 bg-surface-200 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-primary-600 transition-all duration-300"
                        style={{ width: `${pendingFile.progress}%` }}
                      />
                    </div>
                  )}
                  {pendingFile.status === 'error' && (
                    <p className="mt-1 text-xs text-red-600 flex items-center gap-1">
                      <AlertCircle className="h-3 w-3" />
                      {pendingFile.error}
                    </p>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  {pendingFile.status === 'pending' && !disabled && (
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={() => handleUpload(pendingFile)}
                      disabled={uploadMutation.isPending}
                    >
                      <Upload className="h-4 w-4" />
                      Upload
                    </Button>
                  )}
                  {pendingFile.status === 'uploading' && (
                    <Button variant="ghost" size="sm" disabled>
                      <Spinner size="sm" />
                    </Button>
                  )}
                  {pendingFile.status === 'completed' && (
                    <CheckCircle className="h-5 w-5 text-green-500" />
                  )}
                  {pendingFile.status === 'error' && (
                    <Button variant="ghost" size="sm" onClick={() => handleRetry(pendingFile)}>
                      <Loader2 className="h-4 w-4" />
                    </Button>
                  )}
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleRemove(pendingFile.id)}
                    disabled={pendingFile.status === 'uploading'}
                  >
                    <X className="h-4 w-4" />
                  </Button>
                </div>
              </div>
            ))}
          </div>
          {hasPendingUploads && !uploadMutation.isPending && (
            <Button
              className="w-full"
              variant="primary"
              onClick={() => {
                pendingFiles
                  .filter((f) => f.status === 'pending')
                  .forEach(handleUpload);
              }}
            >
              Upload All ({pendingFiles.filter((f) => f.status === 'pending').length})
            </Button>
          )}
        </div>
      )}

      {!hasPendingUploads && !hasErrors && !isDragActive && pendingFiles.length === 0 && !disabled && (
        <p className="mt-4 text-center text-sm text-surface-500">
          No files selected. Drag files above or click to browse.
        </p>
      )}
    </div>
  );
}