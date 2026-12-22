
import streamlit as st
from launch import launch_research_graph
from src.utils import format_final_markdown, concat_article
from src.history import (
    initialize_history_db,
    save_research,
    get_research_history,
    get_research_by_id
)
from datetime import datetime
import re
from src.pdf_export import build_article_pdf

st.set_page_config(
    page_title="Research Assistant",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded"
)

initialize_history_db()


# -------------------------
# Styling
# -------------------------

st.markdown("""
<style>
    .block-container {
        max-width: 1000px;
        padding-top: 2rem;
    }

    .article-container {
        line-height: 1.8;
    }
</style>
""", unsafe_allow_html=True)


# -------------------------
# Session state
# -------------------------

if "article" not in st.session_state:
    st.session_state.article = None

if "topic" not in st.session_state:
    st.session_state.topic = ""

if "research_started" not in st.session_state:
    st.session_state.research_started = False

if "selected_history_id" not in st.session_state:
    st.session_state.selected_history_id = None

# -------------------------
# Backend
# -------------------------

def run_research(topic: str):
    return launch_research_graph(topic)


# -------------------------
# Article rendering
# -------------------------

def render_article(article: dict):
    mapped_pieces, mapped_sources = format_final_markdown(
        article=article["body"] + article["conclusion"]
    )

    st.markdown(article["introduction"])
    for i, piece in mapped_pieces.items():

        sources = mapped_sources.get(i)

        if sources:
            st.markdown(piece)
            with st.expander("View paragraph sources"):
                for url in sources.splitlines():
                    if url.strip():
                        st.markdown(f"- {url.strip()}")
    st.markdown(article["conclusion"])


# -------------------------
# Sidebar
# -------------------------

with st.sidebar:
    st.title("🔬 Research Assistant")
    st.caption("AI-powered research and article generation")

    st.divider()

    if st.button("＋ New Research", use_container_width=True):
        st.session_state.article = None
        st.session_state.topic = ""
        st.session_state.research_started = False
        st.session_state.selected_history_id = None
        st.session_state.topic_input = ""
        st.rerun()

    st.divider()

    st.markdown("### About")
    st.caption(
        "Enter a research topic and the assistant will "
        "research web sources and generate a comprehensive article."
    )

    st.divider()

    st.markdown("### Research History")

    history = get_research_history()

    if not history:
        st.caption("No research articles yet.")
    else:
        for research_id, topic, created_at in history:

            # Format timestamp for display
            timestamp = datetime.fromisoformat(
                created_at
            ).strftime("%d %b %Y, %I:%M %p")

            # Highlight currently selected article
            is_selected = (
                st.session_state.selected_history_id == research_id
            )

            if st.button(
                f"{'📄' if not is_selected else '📖'} {topic}",
                key=f"history_{research_id}",
                use_container_width=True,
                type="primary" if is_selected else "secondary"
            ):
                record = get_research_by_id(research_id)

                if record:
                    _, saved_topic, saved_introduction, saved_body, saved_conclusion, _ = record

                    st.session_state.article = {
                        "introduction": saved_introduction,
                        "body": saved_body,
                        "conclusion": saved_conclusion
                    }
                    st.session_state.topic = saved_topic
                    st.session_state.research_started = False
                    st.session_state.selected_history_id = research_id
                    st.session_state.topic_input = saved_topic

                    st.rerun()

            st.caption(timestamp)

# -------------------------
# Main interface
# -------------------------

st.title("Research Assistant")
st.caption("Explore topics. Discover insights. Generate articles.")

st.markdown("### What would you like to research?")

topic = st.text_input(
    "Research topic",
    placeholder="e.g., Multimodal AI and its applications in healthcare",
    label_visibility="collapsed",
    disabled=(
        st.session_state.research_started
        or st.session_state.article is not None
    ),
    key="topic_input"
)

