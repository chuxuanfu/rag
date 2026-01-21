# RAG Knowledge System

A local AI-powered document understanding and knowledge retrieval system using Ollama. Build your own private knowledge base from documents and query it using natural language.

## Features

✨ **Comprehensive Document Support**
- Text files (`.txt`, `.md`)
- PDF documents with layout preservation
- Microsoft Word (`.docx`)
- Images with OCR (`.png`, `.jpg`, `.jpeg`)

🧠 **Advanced RAG Capabilities**
- Hybrid search (vector similarity + BM25 keyword matching)
- Conversational memory for context-aware responses
- Query classification (factual, analytical, comparative, temporal)
- Smart document preprocessing (header/footer removal, TOC detection, code block preservation)
- Structure-aware chunking (1000 tokens with balanced overlap)
- Content deduplication

🔍 **Intelligent Retrieval**
- Vector embeddings using bge-large-en (335M parameters)
- 70/30 weighted hybrid search (vector + keyword)
- Web search integration for latest information
- Source citations with relevance scores

💻 **Dual Interface**
- **CLI**: Quick queries and batch processing
- **Web UI**: Interactive chat interface with Streamlit

🔐 **Privacy-First**
- 100% local processing
- No cloud dependencies
- Your data stays on your machine

## Prerequisites

- **Python 3.9+**
- **Ollama** (for local LLM inference)
- **Tesseract OCR** (optional, for image text extraction)

### Install Ollama

```bash
# macOS/Linux
curl -fsSL https://ollama.ai/install.sh | sh

# Or visit https://ollama.ai for other platforms
```

### Install Tesseract (Optional)

```bash
# macOS
brew install tesseract

# Ubuntu/Debian
sudo apt-get install tesseract-ocr

# Windows
# Download from: https://github.com/UB-Mannheim/tesseract/wiki
```

## Installation

1. **Clone or download the project**

```bash
cd /Users/chuxuanfu/rag-knowledge-system
```

2. **Run the installation script**

```bash
chmod +x scripts/setup.sh
./scripts/setup.sh
```

This will:
- Install Python dependencies
- Pull required Ollama models (llama3.1:8b, bge-large-en)
- Create necessary directories

**Or install manually:**

```bash
# Install dependencies
pip install -r requirements.txt

# Pull Ollama models
ollama pull llama3.1:8b
ollama pull bge-large-en

# Create directories
mkdir -p data/{documents,processed,vector_store} logs
```

## Quick Start

### 1. CLI Mode

**Ingest documents:**
```bash
# Ingest a single file
python src/main.py ingest path/to/document.pdf

# Ingest all files in a directory
python src/main.py ingest path/to/documents/

# Ingest without recursion
python src/main.py ingest path/to/documents/ --no-recursive
```

**Query your knowledge base:**
```bash
# Ask a question
python src/main.py query "What is the main topic discussed?"

# Force web search
python src/main.py query "What are the latest developments?" --web

# Disable conversational memory
python src/main.py query "Explain the concept" --no-memory
```

**Interactive mode:**
```bash
python src/main.py interactive
```

**Manage documents:**
```bash
# List all documents
python src/main.py list-docs

# Show statistics
python src/main.py stats

# Delete a document
python src/main.py delete "document.pdf"

# Clear entire knowledge base
python src/main.py clear
```

**Configuration:**
```bash
# View all configuration
python src/main.py config

# View specific setting
python src/main.py config --key ollama.chat_model

# Update setting
python src/main.py config --key ollama.chat_model --value llama3.2:8b
```

### 2. Web UI Mode

Launch the Streamlit web interface:

```bash
streamlit run src/ui/streamlit_app.py
```

Then open your browser to `http://localhost:8501`

Features:
- 💬 Chat interface with conversation history
- 📤 Drag-and-drop document upload
- 📊 Knowledge base statistics
- 🔍 Source citations
- 🌐 Optional web search
- ⚙️ Settings control

## Configuration

Configuration is managed via YAML files in the `config/` directory.

### Default Configuration

Location: [`config/default_config.yaml`](config/default_config.yaml)

```yaml
ollama:
  chat_model: llama3.1:8b
  embedding_model: bge-large-en
  temperature: 0.7

vector_store:
  enable_deduplication: true

chunking:
  chunk_size: 1000
  chunk_overlap: 200
  strategy: structure_aware

retrieval:
  top_k: 5
  hybrid_search: true
  hybrid_weights:
    vector: 0.7
    keyword: 0.3

conversational_memory:
  enabled: true
  max_exchanges: 10

web_search:
  enabled: true
  provider: duckduckgo
  trigger_on_low_confidence: true
```

### User Configuration

Create `config/config.yaml` to override defaults:

```yaml
ollama:
  chat_model: llama3.2:8b  # Use different model

retrieval:
  top_k: 10  # Retrieve more documents

web_search:
  enabled: false  # Disable web search
```

