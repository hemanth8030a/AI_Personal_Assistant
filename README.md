# 🧠 AI Personal Assistant (Tool-Calling + SQLite)

An autonomous, tool-calling AI assistant built with **Python**, **Streamlit**, **Groq**, and **SQLite**. Instead of merely generating text, the agent interprets natural-language instructions, selects and executes Python functions (`add_task`, `view_tasks`, `complete_task`, `save_note`, `search_notes`), and persists state across sessions in a local SQLite database.

## ✨ Features
- **Autonomous Function Calling Loop:** Uses a bounded multi-step agent loop (`max_steps = 5`) allowing the LLM to chain multiple Python tool calls in a single turn (e.g., querying tasks to find an ID before marking it complete).
- **Persistent SQLite Memory:** Automatically initializes and queries local `tasks` and `notes` tables via Python's built-in `sqlite3` module so data survives app restarts.
- **Live Database Inspector:** Displays real-time SQLite task statuses and saved personal notes directly in the Streamlit sidebar.
- **Transparent Execution Logs:** Expandable tool-call logs reveal the exact Python function names, JSON arguments, and database return payloads for every turn.
- **Dynamic Model Discovery:** Queries the Groq API at startup to populate active tool-capable open-source LLMs.

## 🛠️ Tech Stack
- **Language:** Python 3.10+
- **Frontend UI:** Streamlit
- **LLM Inference & Tool Calling:** Groq Python SDK
- **Database:** SQLite (`sqlite3`)
- **Environment Management:** `python-dotenv`

## 🚀 Getting Started

### 1. Clone the Repository
git clone [https://github.com/your-username/your-repo-name.git](https://github.com/your-username/your-repo-name.git)
cd your-repo-name

2. Install Dependencies
Bash
pip install -r requirements.txt

3. Configure Environment Variables
Create a .env file in the root directory and add your Groq API key (get a free key at console.groq.com):

Code snippet
GROQ_API_KEY=gsk_your_api_key_here

4. Run the Application
Bash
streamlit run app.py
💬 Example Prompts
"Add a high-priority task to finish my FastAPI backend and another task to push my RAG project to GitHub."

"Remember that my local PostgreSQL port is 5433 and my test database is agent_dev."

"Show all my pending tasks."

"Mark the FastAPI task as completed."

"What database port did I save earlier?"

📂 Project Structure
Plaintext
├── app.py              # Streamlit UI, agent reasoning loop, and live SQLite sidebar
├── tools.py            # SQLite schema setup, Python tool functions, and JSON schemas
├── requirements.txt    # Python package dependencies
├── assistant.db        # Auto-generated local SQLite database (add to .gitignore)
└── .env                # Environment variables (excluded from Git)
