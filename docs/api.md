# API Reference

Base URL: `http://localhost:8000` (local) / `https://api.example.com` (production)

All endpoints return JSON unless otherwise noted. Errors follow RFC 7807 Problem Details format.

## Authentication

Currently uses ALB CIDR allowlist. Future: Cognito/OIDC via ALB authentication.

## Health Checks

### GET /health

Liveness and readiness probe. Returns dependency status.

**Response 200:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "dependencies": {
    "database": "connected",
    "vectorstore": "connected",
    "queue": "connected",
    "storage": "connected"
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

**Response 503:** (if any dependency unhealthy)

---

## Documents

### POST /api/v1/upload

Upload a document and create an ingestion job. Returns presigned URL for direct S3 upload.

**Request:** `multipart/form-data`
- `file` (file, required): PDF, DOCX, or image (max 100MB)

**Response 202:**
```json
{
  "document_id": "doc_abc123",
  "upload_url": "https://s3.example.com/presigned-url...",
  "upload_fields": {
    "key": "raw/doc_abc123/document.pdf",
    "policy": "...",
    "signature": "..."
  },
  "status": "pending",
  "message": "Upload to the provided URL, then the document will be processed"
}
```

**Response 400:** Invalid file type or size

**Response 413:** File too large (>100MB)

---

### GET /api/v1/documents

List documents with pagination and status.

**Query Parameters:**
- `page` (int, default=1): Page number
- `page_size` (int, default=20, max=100): Items per page
- `status` (string, optional): Filter by status (pending, processing, completed, failed)

**Response 200:**
```json
{
  "items": [
    {
      "id": "doc_abc123",
      "filename": "report.pdf",
      "content_type": "application/pdf",
      "size_bytes": 2048576,
      "status": "completed",
      "page_count": 15,
      "chunk_count": 42,
      "created_at": "2024-01-15T10:30:00Z",
      "completed_at": "2024-01-15T10:32:15Z",
      "error_message": null
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 20,
  "pages": 1
}
```

---

### GET /api/v1/documents/{document_id}

Get document details.

**Response 200:**
```json
{
  "id": "doc_abc123",
  "filename": "report.pdf",
  "content_type": "application/pdf",
  "size_bytes": 2048576,
  "status": "completed",
  "page_count": 15,
  "chunk_count": 42,
  "created_at": "2024-01-15T10:30:00Z",
  "completed_at": "2024-01-15T10:32:15Z",
  "error_message": null,
  "metadata": {
    "author": "John Doe",
    "title": "Annual Report"
  }
}
```

**Response 404:** Document not found

---

### DELETE /api/v1/documents/{document_id}

Delete document and all associated vectors.

**Response 204:** No content

**Response 404:** Document not found

**Response 409:** Document still processing (wait or cancel job first)

---

### GET /api/v1/documents/{document_id}/status

Get ingestion job status (alias for job endpoint).

**Response 200:**
```json
{
  "job_id": "job_xyz789",
  "document_id": "doc_abc123",
  "status": "indexing",
  "progress": 85,
  "current_step": "embedding",
  "steps": {
    "download": "completed",
    "parsing": "completed",
    "chunking": "completed",
    "captioning": "completed",
    "embedding": "in_progress",
    "indexing": "pending"
  },
  "started_at": "2024-01-15T10:30:05Z",
  "updated_at": "2024-01-15T10:31:45Z",
  "error_message": null
}
```

---

## Search

### POST /api/v1/search

Hybrid search (dense vector + BM25) with filtering.

**Request:**
```json
{
  "query": "quarterly revenue growth",
  "filters": {
    "document_ids": ["doc_abc123"],
    "modalities": ["text", "table"],
    "page_range": [1, 10]
  },
  "limit": 10,
  "score_threshold": 0.5,
  "use_mmr": true,
  "mmr_lambda": 0.5
}
```

**Parameters:**
- `query` (string, required): Search query
- `filters` (object, optional):
  - `document_ids` (string[]): Filter by document IDs
  - `modalities` (string[]): Filter by modality (text, table, figure, chart, formula)
  - `page_range` (int[2]): Min/max page numbers
- `limit` (int, default=10, max=50): Number of results
- `score_threshold` (float, default=0.0): Minimum relevance score
- `use_mmr` (bool, default=true): Enable Maximal Marginal Relevance diversification
- `mmr_lambda` (float, default=0.5): MMR diversity parameter (0=max diversity, 1=max relevance)

**Response 200:**
```json
{
  "results": [
    {
      "chunk_id": "chk_001",
      "document_id": "doc_abc123",
      "document_filename": "report.pdf",
      "modality": "table",
      "page_number": 5,
      "bbox": [0.1, 0.2, 0.9, 0.8],
      "text": "| Quarter | Revenue |\n| Q1 | $1.2M |\n| Q2 | $1.5M |",
      "metadata": {
        "table_markdown": "| Quarter | Revenue |\n| Q1 | $1.2M |\n| Q2 | $1.5M |",
        "caption": "Quarterly revenue comparison showing 25% growth Q1 to Q2"
      },
      "score": 0.92,
      "dense_score": 0.89,
      "sparse_score": 0.95
    }
  ],
  "query": "quarterly revenue growth",
  "total_results": 1,
  "search_time_ms": 45
}
```

---

## Chat

### POST /api/v1/chat

Streaming chat with citations via Server-Sent Events (SSE).

**Request:**
```json
{
  "message": "What was the revenue growth in Q2?",
  "conversation_history": [
    {"role": "user", "content": "Hello"},
    {"role": "assistant", "content": "Hi! How can I help?"}
  ],
  "filters": {
    "document_ids": ["doc_abc123"]
  },
  "model": "llama-3.3-70b-versatile",
  "temperature": 0.1,
  "max_tokens": 2048
}
```

**Parameters:**
- `message` (string, required): User message
- `conversation_history` (array, optional): Previous messages (role: user/assistant, content: string)
- `filters` (object, optional): Same as search filters
- `model` (string, optional): Override default LLM model
- `temperature` (float, default=0.1): Sampling temperature
- `max_tokens` (int, default=2048): Max response tokens

**Response:** `text/event-stream`

**Event Types:**

```text
event: token
data: {"token": "The", "citation_ids": null}

event: token
data: {"token": " revenue", "citation_ids": ["chk_001"]}

event: citation
data: {"citation_id": "chk_001", "document_id": "doc_abc123", "modality": "table", "page": 5, "preview": "Quarterly revenue..."}

event: done
data: {"message_id": "msg_123", "tokens_used": 156, "citations": ["chk_001"]}

event: error
data: {"code": "RATE_LIMIT", "message": "Too many requests"}
```

**Client Implementation:**
```javascript
const response = await fetch('/api/v1/chat', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ message: "What was Q2 revenue?" })
});

const reader = response.body.getReader();
const decoder = new TextDecoder();

while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  
  const chunk = decoder.decode(value);
  const lines = chunk.split('\n\n');
  
  for (const line of lines) {
    if (line.startsWith('event: ')) {
      const event = line.slice(7).split('\n')[0];
      const data = JSON.parse(line.split('data: ')[1]);
      // Handle event types
    }
  }
}
```

---

## Ingest Jobs

### GET /api/v1/jobs/{job_id}

Get ingestion job status.

**Response 200:** Same as `/documents/{id}/status`

**Response 404:** Job not found

---

### POST /api/v1/jobs/{job_id}/retry

Retry a failed ingestion job.

**Response 202:**
```json
{
  "job_id": "job_xyz789",
  "status": "pending",
  "message": "Job requeued for processing"
}
```

---

## Collections

### GET /api/v1/collections

List vector store collections.

**Response 200:**
```json
{
  "collections": [
    {
      "name": "mmrag_bge_m3",
      "vector_size": 1024,
      "distance": "Cosine",
      "points_count": 15420,
      "segments_count": 3,
      "status": "green"
    }
  ]
}
```

---

### POST /api/v1/collections/reindex

Trigger full reindex of all documents (admin operation).

**Request:**
```json
{
  "collection_name": "mmrag_bge_m3",
  "embedding_model": "BAAI/bge-m3"
}
```

**Response 202:**
```json
{
  "job_id": "job_reindex_001",
  "status": "pending",
  "message": "Reindex job started"
}
```

---

## Error Responses

All errors follow RFC 7807:

```json
{
  "type": "https://tools.ietf.org/html/rfc7231#section-6.5.1",
  "title": "Bad Request",
  "status": 400,
  "detail": "Invalid file type. Supported: pdf, docx, png, jpg, jpeg",
  "instance": "/api/v1/upload",
  "request_id": "req_abc123"
}
```

**Common Status Codes:**
- `200` OK
- `202` Accepted (async operation started)
- `204` No Content
- `400` Bad Request
- `401` Unauthorized
- `403` Forbidden (CIDR block)
- `404` Not Found
- `409` Conflict (resource busy)
- `413` Payload Too Large
- `422` Unprocessable Entity
- `429` Too Many Requests
- `500` Internal Server Error
- `503` Service Unavailable (dependency down)

---

## Rate Limits

- Upload: 10 requests/minute per IP
- Search: 60 requests/minute per IP
- Chat: 30 requests/minute per IP
- Health: Unlimited

Headers returned:
- `X-RateLimit-Limit`
- `X-RateLimit-Remaining`
- `X-RateLimit-Reset`

---

## WebSocket (Future)

Real-time job status updates via WebSocket (planned):

```
ws://localhost:8000/ws/jobs/{job_id}
```

Events: `status`, `progress`, `completed`, `failed`