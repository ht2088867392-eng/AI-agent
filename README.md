# AI Agent

## Long-term memory

Long-term user memories are managed by Mem0 OSS. LangGraph checkpoints continue to
store short-term conversation history. Mem0 uses the project's DeepSeek settings for
memory extraction, Ollama `bge-m3` for embeddings, and a dedicated persistent Chroma
collection under `app/memory/data/`.

Optional settings in the root `.env`:

```dotenv
MEMORY_USER_ID=local-user
MEMORY_DATA_DIR=app/memory/data
MEMORY_ENABLED=true
MEMORY_AUTO_CAPTURE=true
MEMORY_SEARCH_LIMIT=5
MEMORY_SEARCH_THRESHOLD=0.3
MEMORY_CONTEXT_CHAR_LIMIT=4000
MEMORY_LLM_MODEL=deepseek-chat
MEMORY_EMBEDDER_MODEL=bge-m3
MEMORY_EMBEDDING_DIMS=1024
OLLAMA_BASE_URL=http://localhost:11434
```

The default settings reuse `halion_DEEPSEEK_API_KEY` and `halion_DEEPSEEK_URL` for
DeepSeek. The Ollama service must have the configured embedding model available.
Memory data stays local in the ignored `app/memory/data/` directory. Set
`MEMORY_ENABLED=false` to keep the chat service running without initializing Mem0.
Set `MEMORY_AUTO_CAPTURE=false` to disable automatic extraction while retaining
explicit remember, update, and forget operations in chat. `MEMORY_SEARCH_THRESHOLD`
controls the minimum Mem0 similarity score for context injection.
