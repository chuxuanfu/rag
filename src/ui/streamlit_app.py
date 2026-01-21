"""
Streamlit Web UI for RAG Knowledge System.
Provides a chat interface with document management.
"""
import streamlit as st
from datetime import datetime
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))

from src.config import get_settings
from src.retrieval.query_engine import get_query_engine
from src.ingestion.document_loader import get_document_loader
from src.storage.vector_store import get_vector_store

# Page configuration
st.set_page_config(
    page_title="RAG Knowledge System",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'query_engine' not in st.session_state:
    st.session_state.query_engine = get_query_engine()
if 'loader' not in st.session_state:
    st.session_state.loader = get_document_loader()
if 'vector_store' not in st.session_state:
    st.session_state.vector_store = get_vector_store()

# Sidebar
with st.sidebar:
    st.title("🤖 RAG Knowledge System")
    
    st.divider()
    
    # Document Management
    st.subheader("📚 Document Management")
    
    # File upload
    uploaded_files = st.file_uploader(
        "Upload documents",
        type=['txt', 'md', 'pdf', 'docx', 'png', 'jpg', 'jpeg'],
        accept_multiple_files=True,
        help="Upload documents to add to knowledge base"
    )
    
    if uploaded_files:
        if st.button("Process Uploaded Files", type="primary"):
            with st.spinner("Processing documents..."):
                temp_dir = Path("/tmp/rag_uploads")
                temp_dir.mkdir(exist_ok=True)
                
                file_paths = []
                for uploaded_file in uploaded_files:
                    file_path = temp_dir / uploaded_file.name
                    with open(file_path, 'wb') as f:
                        f.write(uploaded_file.getbuffer())
                    file_paths.append(str(file_path))
                
                result = st.session_state.loader.load_files(file_paths)
                
                st.success(
                    f"Processed {result['successful']}/{result['total_files']} files. "
                    f"Added {result['total_chunks']} chunks."
                )
                
                # Clean up
                for fp in file_paths:
                    Path(fp).unlink(missing_ok=True)
    
    st.divider()
    
    # Knowledge Base Stats
    st.subheader("📊 Knowledge Base")
    
    stats = st.session_state.vector_store.get_stats()
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Chunks", stats.get('total_chunks', 0))
    with col2:
        st.metric("Documents", stats.get('unique_sources', 0))
    
    # List documents
    if st.button("📄 View Documents"):
        sources = st.session_state.vector_store.get_all_sources()
        if sources:
            st.write("**Documents in knowledge base:**")
            for source in sources:
                st.text(f"• {source}")
        else:
            st.info("No documents yet")
    
    st.divider()
    
    # Settings
    st.subheader("⚙️ Settings")
    
    use_memory = st.checkbox("Use conversation memory", value=True)
    use_web_search = st.checkbox("Enable web search", value=False)
    
    if st.button("🗑️ Clear Chat History"):
        st.session_state.messages = []
        st.session_state.query_engine.clear_memory()
        st.success("Chat history cleared")
        st.rerun()

# Main chat interface
st.title("💬 Chat with Your Knowledge Base")
st.caption("Ask questions about your documents")

# Display chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        
        # Display sources if available
        if message["role"] == "assistant" and "sources" in message:
            if message["sources"]:
                with st.expander("📚 View Sources"):
                    for i, source in enumerate(message["sources"], 1):
                        source_text = f"**{i}. {source['source']}**"
                        if source.get('page'):
                            source_text += f" (page {source['page']})"
                        source_text += f" - score: {source['score']:.3f}"
                        st.markdown(source_text)
            
            # Display web results if used
            if message.get("web_results"):
                with st.expander("🌐 Web Search Results"):
                    for i, result in enumerate(message["web_results"], 1):
                        st.markdown(f"**{i}. [{result['title']}]({result['url']})**")
                        st.caption(result['snippet'])

# Chat input
if prompt := st.chat_input("Ask a question about your documents..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Generate response
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                response = st.session_state.query_engine.query(
                    prompt,
                    use_memory=use_memory,
                    force_web_search=use_web_search
                )
                
                # Display answer
                st.markdown(response['answer'])
                
                # Store assistant message with metadata
                assistant_message = {
                    "role": "assistant",
                    "content": response['answer'],
                    "sources": response.get('sources', []),
                    "web_results": response.get('web_results', []) if response.get('used_web_search') else None,
                    "query_type": response.get('query_type'),
                    "timestamp": datetime.now().isoformat()
                }
                st.session_state.messages.append(assistant_message)
                
                # Display sources
                if response.get('sources'):
                    with st.expander("📚 View Sources"):
                        for i, source in enumerate(response['sources'], 1):
                            source_text = f"**{i}. {source['source']}**"
                            if source.get('page'):
                                source_text += f" (page {source['page']})"
                            source_text += f" - score: {source['score']:.3f}"
                            st.markdown(source_text)
                
                # Display web results
                if response.get('used_web_search') and response.get('web_results'):
                    with st.expander("🌐 Web Search Results"):
                        for i, result in enumerate(response['web_results'], 1):
                            st.markdown(f"**{i}. [{result['title']}]({result['url']})**")
                            st.caption(result['snippet'])
                
            except Exception as e:
                st.error(f"Error: {e}")

# Footer
st.divider()
col1, col2, col3 = st.columns(3)
with col1:
    st.caption(f"💾 {stats.get('total_chunks', 0)} chunks indexed")
with col2:
    settings = get_settings()
    st.caption(f"🤖 Model: {settings.chat_model}")
with col3:
    st.caption(f"💬 {len(st.session_state.messages)} messages")