# Download button — accessible before the article
if st.session_state.article:
    pdf_bytes = build_article_pdf(
        topic=st.session_state.topic,
        article=concat_article(st.session_state.article)
    )

    filename = re.sub(
        r'[^\w\-]+',
        '_',
        st.session_state.topic
    ).strip('_')

    st.download_button(
        label="📥 Download Article as PDF",
        data=pdf_bytes,
        file_name=f"{filename or 'research_article'}.pdf",
        mime="application/pdf",
        type="primary",
        use_container_width=True,
        key="download_pdf_top"
    )

if st.button(
    "Start Research",
    type="primary",
    use_container_width=True,
    disabled=(
        not topic.strip()
        or st.session_state.research_started
        or st.session_state.article is not None
    )
):
    st.session_state.topic = topic.strip()
    st.session_state.research_started = True
    st.rerun()


# -------------------------
# Research execution
# -------------------------

if st.session_state.research_started and st.session_state.article is None:

    st.divider()

    st.markdown(f"### Researching: {st.session_state.topic}")

    status = st.status(
        "Initializing research...",
        expanded=True
    )

    stage_display = status.empty()
    active_nodes = set()

    node_labels = {
        "generate_analysts": "Generating analyst perspectives",
        "generate_question": "Generating interview questions",
        "search_wikipedia": "Searching Wikipedia",
        "search_web": "Searching the web",
        "generate_answer": "Generating analyst answers",
        "answer_validation_check": "Validating analyst answers",
        "save_interview": "Saving interviews",
        "write_section": "Writing article sections",
        "finalize_report": "Finalizing research article"
    }

    def update_stage(node_name, phase, error_message=None):
        label = node_labels.get(
            node_name,
            node_name.replace("_", " ").title()
        )

        if phase == "started":
            active_nodes.add(label)
        else:
            active_nodes.discard(label)

        if phase == "failed":
            # stage_display.error(f"Failed: {label}")
            print(f"\n[STREAMLIT ERROR]: Failed: {label}\nMessage: {error_message}")

        elif active_nodes:
            stage_display.write(
                "Currently executing:\n" +
                "\n".join(f"- {node}" for node in active_nodes)
            )

        else:
            stage_display.write(f"Completed: {label}")

    try:
        result = launch_research_graph(
            st.session_state.topic,
            on_stage=update_stage
        )

        if not isinstance(result, dict) \
        or not result.get("introduction", None) or not isinstance(result["introduction"], str) or not result["introduction"].strip()\
        or not result.get("body", None) or not isinstance(result["body"], str) or not result["body"].strip()\
        or not result.get("conclusion", None) or not isinstance(result["conclusion"], str) or not result["conclusion"].strip():
            raise ValueError("Article generation returned an empty result.")

        st.session_state.article = result

        status.update(
            label="Research completed!",
            state="complete",
            expanded=False
        )

        # Save article independently
        try:
            research_id = save_research(
                topic=st.session_state.topic,
                introduction=result["introduction"],
                body=result["body"],
                conclusion=result["conclusion"]
            )

            st.session_state.selected_history_id = research_id

            # Refresh the UI and sidebar
            st.rerun()

        except Exception as db_error:
            print(f"\n[DATABASE ERROR]: {str(db_error)}\n")
            st.warning(
                "Your article was generated successfully, "
                "but could not be saved to research history."
            )

    except Exception as e:
        status.update(
            label="Research failed!",
            state="error",
            expanded=True
        )
        print(f"\n[STREAMLIT ERROR]: {str(e)}\n")
        st.error("OOPS! Something went wrong on server side. Please try again later.")
        st.session_state.research_started = False


# -------------------------
# Display article
# -------------------------

if st.session_state.article:

    st.divider()

    render_article(st.session_state.article)

    # Generate PDF
    pdf_bytes = build_article_pdf(
        topic=st.session_state.topic,
        article=concat_article(st.session_state.article)
    )

    # Create a safe filename
    filename = re.sub(
        r'[^\w\-]+',
        '_',
        st.session_state.topic
    ).strip('_')

    st.download_button(
        label="📥 Download Article as PDF",
        data=pdf_bytes,
        file_name=f"{filename}.pdf",
        mime="application/pdf",
        type="primary",
        use_container_width=True,
        key="download_pdf_bottom"
    )
