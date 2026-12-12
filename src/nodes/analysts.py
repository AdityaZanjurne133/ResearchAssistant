from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langgraph.graph import END
from groq import BadRequestError

from src.schemas.analysts import GenerateAnalystsState, Perspectives
from src.prompts.analysts import analysts_creation_instructions
from src.config import llm_20b, llm_google
from src.utils import log_llm_usage

def create_analysts(state: GenerateAnalystsState):
    """
    This node is responsible for creating the analysts according to the instructions mentioned in the prompt.
    """
    print("\n[NODE]: create_analysts\n")

    structured_llm = llm_20b.with_structured_output(Perspectives, method="json_schema", include_raw=True)
    sys_prompt = analysts_creation_instructions.format(
        topic=state["topic"],
        human_analyst_feedback=state.get("human_analyst_feedback",""),
        max_analysts=state["max_analysts"]
    )

    sys_msg = SystemMessage(content=sys_prompt)

    prompt = [sys_msg]+[HumanMessage(content="Generate a set of analysts using the instructions above.")]

    try:
        response = structured_llm.invoke(input=prompt)

    except BadRequestError as e:
        print(f"\n[ERROR]: Structured output failed: {e}\n")
        print(f"\n[INPUT PROMPT]: {prompt}\n")

        # Fallback to JSON mode
        fallback_llm = llm_google.with_structured_output(Perspectives, method="json_schema", include_raw=True)

        response = fallback_llm.invoke(input=prompt)
    
    raw_response = response["raw"]
    
    log_llm_usage(response=raw_response, node_name="create_analysts")

    parsed_response = response["parsed"]

    return {"analysts": parsed_response.analysts}

def human_analyst_feedback(state: GenerateAnalystsState):
    """
    This node allows the user to view the analysts and provide feedback to edit any of them.
    """
    print("\n[NODE]: human_analyst_feedback\n")

    # print("\nCheck state\n")
    # analysts = state.get('analysts')
    # print("\nAnalysts created:\n")
    # for a in analysts:
    #     print(f"Name: {a.name}")
    #     print(f"Affiliation: {a.affiliation}")
    #     print(f"Role: {a.role}")
    #     print(f"Description: {a.description}")
    #     print("-" * 50)
    
    human_feedback = ""
    # human_feedback = input("Enter any modifications you want in the analysts' personas else just press enter to skip: ")

    if len(human_feedback) == 0:
        human_feedback = None

    return {"human_analyst_feedback": human_feedback}

def should_continue_to_create(state: GenerateAnalystsState):
    """
    This function helps the conditional edge decide whether to create analysts again or 
    to stop the graph based on whether human feedback is given or not.
    """
    print("\n[FUNCTION]: should_continue_to_create\n")

    if state.get("human_analyst_feedback", None):
        return "create_analysts"
    return END