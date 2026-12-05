export interface Document {
  id: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  status: DocumentStatus;
  collection_id: string | null;
  page_count: number | null;
  created_at: string;
  updated_at: string;
  error_message: string | null;
}

export type DocumentStatus =
  | 'pending'
  | 'parsing'
  | 'chunking'
  | 'captioning'
  | 'embedding'
  | 'indexing'
  | 'completed'
  | 'failed';

export interface DocumentListResponse {
  items: Document[];
  total: number;
  page: number;
  page_size: number;
}

export interface UploadResponse {
  document_id: string;
  upload_url: string;
  expires_at: string;
}

export interface SearchRequest {
  query: string;
  collection_ids?: string[];
  top_k?: number;
  modality_filter?: ModalityType[];
  score_threshold?: number;
}

export interface SearchResult {
  chunk_id: string;
  document_id: string;
  document_filename: string;
  modality: ModalityType;
  text: string;
  score: number;
  page_number: number | null;
  bbox: BoundingBox | null;
  metadata: Record<string, unknown>;
}

export interface SearchResponse {
  results: SearchResult[];
  query_time_ms: number;
}

export type ModalityType = 'text' | 'table' | 'figure' | 'chart' | 'equation';

export interface BoundingBox {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

export interface ChatRequest {
  query: string;
  collection_ids?: string[];
  conversation_history?: ChatMessage[];
  stream?: boolean;
  top_k?: number;
  modality_filter?: ModalityType[];
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  citations?: Citation[];
}

export interface Citation {
  chunk_id: string;
  document_id: string;
  document_filename: string;
  modality: ModalityType;
  text: string;
  page_number: number | null;
  bbox: BoundingBox | null;
}

export interface ChatResponse {
  message: ChatMessage;
  done: boolean;
}

export interface SSEEvent {
  type: 'token' | 'citation' | 'done' | 'error';
  data: string | Citation | null;
}

export interface HealthResponse {
  status: 'healthy' | 'degraded' | 'unhealthy';
  version: string;
  dependencies: {
    database: boolean;
    vector_store: boolean;
    object_storage: boolean;
    queue: boolean;
  };
}

export interface Collection {
  id: string;
  name: string;
  description: string | null;
  embedding_model: string;
  created_at: string;
  document_count: number;
}

export interface IngestJob {
  id: string;
  document_id: string;
  status: IngestJobStatus;
  stage: IngestStage;
  progress: number;
  error_message: string | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
}

export type IngestJobStatus = 'pending' | 'processing' | 'completed' | 'failed';
export type IngestStage =
  | 'parsing'
  | 'chunking'
  | 'captioning'
  | 'embedding'
  | 'indexing';

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}