from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_tavily import TavilySearch
import wikipediaapi
from langchain_core.documents import Document
from langchain_core.messages import get_buffer_string
import re
from groq import BadRequestError

from src.schemas.interview import InterviewState, SearchQuery
from src.prompts.interview import question_asking_intructions, generate_answer_instructions, generate_search_query_instructions, section_writer_instructions, absent_citation_feedback_prompt
from src.config import llm_20b, llm_120b, llm_google
from src.utils import tavily_web_search_and_extract, log_llm_usage, log_question_context_answer, ValidationError
from src.output_validation import check_for_citations

tavily_search = TavilySearch(max_results=3)

def generate_question(state: InterviewState):
    """Node to ask questions in the interview"""
    print("\n[NODE]: generate_question\n")

    analyst = state['analyst']
    sys_msg = question_asking_intructions.format(goals=analyst.persona)

    response = llm_20b.invoke([SystemMessage(content=sys_msg)] + state["messages"])

    log_llm_usage(response=response, node_name="generate_question")

    # print(f"\n[ID]: {response.id}\n[QUESTION]: {response.content}\n")

    return {
        "messages": [response],
        "is_valid": True,   # Refresh the state variables used for detecting an invalid answer
        "feedback": None,
        "reprompts": 0,
        "max_reprompts": 3,
        "question": response.content,
        "previous_answer": None
    }

def search_wikipedia(state: InterviewState):
    """Node to search wikipedia and get context related to the topic."""
    print("\n[NODE]: search_wikipedia\n")

    structured_llm = llm_google.with_structured_output(SearchQuery, method="json_schema")
    prompt = [SystemMessage(content=generate_search_query_instructions)] + state["messages"][-1:]

    try:
        response = structured_llm.invoke(input=prompt)

    except BadRequestError as e:
        print(f"\n[ERROR]: Structured output failed: {e}\n")
        print(f"\n[INPUT PROMPT]: {prompt}\n")

        # Fallback to JSON mode
        fallback_llm = llm_20b.with_structured_output(SearchQuery, method="json_schema")

        response = fallback_llm.invoke(input=prompt)

    topic = response.search_query
    
    wiki_user_agent = "WikipediaAPI (example@example.com)"

    def find_sections(text: str):
        pattern = r"Section:\s*\*?(.+?)\s*\(\d+\)"

        matches = re.findall(pattern, text)

        return matches

    # Get wikipedia page
    wiki_wiki = wikipediaapi.Wikipedia(user_agent=wiki_user_agent, language='en')
    page_py = wiki_wiki.page(topic)

    if page_py.exists():
        documents = []
        for section in page_py.sections:
            section_str = str(section)

            doc = Document(
                page_content=section_str,
                metadata={
                    "source": page_py.fullurl,
                    "title": page_py.title,
                    "topics": find_sections(text=section_str)
                }
            )

            documents.append(doc)
    else:
        documents = []

    # Format
    formatted_search_docs = "\n\n---\n\n".join(
        [
            f'<Document source="{doc.metadata["source"]}" title="{doc.metadata.get("title", "")}"/>\n{doc.page_content}\n</Document>'
            for doc in documents
        ]
    )

    # print(f"\n[ID]: {state["messages"][-1].id}\n[CONTEXT][WIKIPEDIA]: {formatted_search_docs}\n")

    return {"context": [formatted_search_docs]}

def search_web(state: InterviewState):
    """Node to search the web and get context related to the topic."""
    print("\n[NODE]: search_web\n")

    structured_llm = llm_google.with_structured_output(SearchQuery, method="json_schema")
    prompt = [SystemMessage(content=generate_search_query_instructions)] + state["messages"][-1:]
    
    try:
        response = structured_llm.invoke(input=prompt)

    except BadRequestError as e:
        print(f"\n[ERROR]: Structured output failed: {e}\n")
        print(f"\n[INPUT PROMPT]: {prompt}\n")

        # Fallback to JSON mode
        fallback_llm = llm_20b.with_structured_output(SearchQuery, method="json_schema")

        response = fallback_llm.invoke(input=prompt)
    
    topic = response.search_query

    response = tavily_web_search_and_extract(query=topic)
    extracted_docs = response.get("results", response)

    # Format
    formatted_search_docs = "\n\n---\n\n".join(
        [
            f'<Document source="{doc["url"]}" title="{doc["title"]}"/>\n{doc["raw_content"]}\n</Document>'
            for doc in extracted_docs
        ]
    )

    # print(f"\n[ID]: {state["messages"][-1].id}\n[CONTEXT][WEB]: {formatted_search_docs}\n")

    return {"context": [formatted_search_docs]}

