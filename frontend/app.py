import os

import streamlit as st

from api_client import (
    AssistantApiError,
    ask_question,
    compare_policies,
    get_backend_health,
    get_brands,
    upload_document,
)

st.set_page_config(
    page_title="E-Commerce Return & Warranty Assistant",
    page_icon="📦",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container { max-width: 1150px; padding-top: 2rem; }
    [data-testid="stChatMessage"] { border-radius: 14px; }
    .app-subtitle { color: #64748b; font-size: 1.05rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("📦 E-Commerce Return & Warranty Assistant")
st.markdown(
    '<p class="app-subtitle">Clear answers about returns, refunds, and warranties '
    "from your uploaded policy documents.</p>",
    unsafe_allow_html=True,
)

backend_url = os.getenv("BACKEND_API_URL", "http://127.0.0.1:8000")
st.markdown(f"[Backend API documentation]({backend_url.rstrip('/')}/docs)")

st.session_state.setdefault("messages", [])
st.session_state.setdefault("pending_question", None)

backend_online = False
brands: list[str] = []
try:
    health = get_backend_health(backend_url)
    backend_online = True
    st.sidebar.success(f"Connected to {health['service']}")
    try:
        brands = get_brands(backend_url)
    except AssistantApiError as exc:
        st.sidebar.error(f"Could not load uploaded brands: {exc}")
except AssistantApiError as exc:
    st.sidebar.error(str(exc))

with st.sidebar:
    st.header("Policy documents")
    with st.form("upload_policy_form", clear_on_submit=True):
        uploaded_file = st.file_uploader(
            "Choose a PDF or TXT policy",
            type=["pdf", "txt"],
            help="Maximum file size is 20 MiB. Scanned PDFs without selectable text are not supported.",
        )
        brand_to_upload = st.text_input(
            "Brand name",
            placeholder="For example, Example Electronics",
            max_chars=100,
        )
        upload_clicked = st.form_submit_button(
            "Upload and index",
            disabled=not backend_online,
            use_container_width=True,
        )

    if upload_clicked:
        if uploaded_file is None:
            st.error("Choose a PDF or TXT file first.")
        elif not brand_to_upload.strip():
            st.error("Enter the brand name shown in the policy.")
        else:
            try:
                with st.spinner("Extracting, embedding, and indexing the policy..."):
                    result = upload_document(
                        backend_url,
                        brand_to_upload.strip(),
                        uploaded_file.name,
                        uploaded_file.getvalue(),
                    )
                st.success(
                    f"Indexed {result['chunks_indexed']} chunks from "
                    f"{result['source_document']} for {result['brand_name']}."
                )
                st.rerun()
            except AssistantApiError as exc:
                st.error(f"Upload failed: {exc}")

    st.divider()
    st.header("Recent questions")
    recent_questions = [
        (message["content"], message.get("brand_name"))
        for message in reversed(st.session_state["messages"])
        if message["role"] == "user"
    ][:5]
    if recent_questions:
        for index, (question, question_brand) in enumerate(recent_questions):
            label = (
                f"{question} · {question_brand}"
                if question_brand
                else question
            )
            if st.button(
                label,
                key=f"recent_question_{index}",
                use_container_width=True,
            ):
                st.session_state["pending_question"] = {
                    "question": question,
                    "brand_name": question_brand,
                }
                if question_brand in brands:
                    st.session_state["selected_brand"] = question_brand
    else:
        st.caption("Your recent questions will appear here.")

    if st.button("Clear chat", use_container_width=True):
        st.session_state["messages"] = []
        st.session_state["pending_question"] = None
        st.rerun()

chat_tab, compare_tab = st.tabs(["💬 Policy chat", "⚖️ Compare brands"])

with chat_tab:
    st.subheader("Ask about a policy")
    if not brands:
        st.info("Upload a policy document to begin chatting.")
        selected_brand = None
    else:
        selected_brand = st.selectbox(
            "Answer using this brand's policies",
            brands,
            key="selected_brand",
        )

    for message in st.session_state["messages"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("sources"):
                st.caption(
                    "Sources: "
                    + "; ".join(
                        (
                            source["source_document"]
                            + (
                                f", page {source['page_number']}"
                                if source.get("page_number") is not None
                                else ""
                            )
                        )
                        for source in message["sources"]
                    )
                )

    typed_question = st.chat_input(
        "Ask about return deadlines, refunds, warranties, or exclusions...",
        disabled=not backend_online or selected_brand is None,
    )
    pending = st.session_state.pop("pending_question", None)
    question = typed_question
    if not question and isinstance(pending, dict):
        question = pending.get("question")
    elif not question and isinstance(pending, str):
        question = pending
    if question and backend_online and selected_brand:
        st.session_state["messages"].append(
            {
                "role": "user",
                "content": question,
                "brand_name": selected_brand,
            }
        )
        try:
            with st.spinner(f"Checking {selected_brand}'s uploaded policy..."):
                result = ask_question(backend_url, question, selected_brand)
            st.session_state["messages"].append(
                {
                    "role": "assistant",
                    "content": result["answer"],
                    "sources": result["sources"],
                }
            )
        except AssistantApiError as exc:
            st.session_state["messages"].append(
                {
                    "role": "assistant",
                    "content": f"I could not complete that request: {exc}",
                    "sources": [],
                }
            )
        st.rerun()

with compare_tab:
    st.subheader("Compare policy answers across brands")
    if len(brands) < 2:
        st.info("Upload policies for at least two brands to compare them.")
    else:
        with st.form("compare_policies_form"):
            comparison_brands = st.multiselect(
                "Choose 2–5 brands",
                options=brands,
                default=brands[:2],
                max_selections=5,
            )
            comparison_question = st.text_input(
                "What would you like to compare?",
                placeholder="For example, What is the return deadline?",
                max_chars=2000,
            )
            compare_clicked = st.form_submit_button(
                "Compare policies",
                disabled=not backend_online,
                use_container_width=True,
            )

        if compare_clicked:
            if len(comparison_brands) < 2:
                st.error("Select at least two brands.")
            elif not comparison_question.strip():
                st.error("Enter a question to compare.")
            else:
                try:
                    with st.spinner("Checking each brand's policy separately..."):
                        result = compare_policies(
                            backend_url,
                            comparison_question.strip(),
                            comparison_brands,
                        )
                    columns = st.columns(len(result["comparisons"]))
                    for column, comparison in zip(
                        columns, result["comparisons"]
                    ):
                        with column:
                            st.markdown(f"#### {comparison['brand_name']}")
                            st.write(comparison["answer"])
                            if comparison["sources"]:
                                st.caption(
                                    "Sources: "
                                    + "; ".join(
                                        (
                                            source["source_document"]
                                            + (
                                                f", page {source['page_number']}"
                                                if source.get("page_number") is not None
                                                else ""
                                            )
                                        )
                                        for source in comparison["sources"]
                                    )
                                )
                except AssistantApiError as exc:
                    st.error(f"Comparison failed: {exc}")
