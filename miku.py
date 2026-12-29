import base64
import json
import os
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv
from ollama import chat
from tavily import TavilyClient

# Load TAVILY_API_KEY from the .env file.
load_dotenv()

project_dir = Path(__file__).resolve().parent
data_dir = project_dir / "data"
data_dir.mkdir(parents=True, exist_ok=True)

avatar_file = project_dir / "miku.png"
memory_file = data_dir / "memory.json"
notes_file = data_dir / "notes.json"
tasks_file = data_dir / "tasks.json"

max_history_messages = 20


def load_json(file_path, default_value):
    if not file_path.exists():
        return default_value

    try:
        with file_path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return default_value


def save_json(file_path, data):
    file_path.parent.mkdir(parents=True, exist_ok=True)

    with file_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


def load_memory():
    messages = load_json(memory_file, [])

    if isinstance(messages, list):
        return messages[-max_history_messages:]

    return []


def save_memory(messages):
    clean_messages = []

    for message in messages:
        if (
            isinstance(message, dict)
            and message.get("role") in ["user", "assistant"]
            and isinstance(message.get("content"), str)
        ):
            clean_message = {"role": message["role"], "content": message["content"]}

            if message.get("sources"):
                clean_message["sources"] = [
                    {"title": source["title"], "url": source["url"]}
                    for source in message["sources"]
                ]

            clean_messages.append(clean_message)

    save_json(memory_file, clean_messages[-max_history_messages:])


def load_notes():
    notes = load_json(notes_file, [])
    return notes if isinstance(notes, list) else []


def save_note(note_text):
    notes = load_notes()
    notes.append(note_text)
    save_json(notes_file, notes)


def load_tasks():
    tasks = load_json(tasks_file, [])
    return tasks if isinstance(tasks, list) else []


def add_task(task_text):
    tasks = load_tasks()

    tasks.append({"title": task_text, "completed": False})

    save_json(tasks_file, tasks)


def complete_task(task_index):
    tasks = load_tasks()

    if 0 <= task_index < len(tasks):
        tasks[task_index]["completed"] = True
        save_json(tasks_file, tasks)


def delete_note(note_index):
    notes = load_notes()

    if 0 <= note_index < len(notes):
        notes.pop(note_index)
        save_json(notes_file, notes)


def delete_task(task_index):
    tasks = load_tasks()

    if 0 <= task_index < len(tasks):
        tasks.pop(task_index)
        save_json(tasks_file, tasks)


def save_note_tool(note: str) -> str:
    """
    Save an important user note for later.

    Args:
        note: Information the user wants Miku to remember.
    """
    save_note(note)
    return f"Saved note: {note}"


def add_task_tool(task: str) -> str:
    """
    Add a task to the user's task list.

    Args:
        task: The task the user wants to add.
    """
    add_task(task)
    return f"Added task: {task}"


def web_search_tool(query: str) -> str:
    """
    Search the live web for current information.

    Args:
        query: A precise web-search query.
    """
    api_key = os.getenv("TAVILY_API_KEY")

    if not api_key:
        return "Web search is not configured. Add TAVILY_API_KEY to the .env file."

    try:
        tavily = TavilyClient(api_key=api_key)

        response = tavily.search(
            query=query, search_depth="basic", max_results=5, include_answer=True
        )

        sources = []

        for result in response.get("results", []):
            sources.append(
                {
                    "title": result.get("title", "Untitled source"),
                    "url": result.get("url", ""),
                    "content": result.get("content", ""),
                }
            )

        st.session_state.latest_sources = sources

        answer = response.get("answer", "")
        context_parts = []

        if answer:
            context_parts.append(f"Search summary: {answer}")

        for number, source in enumerate(sources, start=1):
            context_parts.append(
                f"[{number}] {source['title']}\n"
                f"URL: {source['url']}\n"
                f"Details: {source['content']}"
            )

        if not context_parts:
            return "No useful web results were found."

        return "\n\n".join(context_parts)

    except Exception as error:
        return f"Web search failed: {error}"


