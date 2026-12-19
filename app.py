import uuid
import streamlit as st
from langgraph_backend import (
    chatbot,
    model,
    get_health_response,
    retrieve_all_threads,
    delete_thread,
)
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from pypdf import PdfReader
from medisync_ui import render_medisync_view
from ui_components import (
    get_active_page,
    inject_global_css,
    render_navbar,
    render_home_page,
    render_sidebar_brand,
    render_chat_header,
    render_empty_state,
)

st.set_page_config(
    page_title="MediSync AI",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =========================== Utilities ===========================
def generate_thread_id():
    # str, not UUID: the checkpointer returns thread ids as strings, so mixing types
    # made the same chat show up twice in the sidebar.
    return str(uuid.uuid4())


def new_chat():
    thread_id = generate_thread_id()
    st.session_state["thread_id"] = thread_id  # current thread
    add_thread(thread_id)
    st.session_state["chat_history"] = []


def add_thread(thread_id):
    if thread_id not in st.session_state["chat_threads"]:
        st.session_state["chat_threads"].append(thread_id)


def load_conversation(thread_id):
    state = chatbot.get_state(config={"configurable": {"thread_id": thread_id}})
    return state.values.get("messages", [])


@st.cache_data(show_spinner=False)
def extract_pdf_text(name: str, data: bytes):
    """Cached so the PDFs are not re-parsed on every Streamlit rerun (i.e. every message)."""
    reader = PdfReader(__import__("io").BytesIO(data))
    text = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
    return text, len(reader.pages)


# ======================= Session Initialization ===================
if "chat_history" not in st.session_state:
    st.session_state["chat_history"] = []

if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = generate_thread_id()

if "chat_threads" not in st.session_state:
    st.session_state["chat_threads"] = retrieve_all_threads()

if "chat_titles" not in st.session_state:
    st.session_state["chat_titles"] = {}

if "uploaded_pdf_text" not in st.session_state:
    st.session_state.uploaded_pdf_text = ""

if "uploaded_pdf_names" not in st.session_state:
    st.session_state.uploaded_pdf_names = []

if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0

add_thread(st.session_state["thread_id"])


def structured_messages(messages):
    temp_messages = []

    for msg in messages:
        if isinstance(msg, HumanMessage):
            role = "user"
        else:
            role = "assistant"
        temp_messages.append({"role": role, "content": msg.content})

    return temp_messages


def generate_heading(thread_id):
    if thread_id in st.session_state["chat_titles"]:
        return st.session_state["chat_titles"][thread_id]

    messages = load_conversation(thread_id)
    snippet = messages[0].content[:250] if messages else "New Chat"

    try:
        response = model.invoke(
            [
                SystemMessage(
                    content=(
                        "Write a 3-to-5-word English title describing the topic of the text inside <chat>. "
                        "Do NOT answer the question. Output ONLY the plain title, no quotes, no markdown."
                    )
                ),
                HumanMessage(content=f"<chat>\n{snippet}\n</chat>"),
            ]
        )
        title = response.content.strip().splitlines()[0][:45]
    except Exception:
        title = " ".join(snippet.split())[:40]

    st.session_state["chat_titles"][thread_id] = title
    return title


# ======================= Top Navbar & Home =======================
active_page = get_active_page()
inject_global_css(hide_sidebar=(active_page == "Home"))
active_page = render_navbar()

if active_page == "Home":
    render_home_page()
    st.stop()

# ==================== Shared Sidebar (Chat + Report) ====================
with st.sidebar:
    render_sidebar_brand()

    if st.button("＋  New chat", use_container_width=True, type="primary"):
        new_chat()
        st.session_state["active_page"] = "Chatbot"
        st.rerun()

    st.markdown(
        '<div class="ms-side-label">Patient report</div>', unsafe_allow_html=True
    )

    uploaded_files = st.file_uploader(
        "Upload medical Reports",
        type=["pdf"],
        accept_multiple_files=True,
        label_visibility="collapsed",
        key=f"pdf_uploader_{st.session_state.uploader_key}",
    )

    if uploaded_files:
        combined_reports = []
        total_pages = 0

        for file in uploaded_files:
            file_text, n_pages = extract_pdf_text(file.name, file.getvalue())
            total_pages += n_pages
            combined_reports.append(
                f'<document filename="{file.name}">\n{file_text}\n</document>'
            )

        st.session_state.uploaded_pdf_text = "\n\n".join(combined_reports)
        st.session_state.uploaded_pdf_names = [f.name for f in uploaded_files]
        st.success(f"Loaded {len(uploaded_files)} PDF(s) ({total_pages} pages total)")

        if st.button("Clear uploaded report", use_container_width=True):
            st.session_state.uploaded_pdf_text = ""
            st.session_state.uploaded_pdf_names = []
            st.session_state.uploader_key += 1  # Forces file_uploader to reset
            st.rerun()
    else:
        st.session_state.uploaded_pdf_text = ""
        st.session_state.uploaded_pdf_names = []

    st.markdown(
        '<div class="ms-side-label">Conversations</div>', unsafe_allow_html=True
    )

    with st.container(key="convos"):
        for thread_id in list(st.session_state["chat_threads"][::-1]):
            messages = load_conversation(thread_id)
            if not messages:
                continue

            col1, col2 = st.columns([5, 1])

            if col1.button(
                generate_heading(thread_id),
                key=f"btn_{thread_id}",
                use_container_width=True,
            ):
                st.session_state["thread_id"] = thread_id
                st.session_state["chat_history"] = messages
                st.session_state["active_page"] = "Chatbot"
                st.rerun()

            if col2.button("🗑️", key=f"del_{thread_id}", help="Delete this chat"):
                delete_thread(thread_id)
                st.session_state["chat_threads"].remove(thread_id)
                st.session_state["chat_titles"].pop(thread_id, None)
                if st.session_state["thread_id"] == thread_id:
                    new_chat()
                st.rerun()

# ============================ Report Page ============================
if active_page == "Report":
    render_medisync_view()
    st.stop()

# ============================ Chatbot UI ============================
# A prompt can be queued by a suggestion button (chat page) or a home-page prompt chip.
queued_prompt = st.session_state.pop("queued_prompt", None)
if st.session_state.pop("queued_new_chat", False) and st.session_state["chat_history"]:
    new_chat()

render_chat_header(st.session_state.uploaded_pdf_names)

# Render history
for msg in st.session_state["chat_history"]:
    if isinstance(msg, HumanMessage):
        with st.chat_message("user", avatar="👤"):
            st.markdown(msg.content)
    elif isinstance(msg, AIMessage) and msg.content:
        with st.chat_message("assistant", avatar="🏥"):
            st.markdown(msg.content)

if not st.session_state["chat_history"] and not queued_prompt:
    render_empty_state()

chat_box = st.chat_input("Ask about your labs, diet, exercise or a medication...")
prompt = chat_box or queued_prompt

if prompt:
    st.session_state.chat_history.append(HumanMessage(content=prompt))
    with st.chat_message("user", avatar="👤"):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar="🏥"):
        with st.spinner("Checking guidelines and trusted sources..."):
            stream_generator = get_health_response(
                user_input=prompt,
                thread_id=st.session_state.thread_id,
                user_pdf_text=st.session_state.get("uploaded_pdf_text", ""),
            )
            final_result = st.write_stream(stream_generator)

    st.session_state["chat_history"].append(AIMessage(content=final_result))
    st.rerun()
