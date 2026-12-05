import { useState, useRef, useEffect } from 'react';
import { cn } from '../../utils/format';
import { Download, ZoomIn, ZoomOut, RotateCcw, Expand, Minimize2, Move } from 'lucide-react';
import { Button } from '../common/Button';
import type { Citation } from '../../api/types';

export function FigureViewer({ citation }: { citation: Citation }) {
  const [scale, setScale] = useState(1);
  const [position, setPosition] = useState({ x: 0, y: 0 });
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });
  const [fullscreen, setFullscreen] = useState(false);
  const [imageLoaded, setImageLoaded] = useState(false);
  const [imageError, setImageError] = useState(false);
  const imgRef = useRef<HTMLImageElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  const imageUrl = citation.metadata?.image_url as string | undefined;
  const caption = citation.metadata?.caption as string | undefined;

  const handleZoomIn = () => setScale((s) => Math.min(s * 1.2, 5));
  const handleZoomOut = () => setScale((s) => Math.max(s / 1.2, 0.2));
  const handleReset = () => {
    setScale(1);
    setPosition({ x: 0, y: 0 });
  };
  const handleRotate = () => {
    // Would need CSS transform rotation
  };

  const handleMouseDown = (e: React.MouseEvent) => {
    if (scale <= 1) return;
    setIsDragging(true);
    setDragStart({ x: e.clientX - position.x, y: e.clientY - position.y });
    e.preventDefault();
  };

  const handleMouseMove = (e: React.MouseEvent) => {
    if (!isDragging) return;
    setPosition({
      x: e.clientX - dragStart.x,
      y: e.clientY - dragStart.y,
    });
  };

  const handleMouseUp = () => {
    setIsDragging(false);
  };

  const handleWheel = (e: React.WheelEvent) => {
    e.preventDefault();
    if (e.ctrlKey || e.metaKey) {
      const delta = e.deltaY > 0 ? 0.9 : 1.1;
      setScale((s) => Math.min(Math.max(s * delta, 0.2), 5));
    }
  };

  const downloadImage = async () => {
    if (!imageUrl || !imgRef.current) return;
    try {
      const response = await fetch(imageUrl);
      const blob = await response.blob();
      const link = document.createElement('a');
      link.href = URL.createObjectURL(blob);
      link.download = `figure-${citation.document_id}-${citation.chunk_id}.png`;
      link.click();
      URL.revokeObjectURL(link.href);
    } catch {
      // Fallback: open in new tab
      window.open(imageUrl, '_blank');
    }
  };

  useEffect(() => {
    window.addEventListener('mousemove', handleMouseMove);
    window.addEventListener('mouseup', handleMouseUp);
    return () => {
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseup', handleMouseUp);
    };
  }, [isDragging, dragStart]);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && fullscreen) {
        setFullscreen(false);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [fullscreen]);

  if (!imageUrl) {
    return (
      <div className="flex-1 flex items-center justify-center bg-surface-100">
        <div className="text-center p-8">
          <p className="text-surface-500">No image URL available</p>
          <pre className="mt-4 p-4 bg-surface-100 rounded text-xs overflow-auto max-h-60 text-left">
            {citation.text}
          </pre>
        </div>
      </div>
    );
  }

  const content = (
    <div
      className={cn(
        'relative flex-1 flex items-center justify-center bg-surface-100 overflow-hidden',
        fullscreen && 'fixed inset-0 z-50 bg-black'
      )}
      onWheel={handleWheel}
    >
      {!imageLoaded && !imageError && (
        <div className="absolute inset-0 flex items-center justify-center">
          <div className="text-center">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto mb-2" />
            <p className="text-surface-500">Loading image...</p>
          </div>
        </div>
      )}

      {imageError && (
        <div className="absolute inset-0 flex items-center justify-center text-center p-8">
          <p className="text-red-500">Failed to load image</p>
          <Button variant="primary" onClick={() => setImageError(false)} className="mt-2">
            Retry
          </Button>
        </div>
      )}

      <img
        ref={imgRef}
        src={imageUrl}
        alt={caption || `Figure from ${citation.document_filename}`}
        onLoad={() => setImageLoaded(true)}
        onError={() => setImageError(true)}
        className={cn(
          'max-w-full max-h-full object-contain transition-transform duration-100',
          imageLoaded && 'opacity-100',
          !imageLoaded && 'opacity-0',
          isDragging && 'cursor-grabbing',
          scale > 1 && 'cursor-grab'
        )}
        style={{
          transform: `translate(${position.x}px, ${position.y}px) scale(${scale})`,
          transformOrigin: 'center center',
        }}
        onMouseDown={handleMouseDown}
      />

      {caption && (
        <div className="absolute bottom-4 left-4 right-4 bg-black/70 text-white p-3 rounded-lg text-sm">
          {caption}
        </div>
      )}

      <div
        className={cn(
          'absolute top-4 right-4 flex items-center gap-2',
          fullscreen && 'top-4 right-4'
        )}
      >
        <div className="bg-white/90 backdrop-blur rounded-lg border border-surface-200 p-1 flex items-center gap-1">
          <Button variant="ghost" size="sm" onClick={handleZoomOut} aria-label="Zoom out">
            <ZoomOut className="h-4 w-4" />
          </Button>
          <Button variant="ghost" size="sm" onClick={handleReset} aria-label="Reset zoom">
            <RotateCcw className="h-4 w-4" />
          </Button>
          <Button variant="ghost" size="sm" onClick={handleZoomIn} aria-label="Zoom in">
            <ZoomIn className="h-4 w-4" />
          </Button>
          <Button variant="ghost" size="sm" onClick={downloadImage} aria-label="Download">
            <Download className="h-4 w-4" />
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setFullscreen(!fullscreen)}
            aria-label={fullscreen ? 'Exit fullscreen' : 'Fullscreen'}
          >
            {fullscreen ? <Minimize2 className="h-4 w-4" /> : <Expand className="h-4 w-4" />}
          </Button>
        </div>
      </div>

      <div className="absolute bottom-4 left-4 bg-white/90 backdrop-blur rounded-lg border border-surface-200 px-3 py-1 text-xs text-surface-600">
        {Math.round(scale * 100)}%
      </div>
    </div>
  );

  return content;
}