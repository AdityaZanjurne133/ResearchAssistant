
import streamlit as st
from datetime import datetime
import re
import json

from launch import launch_research_graph
from src.utils import format_final_markdown, concat_article
from src.history import (
    initialize_history_db,
    save_research,
    update_research_evaluations,
    get_research_history,
    get_research_by_id
)
from src.evaluation.article_evaluator import evaluate_article
from src.evaluation.citation_evaluator import run_citation_evaluation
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

if "article_evaluation" not in st.session_state:
    st.session_state.article_evaluation = None

if "citation_evaluation" not in st.session_state:
    st.session_state.citation_evaluation = None

if "trace_file_dir" not in st.session_state:
    st.session_state.trace_file_dir = None

# -------------------------
# Backend
# -------------------------

def run_research(topic: str):
    return launch_research_graph(topic)

# -------------------------
# Article Evaluation
# -------------------------

def render_article_evaluation(evaluation):

    st.subheader("Article Quality")

    if not evaluation:
        st.markdown("Article evaluation pending")
        return

    metrics = [
        ("Interest Level", "interest_level"),
        ("Coherence and Organization", "coherence_and_organization"),
        ("Relevance and Focus", "relevance_and_focus"),
        ("Broad Coverage", "broad_coverage")
    ]

    col1, col2 = st.columns(2)

    for i, (label, key) in enumerate(metrics):
        data = evaluation["evaluation"][key]

        with [col1, col2][i % 2]:
            st.metric(
                label=label,
                value=f"{data['score']}/5"
            )

            st.progress(data["score"] / 5)

            with st.expander("View justification"):
                st.write(data["justification"])
    
    st.metric(
        "Average Article Score",
        f"{evaluation['average_score']:.2f}/5"
    )
    st.metric(
		"Article Word Count",
		f"{evaluation['original_word_count']}"
	)

def render_citation_evaluation(evaluation):

    st.subheader("Citation Support")

    if not evaluation:
        st.markdown("Citation evaluation pending")
        return

    # Coverage metrics
    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Sentences",
        evaluation["total_sentences"]
    )

    col2.metric(
        "Evaluated Sentences",
        evaluation["evaluated_sentences"]
    )

    col3.metric(
        "Evaluation Coverage",
        f"{evaluation['evaluation_coverage']:.1%}"
    )

    st.markdown("#### Sentence Support Distribution")

    # Support counts
    support_data = {
        "Fully Supported": evaluation["fully_supported_sentences"],
        "Partially Supported": evaluation["partially_supported_sentences"],
        "Unsupported": evaluation["unsupported_sentences"]
    }

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Fully Supported",
        support_data["Fully Supported"],
        f"{evaluation['fully_supported_rate']:.2%}"
    )

    col2.metric(
        "Partially Supported",
        support_data["Partially Supported"],
        f"{evaluation['partially_supported_rate']:.2%}"
    )

    col3.metric(
        "Unsupported",
        support_data["Unsupported"],
        f"{evaluation['unsupported_rate']:.2%}"
    )

    st.bar_chart(
        support_data,
        horizontal=True
    )

    st.caption(
        f"Not evaluated: {evaluation['not_evaluated_sentences']}"
    )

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

def render_evaluation():

    st.divider()
    st.header("Evaluation Report")

    article_evaluation = st.session_state.article_evaluation
    citation_evaluation = st.session_state.citation_evaluation

    article_button_label = ""
    if article_evaluation is None:
        article_button_label = "Compute Article Evaluation"
    else:
        article_button_label = "Re-Compute Article Evaluation"

    if st.button(
        f"📊 {article_button_label}",
        type="primary",
        use_container_width=True,
    ):
        try:
            with st.spinner("Evaluating article quality..."):

                st.session_state.article_evaluation = evaluate_article(
                    article=concat_article(st.session_state.article)
                )

            st.toast("Article evaluation completed!")

        except Exception as e:
            st.error(f"Article evaluation failed: {e}")

        update_research_evaluations(
            research_id=st.session_state.selected_history_id,
            article_evaluation=st.session_state.article_evaluation
        )

    citation_button_label = ""
    if citation_evaluation is None:
        citation_button_label = "Compute Citation Evaluation"
    else:
        citation_button_label = "Re-Compute Citation Evaluation"

    if st.button(
        f"📊 {citation_button_label}",
        type="primary",
        use_container_width=True
    ):
        try:
            trace_file_dir = st.session_state.trace_file_dir

            if not trace_file_dir:
                st.warning(
                    "Citation evaluation cannot be performed: "
                    "trace directory is unavailable."
                )
            else:
                with st.spinner("Evaluating citation support..."):

                    st.session_state.citation_evaluation = (
                        run_citation_evaluation(
                            body=st.session_state.article["body"],
                            trace_file_dir=trace_file_dir
                        )
                    )

                st.toast("Citation evaluation completed!")

        except Exception as e:
            st.error(f"Citation evaluation failed: {e}")

        update_research_evaluations(
            research_id=st.session_state.selected_history_id,
            citation_evaluation=st.session_state.citation_evaluation
        )

    # Render evaluation results
    with st.container(border=True):

        render_article_evaluation(
            st.session_state.article_evaluation
        )

        st.divider()

        render_citation_evaluation(
            st.session_state.citation_evaluation
        )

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

        # Reset evaluations
        st.session_state.article_evaluation = None
        st.session_state.citation_evaluation = None
        st.session_state.trace_file_dir = None
        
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
                    (
                        _,
                        saved_topic,
                        saved_introduction,
                        saved_body,
                        saved_conclusion,
                        _,
                        saved_trace_file_dir,
                        saved_article_evaluation,
                        saved_citation_evaluation
                    ) = record

                    st.session_state.article = {
                        "introduction": saved_introduction,
                        "body": saved_body,
                        "conclusion": saved_conclusion
                    }
                    st.session_state.topic = saved_topic
                    st.session_state.research_started = False
                    st.session_state.selected_history_id = research_id
                    st.session_state.topic_input = saved_topic

                    # Restore the corresponding evaluations
                    st.session_state.article_evaluation = json.loads(saved_article_evaluation) if saved_article_evaluation is not None else saved_article_evaluation
                    st.session_state.citation_evaluation = json.loads(saved_citation_evaluation) if saved_citation_evaluation is not None else saved_citation_evaluation

                    # Restore trace directory
                    st.session_state.trace_file_dir = saved_trace_file_dir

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
        result, trace_file_dir = launch_research_graph(
            st.session_state.topic,
            on_stage=update_stage
        )

        if not isinstance(result, dict) \
        or not result.get("introduction", None) or not isinstance(result["introduction"], str) or not result["introduction"].strip()\
        or not result.get("body", None) or not isinstance(result["body"], str) or not result["body"].strip()\
        or not result.get("conclusion", None) or not isinstance(result["conclusion"], str) or not result["conclusion"].strip():
            raise ValueError("Article generation returned an empty result.")

        st.session_state.article = result
        st.session_state.trace_file_dir = trace_file_dir

        status.update(
            label="Research completed!",
            state="complete",
            expanded=False
        )

        # Reset evaluations for the newly generated article
        st.session_state.article_evaluation = None
        st.session_state.citation_evaluation = None

        # Save article independently
        try:
            research_id = save_research(
                topic=st.session_state.topic,
                introduction=result["introduction"],
                body=result["body"],
                conclusion=result["conclusion"],
                trace_file_dir=trace_file_dir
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
    render_evaluation()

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
