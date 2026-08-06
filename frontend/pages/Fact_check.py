import os
import streamlit as st
import sys
from pathlib import Path

frontend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(frontend_dir))
from utils.api_client import DjangoAPIClient

st.set_page_config(page_title="Check Post - CheckMateAI", page_icon="🐦", layout="wide")

st.title("Check Social Media Post")
st.markdown("Verify posts from Twitter/X and other social media platforms")
st.markdown("---")

client = DjangoAPIClient()

if 'check_result' not in st.session_state:
    st.session_state.check_result = None
if 'is_loading' not in st.session_state:
    st.session_state.is_loading = False
if 'check_mode' not in st.session_state:
    st.session_state.check_mode = 'single'

col1, col2 = st.columns([1, 1])

with col1:
    mode_option = st.radio(
        "Check Mode",
        options=['single', 'user_history'],
        format_func=lambda x: "Single Post" if x == 'single' else "User Post History",
        key="mode_radio",
        horizontal=True
    )
    st.session_state.check_mode = mode_option

with col2:
    platform = st.selectbox(
        "Platform",
        options=['twitter', 'facebook', 'instagram', 'linkedin'],
        format_func=lambda x: x.capitalize(),
        key="platform_select"
    )

st.markdown("---")

if st.session_state.check_mode == 'single':
    st.markdown("### 📝 Single Post Check")

    post_input_method = st.radio(
        "Input Method",
        options=['url', 'text'],
        format_func=lambda x: "Post URL" if x == 'url' else "Post Text",
        horizontal=True
    )

    if post_input_method == 'url':
        post_url = st.text_input(
            "Post URL",
            placeholder="https://twitter.com/username/status/1234567890",
            help="Enter the full URL of the post",
            key="post_url_input"
        )

        # col1, col2, col3 = st.columns([2, 1, 2])
        # with col2:
            #submit_button = st.button("🔍 Check Post", use_container_width=True, type="primary")
            
#         if submit_button:
#             if not post_url:
#                 st.error("❌ Please enter a post URL!")
#             elif not post_url.startswith(('http://', 'https://')):
#                 st.error("❌ URL must start with http:// or https://")
#             else:
#                 st.session_state.is_loading = True
#                 with st.spinner("🔄 Fetching and analyzing post..."):
#                     result = client.check_post(post_url, platform)
#                     st.session_state.check_result = result
#                     st.session_state.is_loading = False

#     else:
#         post_text = st.text_area(
#             "Post Text",
#             placeholder="Paste the post content here...",
#             height=150,
#             help="Enter the text content of the post",
#             key="post_text_input"
#         )

#         col1, col2 = st.columns(2)
#         with col1:
#             post_author = st.text_input("Author (optional)", placeholder="@username")
#         with col2:
#             post_date = st.date_input("Post Date (optional)")

#         col1, col2, col3 = st.columns([2, 1, 2])
#         with col2:
#             submit_button = st.button("🔍 Check Post", use_container_width=True, type="primary")

#         if submit_button:
#             if not post_text or len(post_text.strip()) < 10:
#                 st.error("❌ Please enter post text (minimum 10 characters)!")
#             else:
#                 st.session_state.is_loading = True
#                 with st.spinner("🔄 Analyzing post..."):
#                     result = client.check_post_text(
#                         text=post_text,
#                         platform=platform,
#                         author=post_author if post_author else None,
#                         date=str(post_date) if post_date else None
#                     )
#                     st.session_state.check_result = result
#                     st.session_state.is_loading = False

# else:
#     st.markdown("### 👤 User Post History Check")

#     username = st.text_input(
#         "Username",
#         placeholder="@username or username",
#         help="Enter the username (with or without @)",
#         key="username_input"
#     )

#     col1, col2 = st.columns(2)
#     with col1:
#         post_limit = st.number_input(
#             "Number of posts to check",
#             min_value=1,
#             max_value=50,
#             value=10,
#             help="Maximum number of recent posts to analyze"
#         )

