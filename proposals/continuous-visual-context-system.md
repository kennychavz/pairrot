# Continuous Visual Context + Action-Based Memory System

## Overview
Proposal for a system that continuously captures visual context every 5 seconds, processes it through vision models, maintains a rolling context queue, and pairs it with audio transcriptions. When audio events occur, the system combines the latest visual context with transcription to generate action summaries, which are then stored in a vector database for semantic search and pattern recognition.

---

## Current Architecture

**Backend (`simple_endpoint.py`):**
- FastAPI server on port 8000
- `/transcribe` endpoint: accepts audio WAV file + optional image path
- Returns: transcription (Deepgram) + sentiment + image analysis (Gemini via OpenRouter)
- Synchronous image processing on-demand

**Limitations:**
- Images are only processed when explicitly provided with audio
- No continuous visual awareness
- No memory/pattern recognition across events
- Each request is stateless

---

## Proposed Architecture

### 1. **Continuous Visual Context Capture Service**

**New Component: `visual_context_service.py`**

**Responsibilities:**
- Capture frame from camera/screen every 5 seconds
- Send to vision model (Gemini Flash via OpenRouter)
- Maintain a rolling queue of last N visual contexts (e.g., last 60 = 5 minutes of history)
- Each context entry contains:
  ```python
  {
    "timestamp": "2025-10-18T15:03:01.000Z",
    "image_path": "data/visual_context/frame_20251018_150301.jpg",
    "description": "Person sitting at desk, looking at screen...",
    "raw_model_response": {...},
    "embedding": [0.123, 0.456, ...]  # Optional: pre-compute for faster retrieval
  }
  ```

**Implementation Options:**
- **Option A**: Separate background process/daemon
- **Option B**: FastAPI background task with asyncio
- **Option C**: Celery/Redis queue worker

**Recommendation**: FastAPI `BackgroundTasks` with in-memory queue (simplest) or Redis queue (scalable)

---

### 2. **Modified Backend API**

**New Endpoints:**

```python
# Start continuous visual monitoring
POST /visual-context/start
- Starts background capture loop
- Returns: {"status": "started", "interval_seconds": 5}

# Stop continuous visual monitoring
POST /visual-context/stop
- Stops background capture
- Returns: {"status": "stopped"}

# Get current visual context queue
GET /visual-context/queue
- Returns last N visual contexts
- Optional params: limit, before_timestamp

# Enhanced transcribe endpoint
POST /transcribe
- Body: audio file (no image_path needed)
- Automatically grabs latest visual context from queue
- Returns: transcription + sentiment + visual_context + action_summary
```

**Modified `/transcribe` Flow:**
1. Receive audio upload
2. **Fetch latest visual context from queue** (last 3-5 contexts for temporal awareness)
3. Transcribe audio (Deepgram)
4. **Generate action summary** using LLM:
   - Input: transcription text + visual context descriptions + sentiment
   - Output: Structured action (e.g., `{"action": "greeting", "tone": "friendly", "context": "in_meeting"}`)
5. **Store in vector database** (action summary + metadata)
6. Save to disk as JSON (historical record)
7. Return results

---

### 3. **Action Summary Generation**

**New Component: `action_generator.py`**

**LLM Prompt Template:**
```
Given the following information:
- Transcription: "{transcript}"
- Sentiment: {sentiment_label} ({sentiment_score})
- Visual Context (last 15 seconds):
  * 15s ago: {visual_context_1}
  * 10s ago: {visual_context_2}
  * 5s ago: {visual_context_3}
  * Now: {visual_context_current}

Generate a structured action summary in JSON format:
{
  "action": "primary action verb (e.g., greeting, questioning, requesting_help, expressing_confusion)",
  "tone": "emotional tone (friendly, urgent, neutral, frustrated)",
  "context": "situational context (in_meeting, alone, with_group)",
  "entities": ["list", "of", "key", "entities"],
  "confidence": 0.0-1.0
}
```

