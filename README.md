# 🔵 Miku AI Assistant

A friendly personal AI assistant that runs on your own computer, powered by [Ollama](https://ollama.com) and built with Streamlit.

## ✨ What Miku can do

- 💬 **Chat** using a local model, remembering the last 20 messages
- 📝 **Notes:** save and delete them, or ask Miku to remember something
- ✅ **Tasks:** add, complete and delete them, or ask Miku to add one
- 🌐 **Web search:** get current news, weather and more, with source links
- 🔊 **Voice:** hear Miku's latest reply read aloud
- 🧠 **Choose a model:** switch Ollama models from the sidebar
- 🎨 **Custom look:** a dark blue theme with a glowing, pulsing avatar

## 🚀 Setup

1. Install [Ollama](https://ollama.com/download)
2. Download the model: `ollama pull llama3.2:3b`
3. Install the packages: `pip install -r requirements.txt`
4. For web search, create a `.env` file: `TAVILY_API_KEY=your_key_here`
5. Start Miku: `streamlit run miku.py`

To show an avatar, put an image named `miku.png` beside `miku.py`.

## 💡 Things to try

- "Remember that I study Python at 7 PM"
- "Add a task: finish my Python lesson"
- "Search the web for today's AI news"

## 🔒 Privacy

Chats, notes and tasks are stored on your computer in `data/`. The model runs locally when you use a local model. Web search queries are sent to Tavily.

## ⚠️ Limitations

- Miku cannot send reminders or notifications.
- Small models may sometimes use the wrong tool or give wrong answers. Check important information.
- Completing or deleting notes and tasks is done with the sidebar buttons, not through chat.

## 🛣️ Future changes

These are planned ideas, not available yet.

- [ ] Complete and delete tasks by chatting
- [ ] Voice input, so you can talk to Miku
- [ ] Show replies word by word as they are generated
- [ ] Tell Miku the current date and time
- [ ] Edit notes and tasks
- [ ] Reminders with due dates
- [ ] Ask questions about your own files
- [ ] Add automated tests
