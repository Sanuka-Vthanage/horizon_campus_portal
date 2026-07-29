from .config import get_fast_groq_llm

_router_llm = None


def get_router_llm():
    global _router_llm
    if _router_llm is None:
        _router_llm = get_fast_groq_llm()
    return _router_llm


INTENT_CLASSIFICATION_PROMPT = """You are an intent classifier for a university course advising system.
Classify the student's query into exactly one of these intents:

- faq: General questions about university policies, rules, facilities, fees, societies, or any information that can be answered by looking up the handbook or rules. Examples: "What is the attendance policy?", "How do I apply for a scholarship?", "What societies are available?", "Tell me about the library", "What is the fee for repeat exams?"

- planning: Questions about course selection, degree planning, prerequisite checking, schedule building, credit evaluation, or graduation requirements. Examples: "Can I take CS2010 next semester?", "What courses should I take?", "Am I eligible to graduate?", "Plan my semester 2 schedule", "Can I register for MGT301?"

Respond with ONLY the intent label: faq or planning

Student query: {query}
"""


def classify_intent(query: str) -> str:
    llm = get_router_llm()
    prompt = INTENT_CLASSIFICATION_PROMPT.format(query=query)
    response = llm.invoke(prompt)
    intent = response.content.strip().lower()
    if "planning" in intent:
        return "planning"
    return "faq"
