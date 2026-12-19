
import sys
from pathlib import Path

import streamlit as st

# Add the project root so the existing backend modules can be imported.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.agent.qa_engine import answer_question


# ---------------------------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------------------------

st.set_page_config(
    page_title="AEGIS Knowledge System",
    page_icon="🔍",
    layout="wide"
)


# ---------------------------------------------------------
# HEADER
# ---------------------------------------------------------

st.title("AEGIS Knowledge System")

st.caption(
    "Evidence-grounded question answering for technical documents"
)

st.divider()

st.markdown(
    """
    Ask questions about the Aegis Series-7 Hydraulic Control System.
    Answers are generated using the extracted knowledge base and
    include supporting evidence from the original documents.
    """
)


# ---------------------------------------------------------
# QUESTION INPUT
# ---------------------------------------------------------

st.subheader("Ask a technical question")

with st.form("question_form"):

    question = st.text_area(
        "Enter your question",
        placeholder="Example: What is the normal operating pressure for the HPU?",
        height=100
    )

    submitted = st.form_submit_button(
        "Generate Answer",
        type="primary",
        use_container_width=True
    )


# ---------------------------------------------------------
# PROCESS QUESTION
# ---------------------------------------------------------

if submitted:

    if not question.strip():

        st.warning("Please enter a question.")

    else:

        with st.spinner("Searching the knowledge base..."):

            try:
                result = answer_question(question)

                st.session_state["last_result"] = result
                st.session_state["last_question"] = question

            except Exception as error:

                st.error(
                    "An error occurred while processing your question."
                )

                st.exception(error)


# ---------------------------------------------------------
# DISPLAY ANSWER
# ---------------------------------------------------------

if "last_result" in st.session_state:

    result = st.session_state["last_result"]

    st.divider()

    st.subheader("Answer")

    status = result.get("status", "unknown")

    if status == "answered":

        st.success("Answer generated")

    elif status == "explicitly_not_specified":

        st.info("Information not specified in the available form")

    elif status == "insufficient_evidence":

        st.warning("Insufficient evidence")

    elif status == "evidence_found":

        st.info("Related evidence found; answer not confirmed")

    elif status == "invalid_question":

        st.warning("Invalid question")

    else:

        st.info(f"Status: {status}")

    st.markdown(result.get("answer", "No answer available."))

    # -----------------------------------------------------
    # SUPPORTING EVIDENCE
    # -----------------------------------------------------

    st.divider()

    st.subheader("Supporting Evidence")

    evidence = result.get("evidence", [])

    if evidence:

        st.caption(
            f"{len(evidence)} supporting evidence record(s)"
        )

        for index, item in enumerate(evidence, start=1):

            with st.expander(
                f"Evidence {index} — {item.get('fact_id', 'Unknown ID')}"
            ):

                st.markdown(
                    f"**Information:** {item.get('value', 'Not available')}"
                )

                st.markdown(
                    f"**Attribute:** {item.get('attribute', 'Not available')}"
                )

                st.markdown(
                    f"**Source document:** {item.get('source_file', 'Not available')}"
                )

                st.markdown(
                    f"**Source location:** {item.get('source_location', 'Not available')}"
                )

                st.markdown(
                    f"**Extraction method:** {item.get('extraction_method', 'Not available')}"
                )

                st.markdown(
                    f"**Relevance score:** {item.get('score', 'Not available')}"
                )

                if item.get("evidence_text"):

                    st.markdown("**Original evidence text:**")

                    st.info(item["evidence_text"])

    else:

        st.info(
            "No supporting evidence records are available "
            "for this response."
        )


# ---------------------------------------------------------
# FOOTER
# ---------------------------------------------------------

st.divider()

st.caption(
    "AEGIS Knowledge System | Evidence-grounded technical "
    "document analysis "
)
