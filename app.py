import os
import json
import sqlite3
import streamlit as st
from dotenv import load_dotenv
from groq import Groq
from tools import init_db, DB_PATH, AVAILABLE_TOOLS, TOOL_SCHEMAS

load_dotenv()
init_db()

st.set_page_config(page_title="AI Task & Memory Assistant", page_icon="🧠", layout="wide")
st.title("🧠 AI Personal Assistant (Tool-Calling + SQLite)")

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    st.error("GROQ_API_KEY not found. Add it to your .env file.")
    st.stop()

client = Groq(api_key=api_key)

# Fetch active models dynamically from Groq
try:
    available_models = [
        m.id for m in client.models.list().data
        if "whisper" not in m.id and "guard" not in m.id
    ]
    available_models.sort()
except Exception as e:
    st.error(f"Could not fetch models: {e}")
    st.stop()

# Sidebar: Model Picker & Live SQLite Database Inspector
with st.sidebar:
    st.header("Settings")
    model_choice = st.selectbox("Model", options=available_models, index=0)

    if st.button("Clear Chat History"):
        st.session_state.agent_messages = []
        st.rerun()

    st.divider()
    st.subheader("🗄️ Live SQLite Memory")
    with sqlite3.connect(DB_PATH) as conn:
        tasks_rows = conn.execute("SELECT id, title, priority, status FROM tasks ORDER BY id DESC").fetchall()
        notes_rows = conn.execute("SELECT id, topic, content FROM notes ORDER BY id DESC").fetchall()

    st.markdown(f"**Tasks ({len(tasks_rows)})**")
    if tasks_rows:
        for tid, title, prio, status in tasks_rows:
            icon = "✅" if status == "completed" else "⬜"
            st.caption(f"{icon} **#{tid}** [{prio}] {title}")
    else:
        st.caption("No tasks saved yet.")

    st.markdown(f"**Personal Notes ({len(notes_rows)})**")
    if notes_rows:
        for nid, topic, content in notes_rows:
            st.caption(f"📝 **#{nid} {topic}:** {content}")
    else:
        st.caption("No notes saved yet.")

SYSTEM_PROMPT = (
    "You are a capable personal AI assistant backed by a persistent SQLite database. "
    "Use your provided Python tools whenever the user asks to add, view, or complete tasks, "
    "or save and recall personal notes. Never invent task IDs or notes—always query the database "
    "first if you need an ID before completing a task."
)

if "agent_messages" not in st.session_state:
    st.session_state.agent_messages = []

# Render UI chat history (only user & final assistant messages)
for msg in st.session_state.agent_messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("tool_logs"):
            with st.expander("Executed Python Functions"):
                for log in msg["tool_logs"]:
                    st.code(log, language="python")

# Agent Execution Loop
def run_agent(user_input: str, model: str) -> tuple[str, list[str]]:
    conversation = [{"role": "system", "content": SYSTEM_PROMPT}]
    for m in st.session_state.agent_messages:
        conversation.append({"role": m["role"], "content": m["content"]})
    conversation.append({"role": "user", "content": user_input})

    tool_logs = []
    max_steps = 5  # Guardrail against infinite tool loops

    for _ in range(max_steps):
        response = client.chat.completions.create(
            model=model,
            messages=conversation,
            tools=TOOL_SCHEMAS,
            tool_choice="auto",
            temperature=0.2,
        )

        msg = response.choices[0].message

        # If the model decided not to call any tool, return its final text answer
        if not msg.tool_calls:
            return msg.content or "Done.", tool_logs

        # Append assistant's tool call request to the working conversation
        conversation.append({
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in msg.tool_calls
            ],
        })

        # Execute each requested Python function locally
        for tc in msg.tool_calls:
            fn_name = tc.function.name
            fn_args = json.loads(tc.function.arguments or "{}")

            if fn_name in AVAILABLE_TOOLS:
                result_str = AVAILABLE_TOOLS[fn_name](**fn_args)
            else:
                result_str = json.dumps({"status": "error", "message": f"Unknown tool: {fn_name}"})

            tool_logs.append(f"{fn_name}({fn_args}) -> {result_str}")

            conversation.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": result_str,
            })

    return "Reached maximum tool execution steps without a final summary.", tool_logs

if prompt := st.chat_input("Try: 'Add a high priority task to review LangGraph' or 'Remember my API port is 8080'"):
    st.session_state.agent_messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking and executing tools..."):
            try:
                reply, logs = run_agent(prompt, model_choice)
                st.markdown(reply)
                if logs:
                    with st.expander("Executed Python Functions"):
                        for log in logs:
                            st.code(log, language="python")

                st.session_state.agent_messages.append({
                    "role": "assistant",
                    "content": reply,
                    "tool_logs": logs,
                })
                st.rerun()  # Refresh sidebar SQLite inspector immediately
            except Exception as e:
                st.error(f"Agent Error: {e}")