# Usage Guide - RAG Knowledge System

## 🎯 Quick Answers to Common Questions

### Q: If I put files in data/documents/, are they automatically ingested?
**A: NO.** Files are NOT automatically ingested. You must run the `ingest` command.

### Q: Do I need to remove files after ingestion?
**A: NO.** Keep them! The system copies content to the database. Original files stay untouched.

### Q: Will it ingest the same file twice if I re-run the command?
**A: NO.** The system has **smart deduplication** - duplicate content is automatically skipped.

---

## How Commands Work

After installation, use the global `rag` command from anywhere:
```bash
rag <command> [arguments]
```

Alternative (from project directory):
```bash
python src/main.py <command> [arguments]
```

### Command List

| Command | What It Does | Example |
|---------|--------------|---------|
| `ingest` | Add documents to knowledge base | `rag ingest file.pdf` |
| `query` | Ask a single question | `rag query "what is X?"` |
| `interactive` | Start chat session | `rag interactive` |
| `list-docs` | Show all documents | `rag list-docs` |
| `stats` | Show statistics | `rag stats` |
| `delete` | Remove a document | `rag delete "file.pdf"` |
| `clear` | Delete everything | `rag clear` |

---

## Detailed Command Usage

### 1. `ingest` - Add Documents

**Basic usage:**
```bash
# Single file
rag ingest /path/to/document.pdf

# Entire directory (searches subdirectories)
rag ingest /path/to/documents/

# Directory without subdirectories
rag ingest /path/to/documents/ --no-recursive
```

**What happens:**
1. ✅ File content is extracted
2. ✅ Split into ~1000 token chunks
3. ✅ Embeddings generated
4. ✅ Stored in vector database
5. ✅ Duplicates automatically skipped

**Time:** ~1-5 seconds per document

**Example output:**
```
Ingesting documents from: /Users/you/Documents/papers/
Processing documents: 100%|████████| 10/10 [00:15<00:00,  1.50s/it]

Ingestion Results
┌──────────────┬───────┐
│ Metric       │ Value │
├──────────────┼───────┤
│ Total Files  │ 10    │
│ Successful   │ 10    │
│ Failed       │ 0     │
│ Total Chunks │ 250   │
└──────────────┴───────┘
```

### 2. `query` - Ask Questions

**Basic usage:**
```bash
rag query "What is machine learning?"
```

**With options:**
```bash
# Force web search
rag query "latest AI news" --web

# Disable conversation memory
rag query "explain X" --no-memory
```

**What happens:**
1. ✅ Query converted to embeddings
2. ✅ Similar chunks retrieved (top 5)
3. ✅ Context sent to Ollama
4. ✅ Answer generated
5. ✅ Sources cited

**Time:** 2-5 seconds per query

**Example output:**
```
Question: What is machine learning?

Answer:
Machine learning is a subset of artificial intelligence that enables 
computers to learn from data without being explicitly programmed...

Sources (3):
  1. intro-to-ml.pdf (page 2) - score: 0.891
  2. ai-handbook.pdf (page 15) - score: 0.845
  3. deep-learning-basics.md - score: 0.782

Query type: factual | Retrieval score: 0.839
```

### 3. `interactive` - Chat Session

**Start interactive mode:**
```bash
rag interactive
```

**In interactive mode:**
```
RAG Knowledge System - Interactive Mode
Type 'exit' or 'quit' to end the session
Type 'clear' to clear conversation history

Question: What topics are in my knowledge base?
Answer: Your knowledge base contains documents about machine learning,
data science, and Python programming...

Question: Tell me more about Python
Answer: [Uses conversation history for context-aware response]

clear
Conversation history cleared

Question: [Fresh start]

exit
Goodbye!
```

**Features:**
- ✅ Maintains conversation context
- ✅ Type `clear` to reset conversation
- ✅ Type `exit` or `quit` to end
- ✅ Press Ctrl+C to interrupt

---

## The Deduplication System

### How It Works

Every text chunk gets a **unique hash** (like a fingerprint):
```
Document: "Introduction to AI"
└─ Chunk 1: hash_abc123
└─ Chunk 2: hash_def456
└─ Chunk 3: hash_ghi789
```

Before adding a chunk, the system checks:
- **Hash exists?** → Skip (duplicate)
- **Hash new?** → Add to database