**Model Choice**: GPT-4o-mini or Gemini Flash (fast + cheap for this task)

**Output Example:**
```json
{
  "action": "greeting_acknowledgment",
  "tone": "friendly",
  "context": "group_setting",
  "entities": ["multiple_people", "event_backdrop"],
  "confidence": 0.92
}
```

---

### 4. **Vector Database Storage**

**New Component: `vector_store.py`**

**Technology Options:**
- **Qdrant** (self-hosted, open source, Python-first)
- **Weaviate** (good multimodal support)
- **Pinecone** (managed, easy setup)
- **ChromaDB** (lightweight, embedded option)

**Recommendation**: Start with **ChromaDB** (easiest) or **Qdrant** (production-ready)

**Schema:**
```python
{
  "id": "uuid",
  "timestamp": "2025-10-18T15:03:06.728983",
  "action_summary": {
    "action": "greeting_acknowledgment",
    "tone": "friendly",
    "context": "group_setting",
    "entities": [...],
    "confidence": 0.92
  },
  "transcription_text": "Hello? Hello?",
  "sentiment": {"label": "neutral", "score": -0.057},
  "visual_contexts": [
    {"timestamp": "...", "description": "...", "image_path": "..."},
    ...
  ],
  "audio_file_path": "data/recordings/recording_20251018_150305.wav",
  "metadata": {
    "duration_seconds": 2.18,
    "word_count": 2,
    "people_count": 9  # extracted from visual context
  }
}
```

**Embedding Strategy:**
- Embed the `action_summary` as text: `"greeting_acknowledgment in friendly tone with group_setting context"`
- Optional: Also embed full transcription for secondary search
- Use model: `text-embedding-3-small` (OpenAI) or `all-MiniLM-L6-v2` (local)

**Indexing:**
- Primary: Action summary vector
- Metadata filters: timestamp, sentiment.label, action, tone, people_count

---

### 5. **Semantic Search & Pattern Recognition**

**New Endpoints:**

```python
# Search for similar past events
POST /memory/search
{
  "query": "person asking for help",  # Natural language or current event
  "filters": {"action": "requesting_help", "tone": "urgent"},
  "top_k": 10
}
# Returns: Top K similar events with similarity scores

# Get action statistics
GET /memory/stats
# Returns: Action frequency counts, common patterns, temporal trends

# Find exact pattern matches
POST /memory/patterns
{
  "pattern": {"action": "greeting", "context": "group_setting"}
}
# Returns: All events matching this exact pattern
```

**Use Cases:**
- "Has this situation happened before?"
- "What usually happens after this action?"
- "How often does this person express confusion?"
- "Find all instances where someone greeted while in a group"

---

## Infrastructure Changes

### Required New Components:

1. **Background Visual Capture Service**
   - Runs continuously independent of API requests
   - Needs camera/screen access
   - Image storage management (retention policy, cleanup)

2. **Vector Database**
   - Self-hosted: Qdrant/ChromaDB
   - Managed: Pinecone
   - Need to handle persistence, backups

3. **Action Generation Service**
   - LLM API calls (OpenRouter/OpenAI)
   - Caching to avoid re-generating for same inputs

4. **Enhanced Storage**
   - Visual context images: `data/visual_context/`
   - Vector DB data: `data/vector_db/`
   - Retention policies (e.g., keep images for 30 days, vectors forever)

### Updated Backend Structure:

```
src/
├── server/
│   ├── simple_endpoint.py           # Enhanced main API
│   ├── visual_context_service.py    # NEW: Background capture
│   ├── action_generator.py          # NEW: LLM action summarization
│   ├── vector_store.py              # NEW: Vector DB interface
│   └── memory_search.py             # NEW: Semantic search APIs
├── config.py
└── ...

data/
├── recordings/                       # Audio + JSON metadata
├── visual_context/                   # NEW: Captured frames
└── vector_db/                        # NEW: ChromaDB/Qdrant data
```

---

## Implementation Phases

