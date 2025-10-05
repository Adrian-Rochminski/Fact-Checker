import os
import streamlit as st
import sys
from pathlib import Path
frontend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(frontend_dir))
from utils.api_client import DjangoAPIClient

st.set_page_config(page_title="Check Article - CheckMateAI", page_icon="🔍", layout="wide")

st.title("🔍 Check Article from URL")
st.markdown("Extract and analyze article content from any URL")
st.markdown("---")

client = DjangoAPIClient()

if 'check_result' not in st.session_state:
    st.session_state.check_result = None
if 'is_loading' not in st.session_state:
    st.session_state.is_loading = False

url_input = st.text_input(
    "Article URL",
    placeholder="https://example.com/article-title",
    help="Enter the full URL of the article you want to check",
    key="url_input"
)

col1, col2, col3 = st.columns([2, 1, 2])
with col2:
    submit_button = st.button("🚀 Check Article", use_container_width=True, type="primary")

if submit_button:
    if not url_input:
        st.error("❌ Please enter a URL!")
    elif not url_input.startswith(('http://', 'https://')):
        st.error("❌ URL must start with http:// or https://")
    else:
        st.session_state.is_loading = True
        with st.spinner("🔄 Fetching and analyzing article..."):
            result = client.check_article(url_input)
            st.session_state.check_result = result
            st.session_state.is_loading = False

st.markdown("---")

if st.session_state.check_result:
    result = st.session_state.check_result

    if result.get('success'):
        data = result.get('data', {})
        article = data.get('article', {})

        st.success("✅ Article successfully extracted!")

        col1, col2 = st.columns([2, 1])

        with col1:
            st.markdown("### 📄 Article Details")

            with st.container():
                st.markdown(f"**Title:** {article.get('title', 'N/A')}")

                if article.get('author'):
                    st.markdown(f"**Author:** {article.get('author')}")

                if article.get('published_date'):
                    st.markdown(f"**Published:** {article.get('published_date')}")

                if article.get('language'):
                    st.markdown(f"**Language:** {article.get('language').upper()}")

                if article.get('tags'):
                    tags_str = ", ".join(article.get('tags', []))
                    st.markdown(f"**Tags:** {tags_str}")

                if article.get('categories'):
                    cats_str = ", ".join(article.get('categories', []))
                    st.markdown(f"**Categories:** {cats_str}")

        with col2:
            st.markdown("### 📊 Metadata")

            content_length = len(article.get('content', ''))
            word_count = len(article.get('content', '').split())

            st.metric("Content Length", f"{content_length} chars")
            st.metric("Word Count", f"{word_count} words")

            if article.get('description'):
                st.metric("Has Description", "✅ Yes")
            else:
                st.metric("Has Description", "❌ No")

        st.markdown("---")

        st.markdown("### 📝 Content Preview")
        content = article.get('content', '')
        if content:
            preview_length = min(len(content), 1000)
            with st.expander("Click to view content", expanded=True):
                st.text_area(
                    "Article Content",
                    value=content[:preview_length] + ("..." if len(content) > preview_length else ""),
                    height=300,
                    disabled=True,
                    label_visibility="collapsed"
                )
                if len(content) > preview_length:
                    st.info(f"Showing first {preview_length} characters of {len(content)} total")

        if article.get('description'):
            st.markdown("### 📋 Description")
            st.info(article.get('description'))

        st.markdown("---")

        col1, col2 = st.columns(2)
        with col1:
            if st.button("➕ Add to Knowledge Base", use_container_width=True):
                with st.spinner("Adding to knowledge base..."):
                    add_result = client.add_article(
                        content=article.get('content'),
                        title=article.get('title'),
                        metadata={
                            'author': article.get('author'),
                            'source_url': article.get('source_url'),
                            'published_date': article.get('published_date'),
                            'language': article.get('language'),
                            'tags': article.get('tags', []),
                            'categories': article.get('categories', [])
                        }
                    )
                    if add_result.get('success'):
                        st.success("✅ Article added to knowledge base!")
                        st.balloons()
                    else:
                        st.error(f"❌ Error: {add_result.get('error')}")

        with col2:
            if st.button("🔄 Check Another Article", use_container_width=True):
                st.session_state.check_result = None
                st.rerun()

    else:
        st.error(f"❌ Error: {result.get('error', 'Unknown error occurred')}")

        error_code = result.get('error_code')
        status_code = result.get('status_code')

        if status_code == 503:
            st.warning("⚠️ Backend is not responding. Make sure Django server is running.")
        elif status_code == 404:
            st.info("💡 The URL might be invalid or the page doesn't exist.")
        elif status_code == 408:
            st.info("💡 Request timeout. The website might be slow or unreachable.")

        if result.get('details'):
            with st.expander("🔍 Error Details"):
                st.json(result['details'])

        if st.button("🔄 Try Again", use_container_width=True):
            st.session_state.check_result = None
            st.rerun()

else:
    st.markdown("### 💡 How it works")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("#### 1️⃣ Enter URL")
        st.markdown("Paste the article URL in the field above")

    with col2:
        st.markdown("#### 2️⃣ Extract Content")
        st.markdown("Our system fetches and parses the article")

    with col3:
        st.markdown("#### 3️⃣ Review & Save")
        st.markdown("Check the results and add to your knowledge base")

    st.markdown("---")

    with st.expander("ℹ️ Supported Features"):
        st.markdown("""
        - **Automatic extraction** of title, author, date, and content
        - **Metadata parsing** including tags and categories
        - **Language detection**
        - **Content validation** ensuring quality articles
        - **Direct integration** with knowledge base
        """)

    with st.expander("📌 Tips"):
        st.markdown("""
        - Make sure the URL is publicly accessible
        - The system works best with standard news and blog articles
        - Articles behind paywalls might not be accessible
        - Minimum content length: 50 characters
        """)

st.markdown("---")
st.markdown("*Powered by CheckMateAI*")