### Example: Re-running Ingest

**First time:**
```bash
rag ingest data/documents/
# Output: Added 250 chunks from 10 files
```

**Second time (same files):**
```bash
rag ingest data/documents/
# Output: Filtered out 250 duplicate chunks, Added 0 chunks
```

**Add new file and re-run:**
```bash
# Add new-file.pdf to folder
rag ingest data/documents/
# Output: Filtered out 250 duplicate chunks, Added 25 chunks (new file only!)
```

### Benefits

✅ **Safe to re-run** - Won't waste time or storage  
✅ **No manual tracking** - System remembers what's been added  
✅ **Content-based** - Catches duplicates even if filename changes  

---

## Typical Workflows

### Workflow 1: Initial Setup

```bash
# 1. Install (one time)
cd /Users/chuxuanfu/rag-knowledge-system
./scripts/setup.sh

# 2. Collect documents (organize them however you like)
cp ~/Documents/*.pdf data/documents/

# 3. Ingest everything
python src/main.py ingest data/documents/

# 4. Verify
python src/main.py stats

# 5. Start using
python src/main.py interactive
```

### Workflow 2: Adding Documents Over Time

```bash
# Week 1: Initial documents
python src/main.py ingest ~/Documents/research/

# Week 2: Add new papers
cp ~/Downloads/new-paper.pdf data/documents/
python src/main.py ingest data/documents/
# ↑ Only processes new-paper.pdf, skips old files

# Week 3: Add more documents from different location
python src/main.py ingest ~/Dropbox/meeting-notes/
# ↑ All locations go into same knowledge base
```

### Workflow 3: Using Web UI Instead

```bash
# Start web interface
streamlit run src/ui/streamlit_app.py

# Then in browser (http://localhost:8501):
# 1. Upload files via drag-and-drop
# 2. Chat directly (no CLI commands needed)
# 3. View statistics in sidebar
```

---

## File Management

### Where to Put Files

You can ingest from **anywhere**:
```bash
# Option 1: Use data/documents/ (for organization)
python src/main.py ingest data/documents/

# Option 2: Ingest directly from any location
python src/main.py ingest ~/Documents/work-files/
python src/main.py ingest ~/Downloads/research/
python src/main.py ingest /Volumes/USB/notes/

# All go into the same knowledge base!
```

### File Lifecycle

```
Original File (unchanged)
    ↓
[Ingestion Process]
    ↓
Vector Database (data/vector_store/)
    ↓
[Persistent Storage]
```

**Key points:**
- ✅ Original files are **never modified**
- ✅ Original files can be **kept, moved, or deleted** after ingestion
- ✅ Database is **independent** of original files
- ✅ Re-ingestion is **safe** (deduplication active)

### Checking What's Ingested

```bash
# List all documents
python src/main.py list-docs

# Example output:
Documents in Knowledge Base
┌───┬──────────────────────┐
│ # │ Document             │
├───┼──────────────────────┤
│ 1 │ intro-to-ml.pdf      │
│ 2 │ data-science.md      │
│ 3 │ meeting-notes.docx   │
└───┴──────────────────────┘

Total: 3 documents
```

```bash
# Show detailed statistics
python src/main.py stats

# Example output:
Knowledge Base Statistics
┌───────────────┬───────┐
│ Metric        │ Value │
├───────────────┼───────┤
│ Total Chunks  │ 250   │
│ Unique Sources│ 10    │
│ Collection    │ knowledge_base │
└───────────────┴───────┘

Chunks per Source:
  • intro-to-ml.pdf: 45 chunks
  • data-science.md: 12 chunks
  • python-guide.pdf: 78 chunks
```

### Removing Documents

**Remove specific document:**
```bash
python src/main.py delete "filename.pdf"
# Prompts for confirmation
```

**Clear entire knowledge base:**
```bash
python src/main.py clear
# WARNING: This deletes EVERYTHING
# Prompts for confirmation
```

---

## Common Scenarios

### Scenario: Modified Document

```bash
# Original document ingested
python src/main.py ingest report-v1.pdf

# You update the document
# Option A: Delete old, add new
python src/main.py delete "report-v1.pdf"
python src/main.py ingest report-v2.pdf

# Option B: Keep both versions
python src/main.py ingest report-v2.pdf
# Now both v1 and v2 are in the knowledge base
```