## Usage Examples

### Example 1: Build a Research Knowledge Base

```bash
# Ingest research papers
python src/main.py ingest ~/Documents/research_papers/

# Query the knowledge base
python src/main.py query "What are the key findings in machine learning papers?"

# Get comparative analysis
python src/main.py query "Compare the approaches used in different papers"
```

### Example 2: Personal Document Assistant

```bash
# Ingest various documents
python src/main.py ingest ~/Documents/notes/
python src/main.py ingest ~/Documents/manuals/

# Start interactive session
python src/main.py interactive
```

### Example 3: Project Documentation

```bash
# Ingest project docs
python src/main.py ingest ./docs/ --recursive

# Launch web UI for team access
streamlit run src/ui/streamlit_app.py --server.port 8501
```

## Project Structure

```
rag-knowledge-system/
├── config/
│   ├── config.yaml              # User configuration (optional)
│   └── default_config.yaml      # Default settings
├── data/
│   ├── documents/               # Place documents here
│   ├── processed/               # Processed metadata
│   └── vector_store/            # ChromaDB storage
├── src/
│   ├── config/                  # Configuration management
│   ├── ingestion/               # Document processing
│   │   ├── parsers/             # File format parsers
│   │   ├── chunker.py           # Text chunking
│   │   └── document_loader.py   # Main loader
│   ├── storage/                 # Vector storage
│   │   └── vector_store.py      # ChromaDB interface
│   ├── retrieval/               # Query engine
│   │   ├── retriever.py         # Hybrid search
│   │   └── query_engine.py      # Main query engine
│   ├── llm/                     # LLM integration
│   │   ├── ollama_client.py     # Ollama API client
│   │   └── prompt_templates.py  # RAG prompts
│   ├── search/                  # Web search
│   ├── cli/                     # CLI interface
│   ├── ui/                      # Web UI
│   └── main.py                  # Entry point
├── logs/                        # Application logs
├── scripts/
│   └── setup.sh                 # Installation script
├── requirements.txt
└── README.md
```

## Supported File Formats

| Format | Extensions | Features |
|--------|-----------|----------|
| Text | `.txt`, `.md` | Full support with markdown rendering |
| PDF | `.pdf` | Text extraction with page tracking |
| Word | `.docx` | Paragraph and table extraction |
| Images | `.png`, `.jpg`, `.jpeg` | OCR text extraction (requires Tesseract) |

## Advanced Features

### Hybrid Search

Combines vector similarity (70%) and BM25 keyword matching (30%) for better retrieval:

```yaml
retrieval:
  hybrid_search: true
  hybrid_weights:
    vector: 0.7
    keyword: 0.3
```

### Query Classification

Automatically detects query types and adjusts response strategy:
- **Factual**: Direct information retrieval
- **Analytical**: Multi-source reasoning
- **Comparison**: Side-by-side analysis
- **Temporal**: Triggers web search for latest info

### Conversational Memory

Maintains context across queries in a session:

```yaml
conversational_memory:
  enabled: true
  max_exchanges: 10  # Keep last 10 Q&A pairs
```

### Web Search Integration

Automatically triggers for temporal queries or low confidence:

```yaml
web_search:
  enabled: true
  trigger_on_low_confidence: true
  confidence_threshold: 0.6
```

## Troubleshooting

### Ollama Connection Issues

```bash
# Check if Ollama is running
ollama list

# Start Ollama service
ollama serve
```

### Model Not Found

```bash
# Pull required models
ollama pull llama3.1:8b
ollama pull bge-large-en
```

### Import Errors

```bash
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

### OCR Not Working

```bash
# Install Tesseract
brew install tesseract  # macOS
sudo apt-get install tesseract-ocr  # Ubuntu
```

### ChromaDB Issues

```bash
# Clear vector store
python src/main.py clear

# Or manually delete
rm -rf data/vector_store/*
```

## Performance Tips

1. **Batch Processing**: Enable for faster ingestion of multiple files
2. **Chunk Size**: Adjust based on document type (smaller for dense content)
3. **Top-K**: Increase for broader context, decrease for focused answers
4. **Hybrid Search**: Disable if processing speed is critical
5. **Web Search**: Disable if only local knowledge is needed

## Contributing

Contributions are welcome! Areas for improvement:
- Additional file format parsers (`.pptx`, `.xlsx`, etc.)
- Advanced chunking strategies
- Fine-tuned embedding models
- Graph RAG integration
- Multi-modal support

## License

This project is open source. See LICENSE for details.

## Acknowledgments

- **Ollama** for local LLM inference
- **ChromaDB** for vector storage
- **LangChain** concepts for RAG architecture
- **Streamlit** for web UI framework

## Support

For issues and questions:
- Check the troubleshooting section
- Review configuration documentation
- Examine logs in `logs/app.log`

---

**Built with ❤️ for local, privacy-first AI knowledge management**
