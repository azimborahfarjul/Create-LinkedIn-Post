
from typing import TypedDict, Annotated

from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph.message import add_messages
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode

from langchain_tavily import TavilySearch
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq

from dotenv import load_dotenv


# --------------------------------------------------
# 1. ENVIRONMENT VARIABLES
# --------------------------------------------------

load_dotenv()


# --------------------------------------------------
# 2. TOOLS
# --------------------------------------------------

search_tool = TavilySearch(max_results=3)

tools = [search_tool]


# --------------------------------------------------
# 3. LLMs
# --------------------------------------------------

writer_llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    temperature=0.8
)

writer_with_tool = writer_llm.bind_tools(tools)

reviewer_llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0.1
)


# --------------------------------------------------
# 4. STATE
# --------------------------------------------------

class State(TypedDict):
    topic: str
    messages: Annotated[list, add_messages]
    draft: str
    reviewer_feedback: str
    isApproved: bool
    attempted: int


# --------------------------------------------------
# 5. SYSTEM PROMPTS
# --------------------------------------------------

WRITER_SYSTEM_PROMPT = """
You are an expert LinkedIn content writer.

Your job is to write engaging and professional
LinkedIn posts about the given topic.

If the topic requires current information,
statistics or trends, use the Tavily search tool
before writing.

If you receive feedback on a previous draft,
carefully address every point.

Rules:
1. Start with a strong hook.
2. Include one clear takeaway.
3. Use short paragraphs.
4. Write around 150-200 words.
5. End with an engaging question or CTA.
6. Use a professional but human tone.
7. Do not use hashtags.
"""

REVIEWER_SYSTEM_PROMPT = """
You are a strict LinkedIn content reviewer.

Evaluate the post using these criteria:

1. Strong hook in the first line.
2. One clear and valuable takeaway.
3. Easy to skim with short paragraphs.
4. Approximately 150-200 words.
5. Ends with an engaging question or CTA.
6. Professional but human tone.
7. No hashtags.

Respond in exactly this format:

VERDICT: APPROVED or REJECTED
FEEDBACK: <one short paragraph explaining why>

Approve only if the post genuinely meets all criteria.
Be strict but fair.
"""


# --------------------------------------------------
# 6. WRITER NODE
# --------------------------------------------------

def writer_node(state: State) -> dict:

    messages = state["messages"]

    new_messages = []

    # First generation
    if state["attempted"] == 0 and not messages:

        user_message = HumanMessage(
            content=(
                f"Write a LinkedIn post about: {state['topic']}. "
                "Use web search if current information is needed."
            )
        )

        new_messages.append(user_message)

    # Regeneration after reviewer rejection
    elif state["reviewer_feedback"] and (
        messages and messages[-1].type != "tool"
    ):

        user_message = HumanMessage(
            content=(
                f"The previous draft about '{state['topic']}' "
                f"was rejected.\n\n"
                f"Reviewer feedback:\n"
                f"{state['reviewer_feedback']}\n\n"
                "Write a completely improved draft that fixes "
                "every issue mentioned."
            )
        )

        new_messages.append(user_message)

    # Include the previous conversation so that tool results
    # are available to the model.
    conversation = [
        SystemMessage(content=WRITER_SYSTEM_PROMPT),
        *messages,
        *new_messages
    ]

    response = writer_with_tool.invoke(conversation)

    return {
        "messages": new_messages + [response]
    }


# --------------------------------------------------
# 7. TOOL NODE
# --------------------------------------------------

tool_node = ToolNode(tools)


# --------------------------------------------------
# 8. EXTRACT DRAFT NODE
# --------------------------------------------------

def extract_draft_node(state: State) -> dict:

    last_message = state["messages"][-1]

    draft = last_message.content

    if isinstance(draft, list):
        draft = "\n".join(
            block.get("text", "")
            for block in draft
            if isinstance(block, dict)
        )

    return {
        "draft": str(draft).strip(),
        "attempted": state["attempted"] + 1
    }


# --------------------------------------------------
# 9. REVIEWER NODE
# --------------------------------------------------

def reviewer_node(state: State) -> dict:

    draft = state["draft"]

    prompt = f"""
Review this LinkedIn post:

{draft}

Follow the required verdict and feedback format.
"""

    response = reviewer_llm.invoke([
        SystemMessage(content=REVIEWER_SYSTEM_PROMPT),
        HumanMessage(content=prompt)
    ])

    review_text = str(response.content).strip()

    verdict_line = review_text.splitlines()[0].upper()

    is_approved = "VERDICT: APPROVED" in verdict_line

    if "FEEDBACK:" in review_text:
        feedback = review_text.split(
            "FEEDBACK:", 1
        )[1].strip()
    else:
        feedback = review_text

    verdict = "APPROVED" if is_approved else "REJECTED"

    print(f"\n[Reviewer: {verdict}]")
    print(f"[Feedback: {feedback}]")

    return {
        "reviewer_feedback": feedback,
        "isApproved": is_approved
    }


# --------------------------------------------------
# 10. ROUTER FUNCTIONS
# --------------------------------------------------

def should_use_tool(state: State):

    last_message = state["messages"][-1]

    if getattr(last_message, "tool_calls", None):
        return "tools"

    return "extract_draft"


def should_stop_looping(state: State):

    if state["isApproved"]:
        print("\nPost approved!")
        return END

    if state["attempted"] >= 5:
        print("\nMaximum attempts reached.")
        return END

    return "writer"


# --------------------------------------------------
# 11. BUILD GRAPH
# --------------------------------------------------

graph = StateGraph(State)

graph.add_node("writer", writer_node)
graph.add_node("tools", tool_node)
graph.add_node("extract_draft", extract_draft_node)
graph.add_node("reviewer", reviewer_node)

graph.add_edge(START, "writer")

graph.add_conditional_edges(
    "writer",
    should_use_tool
)

graph.add_edge("tools", "writer")

graph.add_edge("extract_draft", "reviewer")

graph.add_conditional_edges(
    "reviewer",
    should_stop_looping
)

app = graph.compile()


# --------------------------------------------------
# 12. PUBLIC FUNCTION FOR FASTAPI
# --------------------------------------------------

def generate_linkedin_post(topic: str):

    initial_state = {
        "topic": topic,
        "messages": [],
        "draft": "",
        "reviewer_feedback": "",
        "isApproved": False,
        "attempted": 0
    }

    final_state = app.invoke(initial_state)

    return {
        "topic": topic,
        "draft": final_state["draft"],
        "approved": final_state["isApproved"],
        "attempts": final_state["attempted"],
        "feedback": final_state["reviewer_feedback"]
    }
