from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.types import Send
from IPython.display import Markdown

from src.schemas.research import ResearchGraphState
from src.prompts.research import report_writer_instructions, introduction_conclusion_instructions
from src.config import llm_120b, llm_google
from src.utils import log_llm_usage, get_google_llm_response_content

def initiate_parallel_interviews(state: ResearchGraphState):
    """Function which will trigger parallel interviews"""
    print("\n[FUNCTION]: initiate_parallel_interviews\n")

    if state["human_analyst_feedback"]:
        return "create_analysts"

    analysts = state["analysts"]
    interview_instances = [
        Send(
            "interview_graph",
            {
                "analyst": analyst,
                "max_num_turns": 2,
                "messages": [HumanMessage(content=f"So you were going to write an article on the topic: {state["topic"]}")]
            }
        )
        for analyst in analysts
    ]

    return interview_instances

def write_report(state: ResearchGraphState):
    """Node to combine all of the sections and write the final report's body."""
    print("\n[NODE]: write_report\n")

    topic = state['topic']
    sections = state['sections']

    print("\nSection 1:")
    print(sections[0])

    print("\nSection 2:")
    print(sections[1])

    sys_msg = report_writer_instructions.format(topic=topic, context=sections)

    response = llm_120b.invoke(input=[SystemMessage(content=sys_msg)] + [HumanMessage(content="Write a report based on these memos.")])

    log_llm_usage(response=response, node_name="write_report")

    print("\nReport Body:")
    print(response.content)

    final_content = response.content

    if final_content.startswith("## Insights"):
        final_content = final_content.strip("## Insights")

    return {"content": final_content}

def write_introduction(state: ResearchGraphState):
    """Node to write the introduction for the final report"""
    print("\n[NODE]: write_introduction\n")

    topic = state["topic"]
    sections = state["sections"]

    formatted_content_string = "\n\n".join([s for s in sections])

    sys_msg = introduction_conclusion_instructions.format(topic=topic, formatted_str_sections=formatted_content_string)

    response = llm_google.invoke(input=[SystemMessage(content=sys_msg)] + [HumanMessage(content="Write the introduction")])

    # return {"introduction": get_google_llm_response_content(response)}
    return {"introduction": response.content}

def write_conclusion(state: ResearchGraphState):
    """Node to write the conclusion for the final report"""
    print("\n[NODE]: write_conclusion\n")

    topic = state["topic"]
    sections = state["sections"]

    formatted_content_string = "\n\n".join([s for s in sections])

    sys_msg = introduction_conclusion_instructions.format(topic=topic, formatted_str_sections=formatted_content_string)

    response = llm_google.invoke(input=[SystemMessage(content=sys_msg)] + [HumanMessage(content="Write the conclusion")])

    # return {"conclusion": get_google_llm_response_content(response)}
    return {"conclusion": response.content}

def finalize_report(state: ResearchGraphState):
    """Node to combine all elements to write the final report."""
    print("\n[NODE]: finalize_report\n")

    content = state["content"]
    
    sources = None

    # if "\n## Sources" in content:
    #     content, sources = content.split("\n## Sources", 1)
    #     sources = sources.lstrip(": \n")

    final_report = state["introduction"] + "\n\n" + content + "\n\n" + state["conclusion"]

    # if sources is not None:
    #     final_report += "\n## Sources\n" + sources

    return {"final_report": final_report}