#     with col2:
#         analysis_mode = st.selectbox(
#             "Analysis Mode",
#             options=['detailed', 'summary'],
#             format_func=lambda x: "Detailed (each post)" if x == 'detailed' else "Summary (overall pattern)",
#             help="Choose how to analyze the posts"
#         )

#     col1, col2, col3 = st.columns([2, 1, 2])
#     with col2:
#         submit_button = st.button("🔍 Check User History", use_container_width=True, type="primary")

#     if submit_button:
#         if not username:
#             st.error("❌ Please enter a username!")
#         else:
#             clean_username = username.strip().lstrip('@')
#             st.session_state.is_loading = True
#             with st.spinner(f"🔄 Fetching posts from @{clean_username}..."):
#                 result = client.check_user_posts(
#                     username=clean_username,
#                     platform=platform,
#                     limit=post_limit,
#                     mode=analysis_mode
#                 )
#                 st.session_state.check_result = result
#                 st.session_state.is_loading = False

st.markdown("---")

if st.session_state.check_result:
    result = st.session_state.check_result

    if result.get('success'):
        data = result.get('data', {})

        if st.session_state.check_mode == 'single':
            post = data.get('post', {})
            verification = data.get('verification', {})

            st.success("✅ Post successfully analyzed!")

            col1, col2 = st.columns([2, 1])

            with col1:
                st.markdown("### 📄 Post Details")

                with st.container():
                    if post.get('author'):
                        st.markdown(f"**Author:** {post.get('author')}")

                    if post.get('date'):
                        st.markdown(f"**Posted:** {post.get('date')}")

                    if post.get('platform'):
                        st.markdown(f"**Platform:** {post.get('platform').capitalize()}")

                    st.markdown("**Content:**")
                    st.info(post.get('text', 'N/A'))

                    if post.get('engagement'):
                        engagement = post.get('engagement')
                        st.markdown("**Engagement:**")
                        col_a, col_b, col_c = st.columns(3)
                        with col_a:
                            st.metric("Likes", engagement.get('likes', 0))
                        with col_b:
                            st.metric("Retweets", engagement.get('retweets', 0))
                        with col_c:
                            st.metric("Replies", engagement.get('replies', 0))

            with col2:
                st.markdown("### 🎯 Verification")

                verdict = verification.get('verdict', 'unknown')
                confidence = verification.get('confidence', 0)

                if verdict == 'true':
                    st.success(f"✅ **TRUE**")
                elif verdict == 'false':
                    st.error(f"❌ **FALSE**")
                elif verdict == 'misleading':
                    st.warning(f"⚠️ **MISLEADING**")
                else:
                    st.info(f"❓ **UNVERIFIED**")

                st.metric("Confidence", f"{confidence}%")

                if verification.get('fact_check_sources'):
                    st.metric("Sources Checked", len(verification.get('fact_check_sources')))

            st.markdown("---")

            if verification.get('explanation'):
                st.markdown("### 📝 Explanation")
                st.markdown(verification.get('explanation'))

            if verification.get('fact_check_sources'):
                st.markdown("### 🔗 Sources")
                sources = verification.get('fact_check_sources', [])
                for idx, source in enumerate(sources, 1):
                    with st.expander(f"Source {idx}: {source.get('title', 'Untitled')}"):
                        st.markdown(f"**URL:** {source.get('url')}")
                        st.markdown(f"**Credibility:** {source.get('credibility', 'N/A')}")
                        if source.get('summary'):
                            st.markdown(f"**Summary:** {source.get('summary')}")

            if verification.get('claims'):
                st.markdown("### 📊 Extracted Claims")
                for idx, claim in enumerate(verification.get('claims', []), 1):
                    with st.expander(f"Claim {idx}"):
                        st.markdown(f"**Text:** {claim.get('text')}")
                        st.markdown(f"**Status:** {claim.get('status')}")
                        if claim.get('evidence'):
                            st.markdown(f"**Evidence:** {claim.get('evidence')}")

        else:
            user_data = data.get('user', {})
            posts = data.get('posts', [])
            analysis = data.get('analysis', {})

            st.success(f"✅ Analyzed {len(posts)} posts from @{user_data.get('username')}")

            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Posts", len(posts))
            with col2:
                st.metric("Verified True", analysis.get('true_count', 0))
            with col3:
                st.metric("Verified False", analysis.get('false_count', 0))
            with col4:
                st.metric("Misleading", analysis.get('misleading_count', 0))

            st.markdown("---")

            if analysis.get('overall_credibility'):
                st.markdown("### 📊 Overall Credibility Score")
                credibility = analysis.get('overall_credibility')
                st.progress(credibility / 100)
                st.markdown(f"**Score:** {credibility}/100")

            if analysis.get('patterns'):
                st.markdown("### 🔍 Detected Patterns")
                for pattern in analysis.get('patterns', []):
                    st.info(f"• {pattern}")

            if analysis.get('summary'):
                st.markdown("### 📝 Summary")
                st.markdown(analysis.get('summary'))

            st.markdown("### 📄 Individual Posts")

            if analysis_mode == 'detailed':
                for idx, post in enumerate(posts, 1):
                    with st.expander(f"Post {idx} - {post.get('date', 'Unknown date')}"):
                        st.markdown(f"**Content:** {post.get('text')}")

                        if post.get('verification'):
                            verification = post.get('verification')
                            verdict = verification.get('verdict', 'unknown')

                            if verdict == 'true':
                                st.success(f"Verdict: TRUE ({verification.get('confidence')}%)")
                            elif verdict == 'false':
                                st.error(f"Verdict: FALSE ({verification.get('confidence')}%)")
                            elif verdict == 'misleading':
                                st.warning(f"Verdict: MISLEADING ({verification.get('confidence')}%)")

                            if verification.get('explanation'):
                                st.markdown(f"**Explanation:** {verification.get('explanation')}")
            else:
                for idx, post in enumerate(posts, 1):
                    with st.expander(f"Post {idx}"):
                        st.markdown(post.get('text'))
                        st.caption(f"Posted: {post.get('date', 'Unknown')}")

        st.markdown("---")

        col1, col2 = st.columns(2)
        with col1:
            if st.button("💾 Save to Knowledge Base", use_container_width=True):
                with st.spinner("Saving..."):
                    save_result = client.save_post_check(st.session_state.check_result)
                    if save_result.get('success'):
                        st.success("✅ Saved to knowledge base!")
                        st.balloons()
                    else:
                        st.error(f"❌ Error: {save_result.get('error')}")

        with col2:
            if st.button("🔄 Check Another", use_container_width=True):
                st.session_state.check_result = None
                st.rerun()

    else:
        st.error(f"❌ Error: {result.get('error', 'Unknown error occurred')}")

        status_code = result.get('status_code')

        if status_code == 503:
            st.warning("⚠️ Backend is not responding. Make sure Django server is running.")
        elif status_code == 404:
            st.info("💡 The post or user might not exist or be inaccessible.")
        elif status_code == 429:
            st.info("💡 Rate limit reached. Please try again later.")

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
        st.markdown("#### 1️⃣ Select Mode")
        st.markdown("Choose single post or user history analysis")

    with col2:
        st.markdown("#### 2️⃣ Enter Data")
        st.markdown("Provide post URL, text, or username")

    with col3:
        st.markdown("#### 3️⃣ Review Results")
        st.markdown("Get detailed fact-checking analysis")

    st.markdown("---")

    with st.expander("ℹ️ Supported Features"):
        st.markdown("""
        - **Single Post Verification**: Check individual posts for accuracy
        - **User History Analysis**: Analyze patterns in user's posting history
        - **Multi-Platform Support**: Twitter/X, Facebook, Instagram, LinkedIn
        - **Claim Extraction**: Automatically identify verifiable claims
        - **Source Verification**: Cross-reference with reliable sources
        - **Credibility Scoring**: Rate overall trustworthiness
        """)

    with st.expander("📌 Tips"):
        st.markdown("""
        - Public posts work best for verification
        - User history analysis shows patterns over time
        - Links to fact-checking sites improve accuracy
        - Recent posts are easier to verify than old ones
        - Platform rate limits may apply
        """)

st.markdown("---")
st.markdown("*Powered by CheckMateAI*")