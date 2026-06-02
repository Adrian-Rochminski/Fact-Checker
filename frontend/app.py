import streamlit as st
from utils.api_client import DjangoAPIClient
import os
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="CheckMateAI - Fact Checking System", page_icon="🔍", layout="wide",
                   initial_sidebar_state="expanded")


def check_backend_connection():
    client = DjangoAPIClient()
    result = client.health_check()
    return result.get('success', False)


def main():
    st.title("🔍 CheckMateAI")
    st.markdown("### Multi-Agent Fact Checking System")
    st.markdown("---")

    backend_status = check_backend_connection()

    col1, col2 = st.columns([3, 1])

    with col1:
        st.markdown("## Welcome to CheckMateAI")
        st.markdown("""
        CheckMateAI is an advanced fact-checking system powered by multiple AI agents.

        **Features:**
        - 📝 **Check Articles** - Verify claims using AI agents and web sources
        - 📝 **Check Post** - Veryfi post of a specific user on twitter(Work in progress)
        - 📝 **Check User** - Verify posts history of specific user on twitter and give verdict about credibility(Work in progress)
        - 🤖 **Multi-Agent System** - Collaborative AI agents for accurate verification
        """)

        st.markdown("### Quick Start")
        st.markdown("""
        1. **Click  ""Go to Article Check""**  to go to Fact checking site 
        2. **Submit claims** for fact-checking
        3. **Review results** with detailed explanations and sources
        """)

    with col2:
        st.markdown("### System Status")
        if backend_status:
            st.success("✅ Backend Connected")
            st.info(f"🌐 API: {os.getenv('DJANGO_API_URL', 'http://localhost:8000/api/')}")
        else:
            st.error("❌ Backend Offline")
            st.warning("Please start Django server:\n```bash\npython manage.py runserver```")

        st.markdown("### Statistics")
        if backend_status:
            client = DjangoAPIClient()
            # fact_checks = client.get_all_fact_checks()
            # if fact_checks.get('success'):
            #     data = fact_checks.get('data', {})
            #     st.metric("Total Fact Checks", data.get('count', 0))
        else:
            st.metric("Total Fact Checks", "N/A")

    st.markdown("---")

    st.markdown("## 🚀 Get Started")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("### 📝 Check Article")
        st.markdown("Upload article and fact check content within this article .")
        if st.button("Go to Article Check", use_container_width=True):
            st.switch_page("pages/Check_article.py")

    with col2:
        st.markdown("### 🔍Check post")
        st.markdown("Submit claims for verification using our multi-agent AI system.")
        if st.button("Go to Post Check", use_container_width=True):
            st.switch_page("pages/Fact_check.py")

    with col3:
        st.markdown("### 📊 Check user")
        st.markdown("Verify user post creditibility.")
        if st.button("Go to User Check", use_container_width=True):
            pass
            #st.switch_page("pages/")

    st.markdown("---")

    with st.expander("ℹ️ About the System"):
        st.markdown("""
        **CheckMateAI** uses advanced natural language processing and multi-agent systems to verify claims:

        - **SearchAgent**: Finds relevant sources from the web and knowledge base
        - **AnalysisAgent**: Analyzes source credibility and extracts key information
        - **VerificationAgent**: Synthesizes findings into a final verdict

        """)

    with st.expander("⚙️ Configuration"):
        st.markdown(f"""
        **API Endpoint:** `{os.getenv('DJANGO_API_URL', 'http://localhost:8000/api/')}`

        To change configuration, edit your `.env` file:
        ```
        DJANGO_API_URL=http://localhost:8000/api/
        ```
        """)


if __name__ == "__main__":
    main()