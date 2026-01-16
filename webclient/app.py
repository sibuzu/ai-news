import streamlit as st
import sys
import os
import pandas as pd

# Add parent directory to path to import backend
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from webclient.backend import DBClient

st.set_page_config(layout="wide", page_title="AiDB Web Client")

# Initialize Session State
if 'db_client' not in st.session_state:
    try:
        st.session_state.db_client = DBClient()
    except Exception as e:
        st.error(f"Failed to connect to database: {e}")

# Styling
st.markdown("""
<style>
    .stApp {
        background-color: #f0f2f6;
    }
    .main-header {
        font-size: 2.5rem;
        color: #333;
        text-align: center;
        margin-bottom: 2rem;
    }
    .news-card {
        background-color: white;
        padding: 20px;
        border-radius: 10px;
        margin-bottom: 20px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .news-title {
        font-size: 1.2rem;
        font-weight: bold;
        color: #1f77b4;
    }
    .news-meta {
        font-size: 0.9rem;
        color: #666;
        margin-bottom: 10px;
    }
    .news-summary {
        margin-top: 10px;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.title("Settings")
    days_ago = st.number_input("最近天數 (Days)", min_value=1, max_value=365, value=30)
    max_results_input = st.number_input("最多筆數 (Max Results)", min_value=1, max_value=100, value=10)
    
    # "Line limit" control as requested
    max_display_lines = st.slider("顯示行數限制 (Max Display Lines)", min_value=10, max_value=1000, value=300, 
                                  help="一次回答最多只列出多少行，避免太多筆數網頁顯示不下。")

# Main Content
st.markdown('<div class="main-header">AiDB News Search</div>', unsafe_allow_html=True)

query = st.text_input("請輸入查詢 (自然語言)", placeholder="例如：我要找台積電法說會新聞")

if query:
    if 'db_client' in st.session_state:
        with st.spinner('Searching...'):
            results = st.session_state.db_client.search_news(query, days_ago, max_results_input)
            
        if results:
            st.success(f"Found {len(results)} results")
            
            # Prepare Markdown content for download/copy
            full_markdown = ""
            
            # Display Loop
            for i, item in enumerate(results):
                # Construct Markdown Entry
                md_entry = f"""
## {i+1}. {item['title']}
 + **Date:** {item['date']}
 + **Source:** {item['source']}
 + **Keyword:** {item['keywords']}
 + **URL:** {item['url']}
 + **Summary:** {item['summary']}
"""
                full_markdown += md_entry + "\n\n"
                
                # Render UI Card
                with st.container():
                     st.markdown(f"""
                    <div class="news-card">
                        <div class="news-title">{i+1}. <a href="{item['url']}" target="_blank">{item['title']}</a></div>
                        <div class="news-meta">
                            Date: {item['date']} | Source: {item['source']} | Keywords: {item['keywords']}
                        </div>
                        <div class="news-summary">
                            {item['summary']}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

            # Controls area (Copy/Download/Lines)
            col1, col2 = st.columns([1, 1])
            with col1:
                st.download_button(
                    label="Download Results (MD)",
                    data=full_markdown,
                    file_name="search_results.md",
                    mime="text/markdown"
                )
            
            # Since implementing a true "Copy to Clipboard" button in Streamlit without custom JS/Component 
            # is tricky, we provide a code block that allows easy copying.
            with st.expander("View Raw Markdown (Copy Here)"):
                # Apply line limit logic to the displayed raw text
                # We split by newlines and slice
                lines = full_markdown.split('\n')
                if len(lines) > max_display_lines:
                    displayed_text = "\n".join(lines[:max_display_lines]) + "\n... (Truncated due to line limit) ..."
                else:
                    displayed_text = full_markdown
                    
                st.code(displayed_text, language="markdown")
                
        else:
            st.info("No results found. Try adjusting your query or date range.")
    else:
        st.error("Database connection not initialized.")