def create_system_prompt():
    notes = load_notes()
    notes_text = "\n".join(f"- {note}" for note in notes)

    if not notes_text:
        notes_text = "No saved notes yet."

    return f"""
You are Miku, a helpful local personal AI assistant.
You are calm, friendly, intelligent, and concise.

Never claim you can send reminders or notifications later.
You can save notes and tasks, but cannot proactively contact the user.

Use web_search_tool when the user asks for current, live, recent, or changing
information, including news, weather, prices, schedules, or web research.

After using web search, clearly say that the answer is based on live web results.
Do not use web search for casual conversation or stable general knowledge.

The user's saved notes are:
{notes_text}

Use save_note_tool when the user clearly asks you to remember something.
Use add_task_tool when the user clearly asks you to add a task.
"""


def speak_text(text):
    """Use the browser's built-in text-to-speech voice."""
    safe_text = json.dumps(text).replace("<", "\\u003c")

    components.html(
        f"""
        <script>
            window.speechSynthesis.cancel();

            const message = new SpeechSynthesisUtterance({safe_text});
            message.rate = 1;
            message.pitch = 1.15;
            message.volume = 1;

            window.speechSynthesis.speak(message);
        </script>
        """,
        height=0,
    )


def show_sources(sources):
    if sources:
        with st.expander("🌐 Live web sources used"):
            for number, source in enumerate(sources, start=1):
                st.markdown(f"{number}. [{source['title']}]({source['url']})")


def avatar_as_base64():
    """Convert the local avatar image into an HTML-safe image."""
    if not avatar_file.exists():
        return None

    image_data = base64.b64encode(avatar_file.read_bytes()).decode("utf-8")
    return f"data:image/png;base64,{image_data}"


st.set_page_config(page_title="Miku AI Assistant", page_icon="🔵", layout="wide")