def generate_answer(state: InterviewState):
    """
    Node to generate answer of the analyst's question given the context from web and wikipedia and the conversation history.
    """
    print("\n[NODE]: generate_answer\n")
    
    analyst = state["analyst"]
    context = state["context"]
    messages = state["messages"]

    sys_msg = SystemMessage(content=generate_answer_instructions.format(analyst=analyst.persona, context=context))

    if state["feedback"] is not None:
        prompt = [sys_msg] + [
            HumanMessage(
            content=f"""
                Original question:
                {state['question']}

                Your previous answer:
                {state['previous_answer']}

                Validation feedback:
                {state['feedback']}

                Please generate a corrected answer addressing the feedback.
                """
            )
        ]
    else:
        prompt = [sys_msg] + messages

    response = llm_120b.invoke(input=prompt)
    response.name = "expert"

    log_llm_usage(response=response, node_name="generate_answer")
    log_question_context_answer(
        model_name=response.response_metadata.get("model_name"),
        question=state["question"],
        context=context,
        answer=response.content
    )

    # print(f"\n[ID]: {state["messages"][-1].id}\n[ANSWER]: {response.content}\n")

    return {"messages": [response]}

def answer_validation_check(state: InterviewState):
    """Node that performs validation checks on the answer generated"""
    print("\n[NODE]: answer_validation_check\n")

    answer = state["messages"][-1].content

    if not check_for_citations(text=answer):
        if state["reprompts"] < state["max_reprompts"]:
            return {
                "is_valid": False,
                "feedback": absent_citation_feedback_prompt,
                "reprompts": state["reprompts"]+1,
                "previous_answer": answer
            }
        else:
            return {
                "is_valid": False,
                "feedback": "Could not generate a well-cited article",
                "previous_answer": answer
            }

    return {
        "is_valid": True,
        "feedback": None,
        "reprompts": 0,
        "previous_answer": None
    }

def handle_validation_failure(state: InterviewState):
    """Node that gracefully handles validation failure"""
    print("\n[NODE]: handle_validation_failure\n")

    raise ValidationError("Unable to generate an answer satisfying the citation validation requirements.")

    # return {
    #     "messages": [
    #         AIMessage(
    #             content=(
    #                 "Unable to generate an answer satisfying the citation validation requirements."
    #             )
    #         )
    #     ]
    # }

def generate_answer_or_check_continue_condition(state: InterviewState):
    """Function that checks whether the generated answer passed the validation checks"""
    print("\n[FUNCTION]: generate_answer_or_check_continue_condition\n")

    if state["is_valid"]:
        return continue_interview(state=state)
    elif state["reprompts"] >= state["max_reprompts"]:
        return "handle_validation_failure"
    return "generate_answer"

def save_interview(state: InterviewState):
    """Node to create transcript of the interview till now"""
    print("\n[NODE]: save_interview\n")

    transcript = get_buffer_string(state["messages"])

    return {"interview": transcript}

def continue_interview(state: InterviewState, name: str = "expert"):
    """Function will help decide whether interview should be continued"""
    print("\n[FUNCTION]: continue_interview\n")

    messages = state["messages"]
    max_num_turns = state.get("max_num_turns",2)

    entity_messages = [m for m in messages if isinstance(m, AIMessage) and m.name == name]

    print("Num of messages and max turns:", len(entity_messages), max_num_turns)

    if len(entity_messages) >= max_num_turns:
        return "save_interview"

    if len(messages) >= 2 and "Thank you so much for your help" in messages[-2].content:
        return "save_interview"
    return "generate_question"

def write_section(state: InterviewState):
    """Node to write a section of the report"""
    print("\n[NODE]: write_section\n")

    sys_msg = section_writer_instructions.format(focus=state["analyst"].description)
    hooman_msg = f"Use this information as source to write the section: {state["interview"]}"

    response = llm_120b.invoke(input=[SystemMessage(content=sys_msg)] + [HumanMessage(content=hooman_msg)])

    log_llm_usage(response=response, node_name="write_section")

    return {"sections": [response.content]}