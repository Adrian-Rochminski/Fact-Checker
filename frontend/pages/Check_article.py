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
if 'selected_statement' not in st.session_state:
    st.session_state.selected_statement = None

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
        st.session_state.selected_statement = None
        with st.spinner("🔄 Fetching and analyzing article..."):
            result = client.check_article(url_input)
            st.session_state.check_result = result
            st.session_state.is_loading = False

st.markdown("---")

if st.session_state.check_result:
    result = st.session_state.check_result

    if result.get('success'):
        data = result.get('data', {})
        content = data.get('content', '')
        statements = data.get('statements', [])
        errors = data.get('errors', [])

        if errors:
            for error in errors:
                st.warning(f"⚠️ {error}")

        st.success(f"✅ Article analyzed! Found {len(statements)} statements to verify")

        verdict_counts = {
            'TRUE': 0,
            'FALSE': 0,
            'MISLEADING': 0,
            'UNVERIFIED': 0
        }

        for stmt in statements:
            verdict = stmt.get('verdict', 'UNVERIFIED')
            if verdict in verdict_counts:
                verdict_counts[verdict] += 1

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("✅ True", verdict_counts['TRUE'], delta=None)
        with col2:
            st.metric("❌ False", verdict_counts['FALSE'], delta=None)
        with col3:
            st.metric("⚠️ Misleading", verdict_counts['MISLEADING'], delta=None)
        with col4:
            st.metric("❓ Unverified", verdict_counts['UNVERIFIED'], delta=None)

        st.markdown("---")

        tab1, tab2 = st.tabs(["📄 Annotated Article", "📊 Statement List"])

        with tab1:
            st.markdown("### Article with Fact-Check Annotations")
            st.caption("Click on highlighted statements to see details")


            def get_verdict_color(verdict):
                colors = {
                    'TRUE': '#d4edda',
                    'FALSE': '#f8d7da',
                    'MISLEADING': '#fff3cd',
                    'UNVERIFIED': '#e7f3ff'
                }
                return colors.get(verdict, '#f8f9fa')


            def get_verdict_icon(verdict):
                icons = {
                    'TRUE': '✅',
                    'FALSE': '❌',
                    'MISLEADING': '⚠️',
                    'UNVERIFIED': '❓'
                }
                return icons.get(verdict, '•')


            annotated_html = f"""
            <style>
                .article-container {{
                    background: white;
                    padding: 30px;
                    border-radius: 10px;
                    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
                    line-height: 1.8;
                    font-size: 16px;
                }}
                .statement-highlight {{
                    padding: 4px 8px;
                    border-radius: 4px;
                    cursor: pointer;
                    transition: all 0.3s ease;
                    border-left: 4px solid;
                    margin: 2px 0;
                    display: inline-block;
                }}
                .statement-highlight:hover {{
                    opacity: 0.8;
                    transform: translateX(2px);
                }}
                .verdict-true {{
                    background-color: {get_verdict_color('TRUE')};
                    border-left-color: #28a745;
                }}
                .verdict-false {{
                    background-color: {get_verdict_color('FALSE')};
                    border-left-color: #dc3545;
                }}
                .verdict-misleading {{
                    background-color: {get_verdict_color('MISLEADING')};
                    border-left-color: #ffc107;
                }}
                .verdict-unverified {{
                    background-color: {get_verdict_color('UNVERIFIED')};
                    border-left-color: #17a2b8;
                }}
                .statement-number {{
                    display: inline-block;
                    background: rgba(0,0,0,0.1);
                    border-radius: 50%;
                    width: 24px;
                    height: 24px;
                    text-align: center;
                    line-height: 24px;
                    font-size: 12px;
                    font-weight: bold;
                    margin-right: 6px;
                }}
            </style>
            <div class="article-container">
            """

            current_pos = 0
            content_parts = []

            sorted_statements = sorted(
                enumerate(statements),
                key=lambda x: content.find(x[1].get('statement_text', ''))
            )

            for idx, statement in sorted_statements:
                statement_text = statement.get('statement_text', '')
                if not statement_text or statement_text not in content:
                    continue

                statement_pos = content.find(statement_text, current_pos)
                if statement_pos == -1:
                    continue

                content_parts.append(content[current_pos:statement_pos])

                verdict = statement.get('verdict', 'UNVERIFIED')
                verdict_class = f"verdict-{verdict.lower()}"
                icon = get_verdict_icon(verdict)

                highlighted = f"""
                <span class="statement-highlight {verdict_class}" 
                      id="statement-{idx}" 
                      title="Click to see details">
                    <span class="statement-number">{icon}</span>{statement_text}
                </span>
                """
                content_parts.append(highlighted)

                current_pos = statement_pos + len(statement_text)

            content_parts.append(content[current_pos:])
            annotated_html += ''.join(content_parts)
            annotated_html += "</div>"

            st.markdown(annotated_html, unsafe_allow_html=True)

            st.markdown("---")
            st.markdown("### 💡 Legend")
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.markdown("✅ **True** - Verified accurate")
            with col2:
                st.markdown("❌ **False** - Verified incorrect")
            with col3:
                st.markdown("⚠️ **Misleading** - Partially true/context missing")
            with col4:
                st.markdown("❓ **Unverified** - Cannot confirm")

        with tab2:
            st.markdown("### All Statements")

            for idx, statement in enumerate(statements):
                verdict = statement.get('verdict', 'UNVERIFIED')
                statement_text = statement.get('statement_text', '')
                source_text = statement.get('source_text', '')
                sources = statement.get('sources_links', [])
                similar = statement.get('similar_links', [])

                if verdict == 'TRUE':
                    verdict_color = 'green'
                    verdict_icon = '✅'
                elif verdict == 'FALSE':
                    verdict_color = 'red'
                    verdict_icon = '❌'
                elif verdict == 'MISLEADING':
                    verdict_color = 'orange'
                    verdict_icon = '⚠️'
                else:
                    verdict_color = 'blue'
                    verdict_icon = '❓'

                with st.expander(f"{verdict_icon} Statement {idx + 1}: {statement_text[:80]}...", expanded=(idx == 0)):
                    col1, col2 = st.columns([3, 1])

                    with col1:
                        st.markdown(f"**Statement:**")
                        st.info(statement_text)

                        if source_text and source_text != statement_text:
                            st.markdown(f"**Source Context:**")
                            st.caption(source_text)

                    with col2:
                        st.markdown(f"**Verdict:**")
                        if verdict == 'TRUE':
                            st.success(f"{verdict_icon} {verdict}")
                        elif verdict == 'FALSE':
                            st.error(f"{verdict_icon} {verdict}")
                        elif verdict == 'MISLEADING':
                            st.warning(f"{verdict_icon} {verdict}")
                        else:
                            st.info(f"{verdict_icon} {verdict}")

                    if sources:
                        st.markdown("**📚 Verification Sources:**")
                        for source_url in sources:
                            st.markdown(f"- [{source_url}]({source_url})")

                    if similar:
                        st.markdown("**🔗 Similar Articles:**")
                        for similar_url in similar:
                            st.markdown(f"- [{similar_url}]({similar_url})")

                    if not sources and not similar:
                        st.caption("No sources available for this statement")

        st.markdown("---")

        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("💾 Save Analysis", use_container_width=True):
                with st.spinner("Saving analysis..."):
                    save_result = client.save_article_analysis(
                        content=content,
                        statements=statements,
                        url=url_input
                    )
                    if save_result.get('success'):
                        st.success("✅ Analysis saved!")
                        st.balloons()
                    else:
                        st.error(f"❌ Error: {save_result.get('error')}")

        with col2:
            if st.button("📥 Export Results", use_container_width=True):
                import json

                export_data = {
                    'url': url_input,
                    'content': content,
                    'statements': statements,
                    'summary': verdict_counts
                }
                st.download_button(
                    label="Download JSON",
                    data=json.dumps(export_data, indent=2),
                    file_name=f"fact_check_{url_input.split('/')[-1]}.json",
                    mime="application/json"
                )

        with col3:
            if st.button("🔄 Check Another Article", use_container_width=True):
                st.session_state.check_result = None
                st.session_state.selected_statement = None
                st.rerun()

    else:
        st.error(f"❌ Error: {result.get('error', 'Unknown error occurred')}")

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
        st.markdown("#### 2️⃣ AI Analysis")
        st.markdown("Our system extracts and verifies statements")

    with col3:
        st.markdown("#### 3️⃣ Review Results")
        st.markdown("See annotated article with fact-checks")

    st.markdown("---")

    with st.expander("ℹ️ Supported Features"):
        st.markdown("""
        - **Statement Extraction**: Automatically identifies verifiable claims
        - **Fact Verification**: Checks statements against reliable sources
        - **Visual Annotations**: Highlights statements with verdict colors
        - **Source Links**: Provides verification sources for each statement
        - **Export Results**: Download analysis in JSON format
        """)

    with st.expander("📌 Tips"):
        st.markdown("""
        - Longer articles may take more time to analyze
        - The system works best with news and factual articles
        - Articles behind paywalls might not be accessible
        - Click on highlighted statements to see verification details
        """)

st.markdown("---")
st.markdown("*Powered by CheckMateAI*")