### Scenario: Backing Up Your Knowledge Base

```bash
# Backup entire data directory
tar -czf rag-backup-$(date +%Y%m%d).tar.gz data/

# Restore from backup
tar -xzf rag-backup-20240115.tar.gz
```

### Scenario: Starting Fresh

```bash
# Clear everything
python src/main.py clear

# Re-ingest from scratch
python src/main.py ingest data/documents/
```

### Scenario: Multiple Knowledge Bases

Currently, the system uses one knowledge base. For separate knowledge bases:

**Option 1: Use different directories**
```bash
# Project A
cd /Users/you/project-a-rag/
python src/main.py ingest documents/

# Project B
cd /Users/you/project-b-rag/
python src/main.py ingest documents/
```

**Option 2: Clear and switch** (future: multiple collections)
```bash
# Knowledge base A
python src/main.py ingest ~/Documents/work/
# ... use it ...
python src/main.py clear

# Knowledge base B
python src/main.py ingest ~/Documents/personal/
# ... use it ...
```

---

## Performance & Storage

### Disk Usage

Approximately:
- **1-2 MB** per 1000 chunks
- **Check with:** `du -sh data/vector_store/`

Example:
```bash
du -sh data/vector_store/
# Output: 15M data/vector_store/
# (≈ 7,500-15,000 chunks ingested)
```

### Ingestion Speed

- **Small files** (< 10 pages): 1-2 seconds each
- **Medium files** (10-100 pages): 3-10 seconds each
- **Large files** (> 100 pages): 10-30 seconds each
- **Batch processing**: ~10-50 files/minute (4 parallel workers)

### Query Speed

- **Simple query**: 2-3 seconds
- **With web search**: 4-6 seconds
- **Cached query**: 1-2 seconds

---

## Configuration Tips

Edit `config/config.yaml` to customize:

```yaml
# Use different models
ollama:
  chat_model: llama3.2:8b  # Smaller/faster
  embedding_model: nomic-embed-text  # Alternative

# Retrieve more sources
retrieval:
  top_k: 10  # Default: 5

# Adjust chunk size
chunking:
  chunk_size: 500  # Smaller chunks (default: 1000)

# Disable web search
web_search:
  enabled: false

# Disable conversational memory
conversational_memory:
  enabled: false
```

---

## Troubleshooting

### "No documents found"

```bash
# Check what's ingested
python src/main.py list-docs

# If empty, ingest documents
python src/main.py ingest data/documents/
```

### "Ollama connection error"

```bash
# Check if Ollama is running
ollama list

# If not running, start it
ollama serve
```

### "No relevant context found"

- Your query might not match any documents
- Try rewording your question
- Check if documents are actually ingested: `python src/main.py stats`

### Files not being processed

```bash
# Check supported formats
python src/main.py ingest --help
# Supported: .txt, .md, .pdf, .docx, .png, .jpg, .jpeg

# Check logs
tail -f logs/app.log
```

---

## Command Reference Card

```bash
# SETUP (once)
./scripts/setup.sh

# ADD DOCUMENTS (as needed)
python src/main.py ingest <path>

# ASK QUESTIONS (anytime)
python src/main.py query "question"          # Single question
python src/main.py interactive               # Chat session
streamlit run src/ui/streamlit_app.py        # Web UI

# MANAGE (as needed)
python src/main.py list-docs                 # List all
python src/main.py stats                     # Statistics
python src/main.py delete "file"             # Remove one
python src/main.py clear                     # Remove all

# CONFIGURE (optional)
rag config                                   # View settings
rag config --key x --value y                 # Change setting
```

---

## Summary: How It Works

1. **You manually ingest** documents using the `ingest` command
2. **System processes** each document (extract → chunk → embed → store)
3. **Deduplication prevents** re-adding the same content
4. **You query** using `query`, `interactive`, or Web UI
5. **System retrieves** relevant chunks and generates answers
6. **Original files stay** where you put them (never modified)

**Remember:**
- ✅ Ingestion is manual (you control when)
- ✅ Deduplication is automatic (safe to re-run)
- ✅ Storage is persistent (survives restarts)
- ✅ Files are independent (can be moved/deleted after ingestion)

---

**Now you're ready to build your knowledge base! 🚀**
