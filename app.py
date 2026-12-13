
import streamlit as st
from launch import launch_research_graph
from src.utils import format_final_markdown


st.set_page_config(
    page_title="Research Assistant",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded"
)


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


# -------------------------
# Backend
# -------------------------

def run_research(topic: str):
    return launch_research_graph(topic)


# -------------------------
# Article rendering
# -------------------------

def render_article(article: str):
    mapped_pieces, mapped_sources = format_final_markdown(
        article=article
    )

    for i, piece in mapped_pieces.items():
        st.markdown(piece)

        sources = mapped_sources.get(i)

        if sources:
            with st.expander("View paragraph sources"):
                for url in sources.splitlines():
                    if url.strip():
                        st.markdown(f"- {url.strip()}")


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
        st.rerun()

    st.divider()

    st.markdown("### About")
    st.caption(
        "Enter a research topic and the assistant will "
        "research web sources and generate a comprehensive article."
    )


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
    disabled=st.session_state.research_started
)

if st.button(
    "Start Research",
    type="primary",
    use_container_width=True,
    disabled=not topic.strip() or st.session_state.research_started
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

        if not isinstance(result, str) or not result.strip():
            raise ValueError("Article generation returned an empty result.")

        st.session_state.article = result

        status.update(
            label="Research completed!",
            state="complete",
            expanded=False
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

    # st.markdown(f"## {st.session_state.topic}")

    render_article(st.session_state.article)