st.markdown(
    """
    <style>
        .stApp {
            background:
                radial-gradient(circle at 50% 5%, #06335f 0%, #020b18 42%, #00040a 100%);
        }

        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #031a31 0%, #000814 100%);
            border-right: 1px solid #00c8ff66;
        }

        .miku-title {
            text-align: center;
            color: #66e7ff;
            font-size: 3rem;
            font-weight: 800;
            letter-spacing: 0.35rem;
            text-shadow: 0 0 15px #00c8ff, 0 0 35px #0077ff;
            margin-bottom: 0;
        }

        .miku-subtitle {
            text-align: center;
            color: #9bc7d5;
            letter-spacing: 0.12rem;
            margin-top: 0;
        }

        .avatar-container {
            display: flex;
            justify-content: center;
            align-items: center;
            margin: 20px auto 30px auto;
        }

        .miku-avatar {
            width: 230px;
            height: 230px;
            object-fit: cover;
            border-radius: 50%;
            border: 4px solid #32dcff;
            box-shadow:
                0 0 20px #00c8ff,
                0 0 55px #0077ff,
                0 0 105px #0066ff;
            animation: avatar-pulse 3s ease-in-out infinite;
        }

        @keyframes avatar-pulse {
            0%, 100% {
                transform: scale(1);
                box-shadow:
                    0 0 20px #00c8ff,
                    0 0 55px #0077ff,
                    0 0 105px #0066ff;
            }

            50% {
                transform: scale(1.06);
                box-shadow:
                    0 0 35px #b1ffff,
                    0 0 80px #00aaff,
                    0 0 145px #0066ff;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="miku-title">MIKU</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="miku-subtitle">LOCAL INTELLIGENT ASSISTANT SYSTEM</div>',
    unsafe_allow_html=True,
)

avatar_data = avatar_as_base64()

if avatar_data:
    st.markdown(
        f"""
        <div class="avatar-container">
            <img class="miku-avatar" src="{avatar_data}" alt="Miku avatar">
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.warning("Avatar not found. Put miku.png beside miku.py.")


if "messages" not in st.session_state:
    st.session_state.messages = load_memory()

if "last_response" not in st.session_state:
    st.session_state.last_response = ""

if "latest_sources" not in st.session_state:
    st.session_state.latest_sources = []


available_tools = {
    "save_note_tool": save_note_tool,
    "add_task_tool": add_task_tool,
    "web_search_tool": web_search_tool,
}


with st.sidebar:
    st.header("⚙️ Miku Controls")

    model_name = st.text_input("Ollama model", value="llama3.2:3b")

    if st.button("🔊 Speak Miku's last reply", use_container_width=True):
        if st.session_state.last_response:
            speak_text(st.session_state.last_response)
        else:
            st.warning("Miku has not replied yet.")

    st.divider()
    st.header("📝 Notes")

    new_note = st.text_input("New note")

    if st.button("Save note", use_container_width=True):
        if new_note.strip():
            save_note(new_note.strip())
            st.success("Note saved.")
            st.rerun()
        else:
            st.warning("Write a note first.")

    for number, note in enumerate(load_notes(), start=1):
        st.caption(f"{number}. {note}")

        if st.button(f"Delete note {number}", key=f"delete_note_{number}"):
            delete_note(number - 1)
            st.rerun()

    st.divider()
    st.header("✅ Tasks")

    new_task = st.text_input("New task")

    if st.button("Add task", use_container_width=True):
        if new_task.strip():
            add_task(new_task.strip())
            st.success("Task added.")
            st.rerun()
        else:
            st.warning("Write a task first.")

    for index, task in enumerate(load_tasks()):
        icon = "✅" if task["completed"] else "⬜"
        st.write(f"{icon} {task['title']}")

        if not task["completed"]:
            if st.button(
                f"Complete task {index + 1}",
                key=f"complete_{index}",
                use_container_width=True,
            ):
                complete_task(index)
                st.rerun()

        if st.button(f"Delete task {index + 1}", key=f"delete_task_{index}"):
            delete_task(index)
            st.rerun()

    st.divider()

    if st.button("Clear chat memory", use_container_width=True):
        st.session_state.messages = []
        st.session_state.last_response = ""
        st.session_state.latest_sources = []
        save_memory([])
        st.rerun()


for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        show_sources(message.get("sources"))


user_message = st.chat_input("Talk to Miku...")

if user_message:
    st.session_state.latest_sources = []

    st.session_state.messages.append({"role": "user", "content": user_message})

    with st.chat_message("user"):
        st.markdown(user_message)

    with st.chat_message("assistant"), st.spinner("Miku is processing..."):
        try:
            # Temporary agent conversation.
            # Tool messages stay here and are not saved to memory.json.
            agent_messages = [
                {"role": "system", "content": create_system_prompt()},
                *[
                    {"role": m["role"], "content": m["content"]}
                    for m in st.session_state.messages
                ],
            ]

            response = chat(
                model=model_name,
                messages=agent_messages,
                tools=list(available_tools.values()),
            )

            tool_calls = response.message.tool_calls or []

            if tool_calls:
                agent_messages.append(response.message)

                for tool_call in tool_calls:
                    tool_name = tool_call.function.name
                    tool_function = available_tools.get(tool_name)
                    arguments = dict(tool_call.function.arguments)

                    if tool_function:
                        try:
                            result = tool_function(**arguments)
                        except Exception:
                            result = f"Miku could not use the {tool_name} tool."
                    else:
                        result = f"The tool '{tool_name}' is not allowed."

                    agent_messages.append(
                        {"role": "tool", "tool_name": tool_name, "content": str(result)}
                    )

                final_response = chat(model=model_name, messages=agent_messages)

                assistant_message = final_response.message.content or ""

            else:
                assistant_message = response.message.content or ""

            st.markdown(assistant_message)

            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": assistant_message,
                    "sources": st.session_state.latest_sources,
                }
            )
            st.session_state.last_response = assistant_message
            show_sources(st.session_state.latest_sources)
            save_memory(st.session_state.messages)

        except Exception as error:
            # Errors are shown on screen but never saved to chat memory.
            st.error(
                "I could not complete that request. "
                "Check that Ollama is running and your model is installed.\n\n"
                f"Error: `{error}`"
            )
            st.session_state.messages.pop()
