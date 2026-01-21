#!/bin/bash

# RAG Knowledge System - Installation Script

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Get the project root (parent of scripts directory)
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Change to project root directory
cd "$PROJECT_ROOT" || exit 1

echo "🚀 Installing RAG Knowledge System..."
echo "📂 Project directory: $PROJECT_ROOT"
echo ""

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "✓ Python version: $python_version"

# Check if Ollama is installed
if command -v ollama &> /dev/null; then
    echo "✓ Ollama is installed"
else
    echo "⚠️  Ollama not found. Please install from https://ollama.ai"
    exit 1
fi

# Create virtual environment
echo ""
echo "🐍 Setting up Python virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi

# Activate virtual environment
source venv/bin/activate
echo "✓ Virtual environment activated"

# Upgrade pip
pip install --upgrade pip > /dev/null 2>&1

# Install Python dependencies in venv
echo ""
echo "📦 Installing Python dependencies in virtual environment..."
pip install -r requirements.txt

# Check and install Tesseract OCR (for image processing)
if command -v tesseract &> /dev/null; then
    echo "✓ Tesseract OCR is already installed"
else
    echo "📷 Installing Tesseract OCR for image processing..."
    if command -v brew &> /dev/null; then
        brew install tesseract
        echo "✓ Tesseract OCR installed successfully"
    else
        echo "⚠️  Homebrew not found. Please install Tesseract manually:"
        echo "   Visit: https://brew.sh (to install Homebrew)"
        echo "   Then run: brew install tesseract"
    fi
fi

# Pull required Ollama models
echo ""
echo "🤖 Pulling Ollama models..."

echo "  Pulling llama3.1:8b (chat model)..."
ollama pull llama3.1:8b

echo "  Pulling nomic-embed-text (embedding model)..."
ollama pull nomic-embed-text

# Create necessary directories
echo ""
echo "📁 Creating directories..."
mkdir -p data/documents
mkdir -p data/processed
mkdir -p data/vector_store
mkdir -p logs

# Make rag command executable
echo ""
echo "🔧 Setting up global 'rag' command..."
chmod +x rag

# Add to PATH by creating symlink
if [ -w "/usr/local/bin" ]; then
    ln -sf "$(pwd)/rag" /usr/local/bin/rag
    echo "✓ 'rag' command installed to /usr/local/bin"
    echo "  You can now run 'rag' from anywhere!"
else
    # If /usr/local/bin is not writable, add to PATH via shell config
    # Determine which shell config file to use
    SHELL_RC=""
    
    # Check for zsh (default on modern macOS)
    if [ -n "$ZSH_VERSION" ] || [ -n "$ZSH_NAME" ] || [ "$SHELL" = "/bin/zsh" ]; then
        # For zsh, prefer .zprofile (loaded for login shells)
        if [ -f "$HOME/.zprofile" ]; then
            SHELL_RC="$HOME/.zprofile"
        else
            SHELL_RC="$HOME/.zprofile"  # Create it
            touch "$SHELL_RC"
        fi
    elif [ -f "$HOME/.zshrc" ]; then
        SHELL_RC="$HOME/.zshrc"
    elif [ -f "$HOME/.bashrc" ]; then
        SHELL_RC="$HOME/.bashrc"
    elif [ -f "$HOME/.bash_profile" ]; then
        SHELL_RC="$HOME/.bash_profile"
    else
        # Default to .zprofile for macOS
        SHELL_RC="$HOME/.zprofile"
        touch "$SHELL_RC"
    fi
    
    # Add to PATH if not already there
    if ! grep -q "rag-knowledge-system" "$SHELL_RC" 2>/dev/null; then
        echo "" >> "$SHELL_RC"
        echo "# RAG Knowledge System" >> "$SHELL_RC"
        echo "export PATH=\"$(pwd):\$PATH\"" >> "$SHELL_RC"
        echo "✓ Added to PATH in $SHELL_RC"
        echo ""
        echo "  🎯 To activate the 'rag' command:"
        echo "     1. Open a NEW terminal (easiest), OR"
        echo "     2. Run: source $SHELL_RC"
    else
        echo "✓ Already in PATH ($SHELL_RC)"
    fi
fi

echo ""
echo "✅ Installation complete!"
echo ""
echo "To get started:"
echo ""
echo "  1. Quick Test:"
echo "     rag ingest <path-to-documents>"
echo "     rag query \"your question\""
echo "     rag interactive"
echo ""
echo "  2. Web UI Mode:"
echo "     streamlit run src/ui/streamlit_app.py"
echo ""
echo "  3. All Commands:"
echo "     rag --help"
echo ""
echo "For more information, see README.md and USAGE.md"
