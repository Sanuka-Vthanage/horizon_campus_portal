from typing import TypedDict, List, Annotated, Sequence
from langgraph.graph import StateGraph, END
from .config import get_openrouter_llm, get_groq_llm
from .rag import query_similar
from .router import classify_intent


MAX_REVISIONS = 1


class AgentState(TypedDict):
    query: str
    completed_courses: List[str]
    context: str
    intent: str
    draft: str
    feedback: str
    approved: bool
    response: str
    revision_count: int


def retrieve_node(state: AgentState) -> dict:
    context = query_similar(state["query"])
    return {"context": context}


def router_node(state: AgentState) -> dict:
    intent = classify_intent(state["query"])
    return {"intent": intent}


def route_after_router(state: AgentState) -> str:
    if state["intent"] == "faq":
        return "faq_answer"
    return "advisor"


FAQ_PROMPT = """You are the Horizon Campus Academic FAQ Assistant.
Answer the student's question based on the provided university context.
Keep answers clear, specific, and reference the relevant policy or handbook section.

University Context:
{context}

Student Query:
{query}

Provide a helpful, accurate answer. If the context does not contain the answer, say so clearly."""


def faq_node(state: AgentState) -> dict:
    llm = get_openrouter_llm()
    prompt = FAQ_PROMPT.format(
        query=state["query"],
        context=state["context"]
    )
    response = llm.invoke(prompt)
    return {"response": response.content, "approved": True}


ADVISOR_PROMPT = """You are the Horizon Campus Academic Advisor Agent.
Your task is to create a course plan or answer a degree-planning question for a student.

Student Query: {query}
Courses the student has completed: {completed_courses}

University Rules and Course Information:
{context}

Previous Evaluator Feedback (if any): {feedback}

Draft a course plan that:
1. Respects prerequisite requirements (student must have completed prerequisites)
2. Stays within the maximum 20 credits per semester limit
3. Follows the program's semester structure
4. Is practical and clearly explained
5. Lists specific course codes, names, and credits

If this is a revision based on evaluator feedback, address each issue raised."""


def advisor_node(state: AgentState) -> dict:
    llm = get_groq_llm()
    feedback = state.get("feedback", "None")
    rev_count = state.get("revision_count", 0)
    prompt = ADVISOR_PROMPT.format(
        query=state["query"],
        completed_courses=", ".join(state["completed_courses"]) if state["completed_courses"] else "None specified",
        context=state["context"],
        feedback=feedback
    )
    response = llm.invoke(prompt)
    return {"draft": response.content, "revision_count": rev_count + (1 if feedback != "None" else 0)}


EVALUATOR_PROMPT = """You are the Prerequisite and Rule Evaluator Agent for Horizon Campus.
Your job is to verify that the proposed course plan complies with all university rules.

Check the following:
1. PREREQUISITES - Does the student have all required prerequisites? (grade C or higher required)
2. CREDIT LIMIT - Does the plan exceed 20 credits per semester?
3. ATTENDANCE - Flag if the student has attendance issues (below 80%)
4. FEES - Flag if the student has outstanding fees
5. DISCIPLINARY - Flag if the student has active disciplinary issues

Proposed Course Plan:
{draft}

Student Query:
{query}

Completed Courses:
{completed_courses}

University Rules Context:
{context}

Respond with 'APPROVED' if the plan passes all checks.
If there are issues, respond with 'REJECTED:' followed by a clear explanation of each violation found."""


def evaluator_node(state: AgentState) -> dict:
    llm = get_groq_llm()
    prompt = EVALUATOR_PROMPT.format(
        draft=state["draft"],
        query=state["query"],
        completed_courses=", ".join(state["completed_courses"]) if state["completed_courses"] else "None specified",
        context=state["context"]
    )
    response = llm.invoke(prompt)
    content = response.content.strip()
    if "APPROVED" in content and "REJECTED" not in content:
        return {"approved": True, "response": state["draft"]}
    return {"approved": False, "feedback": content, "response": state["draft"]}


def route_after_evaluator(state: AgentState) -> str:
    if state["approved"]:
        return "approved"
    if state.get("revision_count", 0) >= MAX_REVISIONS:
        return "approved"
    return "rejected"


def build_agent_graph():
    workflow = StateGraph(AgentState)

    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("router", router_node)
    workflow.add_node("faq_answer", faq_node)
    workflow.add_node("advisor", advisor_node)
    workflow.add_node("evaluator", evaluator_node)

    workflow.set_entry_point("retrieve")

    workflow.add_edge("retrieve", "router")

    workflow.add_conditional_edges(
        "router",
        route_after_router,
        {"faq_answer": "faq_answer", "advisor": "advisor"}
    )

    workflow.add_edge("faq_answer", END)
    workflow.add_edge("advisor", "evaluator")

    workflow.add_conditional_edges(
        "evaluator",
        route_after_evaluator,
        {"approved": END, "rejected": "advisor"}
    )

    return workflow.compile()
