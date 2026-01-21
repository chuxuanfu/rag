# Quick Start Guide - RAG Knowledge System

## Installation (5 minutes)

```bash
cd /Users/chuxuanfu/rag-knowledge-system
./scripts/setup.sh
```

This will:
- Install all Python dependencies
- Pull Ollama models (llama3.1:8b, bge-large-en)
- Create necessary directories
- **Install global `rag` command** (usable from anywhere!)

After installation, you can use `rag` from any directory.

## First Steps

### 1. Add Your First Document

```bash
# Create a test document
echo "# My Knowledge Base\n\nThis is my first document in the RAG system." > data/documents/test.md

# Ingest it (from anywhere!)
rag ingest data/documents/test.md
```

### 2. Ask Your First Question

```bash
rag query "What is in my knowledge base?"
```

### 3. Try Interactive Mode

```bash
rag interactive
```

Type questions and get instant answers. Type 'exit' to quit.

### 4. Launch Web UI

```bash
streamlit run src/ui/streamlit_app.py
```

Open `http://localhost:8501` in your browser.

## Common Commands

```bash
# Ingest documents (from anywhere!)
rag ingest ~/Documents/my-files/

# Query with web search
rag query "latest AI developments" --web

# List all documents
rag list-docs

# Show statistics
rag stats

# Delete a document
rag delete "filename.pdf"

# View help
rag --help
```

## Configuration

Edit `config/config.yaml` to customize:

```yaml
ollama:
  chat_model: llama3.1:8b
  embedding_model: bge-large-en

retrieval:
  top_k: 5  # Number of sources to retrieve
  
web_search:
  enabled: true  # Set to false to disable
```

## Troubleshooting

**"Ollama not found"**
```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Verify installation
ollama list
```

**"Module not found"**
```bash
# Reinstall dependencies
pip install -r requirements.txt
```

**"Empty knowledge base"**
```bash
# Check stats
python src/main.py stats

# Ingest documents
python src/main.py ingest data/documents/
```

## Next Steps

1. ✅ Add more documents to build your knowledge base
2. ✅ Try different query types (factual, analytical, comparison)
3. ✅ Experiment with the Web UI for better user experience
4. ✅ Customize configuration for your needs
5. ✅ Check the full README.md for advanced features

## Key Features to Try

- **Conversational Memory**: Ask follow-up questions
- **Hybrid Search**: Combines semantic + keyword search
- **Web Search**: Auto-triggers for temporal queries
- **Multiple Formats**: PDF, Word, Markdown, Images (with OCR)
- **Batch Processing**: Ingest entire directories at once

## Getting Help

- Check `README.md` for detailed documentation
- View logs in `logs/app.log`
- Review configuration in `config/default_config.yaml`

---

**You're ready to build your AI-powered knowledge base! 🚀**