### Phase 1: Visual Context Capture (Week 1)
- Implement background capture service
- Store images + descriptions in rolling queue
- Add `/visual-context/*` endpoints
- Test memory/performance characteristics

### Phase 2: Integration with Audio (Week 2)
- Modify `/transcribe` to auto-fetch visual context
- Combine audio + visual in response
- Test end-to-end flow

### Phase 3: Action Generation (Week 2-3)
- Build LLM prompt engineering for action summarization
- Add `action_generator.py`
- Validate action quality with sample data

### Phase 4: Vector Storage (Week 3-4)
- Set up vector database (ChromaDB/Qdrant)
- Implement embedding pipeline
- Store events with action summaries

### Phase 5: Memory & Search (Week 4-5)
- Build semantic search endpoints
- Implement pattern matching
- Add analytics/statistics endpoints

---

## Technical Considerations

### Performance:
- **Visual capture**: ~100ms per frame (5s interval = no bottleneck)
- **Vision model**: ~500-1000ms per image (Gemini Flash)
- **Audio transcription**: ~200-500ms (Deepgram)
- **Action generation**: ~300-700ms (GPT-4o-mini)
- **Vector search**: <50ms (sub-second)

**Total latency per audio event**: ~1.5-2.5 seconds (acceptable for async API)

### Scaling:
- Visual capture: Single-threaded is fine (one frame per 5s)
- Concurrent audio requests: FastAPI handles well with async
- Vector DB: ChromaDB handles 100K+ vectors easily on single machine
- Future: Offload vision/LLM to job queue (Celery) if needed

### Cost:
- **Gemini Flash**: ~$0.075 per 1M tokens (images ~258 tokens each)
  - 12 images/min = ~60K tokens/day = ~$0.005/day
- **GPT-4o-mini**: ~$0.15 per 1M tokens
  - 10 actions/hour = ~5K tokens/day = ~$0.001/day
- **Total**: <$0.20/day for continuous operation

### Storage:
- Images: 100KB/image × 12/min × 60min × 24hr = ~170GB/day (needs retention policy!)
- **Recommendation**: Keep images for 7 days, compress older ones, delete after 30 days
- Vector DB: ~1KB/event, negligible

---

## Alternative Architectures

### Option B: Edge Processing
- Run vision model locally (LLaVA, CLIP)
- Faster, no API costs
- Requires GPU or powerful CPU

### Option C: Streaming Architecture
- Use Kafka/Redis Streams for event pipeline
- Visual context → Topic → Consumers (transcribe, action gen, vector store)
- Better for high-volume scenarios

### Option D: Hybrid Storage
- Hot storage: Last 24 hours in memory (Redis)
- Warm storage: Last 30 days in vector DB
- Cold storage: >30 days archived to S3, searchable via metadata only

---

## Success Metrics

1. **Accuracy**: Action summaries correctly represent events (>90% human agreement)
2. **Latency**: `/transcribe` responds in <3 seconds
3. **Recall**: Semantic search finds relevant past events (>80% precision@10)
4. **Storage**: Sustainable disk usage with retention policies
5. **Reliability**: Visual capture service uptime >99.5%

---

## Open Questions

1. **Camera source**: What device/API for frame capture? (OpenCV, screen capture, webcam API?)
2. **Context window**: How many past visual contexts to include in action generation? (3? 5? 10?)
3. **Action taxonomy**: Pre-defined list of actions vs. free-form LLM generation?
4. **Privacy**: How to handle sensitive visual data? (Encryption, local-only processing?)
5. **Multimodal embeddings**: Use CLIP for unified image+text embeddings vs. separate?

---

## Recommendation

Start with **Phase 1-2** to validate the continuous visual context + audio pairing, then evaluate if action summarization adds enough value to justify Phase 3-5. This incremental approach minimizes risk and allows for pivoting based on real-world performance.

The architecture is designed to be modular—each component (visual capture, action generation, vector storage) can be swapped or scaled independently.
