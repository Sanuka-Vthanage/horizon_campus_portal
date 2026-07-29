import os
import streamlit as st

for key in st.secrets:
    os.environ[key] = st.secrets[key]

from app.agents import build_agent_graph, AgentState
from app.db import ping, test_connection
from app.rag import get_embeddings

st.set_page_config(
    page_title="Horizon Campus Academic Advisor",
    page_icon="🎓",
    layout="centered"
)

st.title("Horizon Campus — Academic Advisor Agent")
st.markdown("Ask questions about courses, degree planning, policies, or anything about campus life.")

ok, err = ping()
if not ok:
    st.error(f"Database connection failed")
    with st.expander("Click for diagnostics and fixes"):
        diag = test_connection()
        for entry in diag:
            if entry["status"] == "ok":
                st.success(f"  {entry['label']}")
            elif entry["status"] == "error":
                st.error(f"  {entry['label']}: {entry.get('detail', '')}")
            else:
                st.info(f"  {entry['label']}: {entry.get('detail', '')}")
    st.stop()

@st.cache_resource
def load_embeddings():
    return get_embeddings()

load_embeddings()

if "messages" not in st.session_state:
    st.session_state.messages = []

if "graph" not in st.session_state:
    st.session_state.graph = build_agent_graph()

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


def run_agent(query: str, completed_courses: list[str]) -> dict:
    initial_state = AgentState(
        query=query,
        completed_courses=completed_courses,
        context="",
        intent="",
        draft="",
        feedback="",
        approved=False,
        response="",
        revision_count=0
    )
    result = st.session_state.graph.invoke(initial_state)
    return result


with st.sidebar:
    st.header("Student Profile")
    completed_input = st.text_input(
        "Completed courses (comma-separated codes)",
        value="",
        placeholder="e.g. CS1010, CS1020"
    )
    st.caption("Optional: list courses you've already passed for degree planning.")

    st.divider()
    with st.expander("Debug: Connection Status"):
        if st.button("Run Diagnostics"):
            diag = test_connection()
            for entry in diag:
                if entry["status"] == "ok":
                    st.success(f"  {entry['label']}")
                elif entry["status"] == "error":
                    st.error(f"  {entry['label']}: {entry.get('detail', '')}")
                else:
                    st.info(f"  {entry['label']}: {entry.get('detail', '')}")

    st.divider()
    st.header("About")
    st.markdown("""
    This agent uses:
    - **Router** to classify FAQ vs Planning intent
    - **Academic Advisor Agent** to draft course plans
    - **Rule Evaluator Agent** to validate plans
    - **RAG pipeline** over Horizon Campus handbook
    """)

    st.divider()
    if st.button("Clear Conversation"):
        st.session_state.messages = []
        st.rerun()


prompt = st.chat_input("Ask a question about courses, policies, or degree planning...")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.status("Thinking...", expanded=True) as status:
            st.write("Retrieving relevant policies and course data...")

            completed_list = []
            if completed_input.strip():
                completed_list = [c.strip().upper() for c in completed_input.split(",") if c.strip()]

            try:
                result = run_agent(prompt, completed_list)
            except Exception as e:
                status.update(label="Error", state="error", expanded=True)
                st.error(f"An error occurred: {e}")
                st.session_state.messages.append({"role": "assistant", "content": f"Sorry, an error occurred: {e}"})
                st.stop()

            if result["intent"] == "faq":
                st.write("Intent: FAQ → Direct answer")
            else:
                st.write("Intent: Degree Planning")
                st.write("Advisor Agent: Drafted course plan")
                if result.get("feedback"):
                    st.write("Evaluator Feedback: Issues found, revising...")

            if not result["approved"] and result.get("feedback"):
                st.info("Evaluator feedback was incorporated into the final response.")

            status.update(label="Complete!", state="complete", expanded=False)

        st.markdown(result["response"])

    st.session_state.messages.append({"role": "assistant", "content": result["response"]})
