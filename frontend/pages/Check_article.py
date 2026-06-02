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

        status_placeholder = st.empty()
        start_time = __import__('time').time()

        import threading
        result_holder = {}

        def run_check():
            result_holder['result'] = client.check_article(url_input)

        thread = threading.Thread(target=run_check, daemon=True)
        thread.start()

        while thread.is_alive():
            elapsed = int(__import__('time').time() - start_time)
            mins, secs = divmod(elapsed, 60)
            status_placeholder.info(f"🔄 Analyzing article... {mins}m {secs}s elapsed — this may take several minutes.")
            __import__('time').sleep(2)

        status_placeholder.empty()
        result = result_holder.get('result', {"success": False, "error": "No result returned"})
        st.session_state.check_result = result
        st.session_state.is_loading = False

st.markdown("---")

if st.session_state.check_result:
    result = st.session_state.check_result

    if result.get('success'):
        data = result.get('data', {})

        # Convert list-of-pairs to dict if needed (Django sometimes serializes dicts this way)
        if isinstance(data, list) and data and isinstance(data[0], (list, tuple)) and len(data[0]) == 2:
            data = dict(data)

        if isinstance(data, list):
            raw_statements = data
            article_title = ""
            article_url = url_input
        elif isinstance(data, dict):
            raw_statements = data.get('statements', data.get('content', []))
            if isinstance(raw_statements, str):
                raw_statements = []
            article_title = data.get('title', '')
            article_url = data.get('url', url_input)
        else:
            raw_statements = []
            article_title = ""
            article_url = url_input

        statements = [item for item in raw_statements if isinstance(item, dict)]

        if article_title:
            st.subheader(f"📰 {article_title}")

        VERDICT_CONFIG = {
            'TRUE':           ('✅', 'green',  '#d4edda', '#28a745'),
            'FALSE':          ('❌', 'red',    '#f8d7da', '#dc3545'),
            'MISLEADING':     ('⚠️', 'orange', '#fff3cd', '#ffc107'),
            'PARTIALLY_TRUE': ('🔶', 'orange', '#fff3cd', '#fd7e14'),
            'UNVERIFIABLE':   ('❓', 'blue',   '#e7f3ff', '#17a2b8'),
            'UNVERIFIED':     ('❓', 'blue',   '#e7f3ff', '#17a2b8'),
        }

        def get_cfg(verdict):
            return VERDICT_CONFIG.get(verdict.upper(), ('•', 'gray', '#f8f9fa', '#6c757d'))

        # Summary metrics
        verdict_counts = {}
        for stmt in statements:
            v = stmt.get('verdict', 'UNVERIFIED').upper()
            verdict_counts[v] = verdict_counts.get(v, 0) + 1

        st.success(f"✅ Article analyzed! Found {len(statements)} statements to verify")

        cols = st.columns(len(verdict_counts) or 1)
        for col, (verdict, count) in zip(cols, verdict_counts.items()):
            icon, *_ = get_cfg(verdict)
            col.metric(f"{icon} {verdict.title()}", count)

        st.markdown("---")

        tab1, tab2 = st.tabs(["📊 Statement List", "📄 Annotated Article"])

        # ── Tab 1: Statement cards ──────────────────────────────────────────
        with tab1:
            st.markdown("### All Statements")
            for idx, stmt in enumerate(statements):
                verdict = stmt.get('verdict', 'UNVERIFIED').upper()
                text = stmt.get('statement', stmt.get('statement_text', ''))
                source_text = stmt.get('source_text', '')
                explanation = stmt.get('explanation', '')
                confidence = stmt.get('confidence')
                key_evidence = stmt.get('key_evidence', [])
                web_sources = stmt.get('web_sources', stmt.get('sources_links', []))
                trusted_sources = stmt.get('trusted_sources', [])

                icon, color, bg, border = get_cfg(verdict)
                label = f"{icon} Statement {idx + 1}: {text[:80]}{'...' if len(text) > 80 else ''}"

                with st.expander(label, expanded=(idx == 0)):
                    col_left, col_right = st.columns([3, 1])

                    with col_left:
                        st.markdown("**Statement:**")
                        st.info(text)
                        if source_text:
                            st.markdown("**Source text from article:**")
                            st.caption(f'"{source_text}"')
                        if explanation:
                            st.markdown("**Explanation:**")
                            st.write(explanation)
                        if key_evidence:
                            st.markdown("**Key Evidence:**")
                            for ev in key_evidence:
                                st.markdown(f"> {ev}")

                    with col_right:
                        st.markdown("**Verdict:**")
                        if color == 'green':
                            st.success(f"{icon} {verdict}")
                        elif color == 'red':
                            st.error(f"{icon} {verdict}")
                        elif color == 'orange':
                            st.warning(f"{icon} {verdict}")
                        else:
                            st.info(f"{icon} {verdict}")

                        if confidence is not None:
                            st.metric("Confidence", f"{int(confidence * 100)}%")

                    all_sources = list(dict.fromkeys(web_sources + trusted_sources))
                    if all_sources:
                        st.markdown("**📚 Sources:**")
                        for src in all_sources:
                            st.markdown(f"- [{src}]({src})")

        # ── Tab 2: Full article with hover tooltips on source_text spans ────
        with tab2:
            import html as html_lib
            import streamlit.components.v1 as components

            article_content = data.get('content', '') if isinstance(data, dict) else ''

            if not article_content:
                st.info("No article content available for annotation.")
            else:
                st.markdown("### Annotated Article")
                st.caption("Hover over highlighted passages to see the fact-check details.")

                # Build a map of source_text -> replacement span
                replacements = []
                for stmt in statements:
                    src = stmt.get('source_text', '')
                    if not src or src not in article_content:
                        continue
                    verdict = stmt.get('verdict', 'UNVERIFIED').upper()
                    text = stmt.get('statement', stmt.get('statement_text', ''))
                    explanation = stmt.get('explanation', '')
                    confidence = stmt.get('confidence')
                    icon, _, bg, border = get_cfg(verdict)
                    conf_str = f" · {int(confidence * 100)}%" if confidence is not None else ""
                    tooltip = html_lib.escape(f"{icon} {verdict}{conf_str}\n\n📌 {text}\n\n💬 {explanation}")
                    replacements.append((src, verdict.lower(), bg, border, tooltip))

                # Replace longest first to avoid partial overlaps
                replacements.sort(key=lambda x: len(x[0]), reverse=True)

                # Placeholder approach: replace source_text in plain text, escape rest, restore spans
                marked = article_content
                placeholder_map = {}
                for i, (src, cls, bg, border, tooltip) in enumerate(replacements):
                    ph = f"|||PH{i}|||"
                    span = (
                        f'<span style="background:{bg};border-bottom:2px solid {border};'
                        f'padding:2px 3px;border-radius:3px;cursor:help;" '
                        f'class="fc" data-tooltip="{tooltip}">'
                        f'{html_lib.escape(src)}</span>'
                    )
                    marked = marked.replace(src, ph, 1)
                    placeholder_map[ph] = span

                # Escape plain text, then restore span placeholders (placeholders are safe ASCII)
                escaped = html_lib.escape(marked)
                for ph, span in placeholder_map.items():
                    escaped = escaped.replace(ph, span)

                paragraphs = ''.join(
                    f'<p style="margin:0 0 1em 0">{line}</p>'
                    for line in escaped.split('\n') if line.strip()
                )

                components.html(f"""
<!DOCTYPE html>
<html>
<head>
<style>
  body {{ font-family: sans-serif; font-size: 16px; line-height: 1.8;
          max-width: 860px; margin: 0; padding: 8px 16px; color: #262730; }}
  .fc {{ display: inline; }}
  .fc-tooltip {{
    display: none;
    position: fixed;
    background: #1e1e1e;
    color: #fff;
    padding: 10px 14px;
    border-radius: 8px;
    font-size: 13px;
    line-height: 1.6;
    max-width: 360px;
    white-space: pre-wrap;
    z-index: 9999;
    box-shadow: 0 4px 12px rgba(0,0,0,0.4);
    pointer-events: none;
  }}
</style>
</head>
<body>
<div id="tooltip" class="fc-tooltip"></div>
{paragraphs}
<script>
  const tip = document.getElementById('tooltip');
  document.querySelectorAll('.fc').forEach(el => {{
    el.addEventListener('mouseenter', e => {{
      tip.textContent = el.getAttribute('data-tooltip');
      tip.style.display = 'block';
    }});
    el.addEventListener('mousemove', e => {{
      tip.style.left = (e.clientX + 14) + 'px';
      tip.style.top  = (e.clientY + 14) + 'px';
    }});
    el.addEventListener('mouseleave', () => {{ tip.style.display = 'none'; }});
  }});
</script>
</body>
</html>
""", height=max(600, len(article_content) // 4), scrolling=True)

                # Legend
                st.markdown("---")
                lcols = st.columns(5)
                for col, (v, (ico, _, bg, brd)) in zip(lcols, VERDICT_CONFIG.items()):
                    col.markdown(
                        f'<span style="background:{bg};border-bottom:2px solid {brd};'
                        f'padding:2px 6px;border-radius:3px;font-size:13px;">'
                        f'{ico} {v}</span>',
                        unsafe_allow_html=True
                    )

        st.markdown("---")
        col1, col2 = st.columns(2)
        with col1:
            import json
            st.download_button(
                label="📥 Export JSON",
                data=json.dumps(data if isinstance(data, dict) else {"statements": statements}, indent=2),
                file_name="fact_check_results.json",
                mime="application/json",
                use_container_width=True
            )
        with col2:
            if st.button("🔄 Check Another Article", use_container_width=True):
                st.session_state.check_result = None
                st.rerun()

    else:
        st.error(f"❌ Error: {result.get('error', 'Unknown error occurred')}")

        status_code = result.get('status_code')
        if status_code == 503:
            st.warning("⚠️ Backend is not responding. Make sure Django server is running.")
        elif status_code == 404:
            st.info("💡 The URL might be invalid or the page doesn't exist.")
        elif status_code == 408:
            st.info("💡 Request timed out. The analysis took too long — try a shorter article.")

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
st.markdown("*Powered by CheckMateAI*")
