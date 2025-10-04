# 🧠 LangChain SQL Data Agent Backend

This is a powerful Python backend built with **FastAPI** that serves as a conversational interface for analyzing user-uploaded data. It leverages **LangChain** and **LangGraph** to create an intelligent AI agent capable of translating natural language questions into secure SQL queries and returning the results, including structured data for frontend visualization.

-----

## ✨ Features

  * **File Upload (CSV/Excel):** Accepts `.csv`, `.xlsx`, and `.xls` files. Uses **Pandas** for robust data cleaning and processing.
  * **Persistent Data Storage:** Automatically converts uploaded files into dedicated tables within an **SQLite** database (`uploaded_files.db`).
  * **Natural Language Querying:** Uses a **LangChain/LangGraph ReAct Agent** powered by **OpenAI's GPT-4o-mini** to accurately generate SQL queries from complex user questions.
  * **Visualization-Ready Output:** The `/query` endpoint is structured to return a `data_sample` (columns and rows) alongside the text answer and SQL query, specifically optimized for chart generation (requiring two-column aggregates).
  * **Conversational Memory:** Utilizes LangGraph's `MemorySaver` to maintain chat history and context across user queries (`thread_id`).
  * **Security Focused:** Includes table validation checks (`is_valid_table`) on data endpoints to prevent SQL injection and unauthorized access.

-----

## 🛠️ Prerequisites

Before running the backend, ensure you have the following installed:

  * **Python 3.9+**
  * An **OpenAI API Key**

-----

## ⚙️ Installation and Setup

### 1\. Clone the repository (Assuming the file is named `app.py`)

```bash
git clone <your-repo-link>
cd <your-repo-directory>
```

### 2\. Set up the Python Environment

It is recommended to use a virtual environment:

```bash
python -m venv venv
source venv/bin/activate  # On Linux/macOS
# venv\Scripts\activate   # On Windows
```

### 3\. Install Dependencies

Install all required Python packages:

```bash
pip install fastapi uvicorn pandas sqlalchemy aiofiles python-multipart langchain langgraph tiktoken openai
```

### 4\. Configuration

The script reads the OpenAI API key from the environment variable `OPENAI_API_KEY`.

**Set your key (required):**

```bash
export OPENAI_API_KEY="sk-proj-..."
# OR manually replace the placeholder in app.py if necessary (not recommended for production).
```

-----

## 🚀 Running the Application

Start the FastAPI server using Uvicorn:

```bash
python app.py
```

The server will start running at `http://127.0.0.1:8000`.

*The database file* (`uploaded_files.db`) *will be automatically created on startup.*

-----

## 🗺️ API Endpoints Overview

The application exposes several REST endpoints, primarily focused on file management and AI interaction.

| Endpoint | Method | Description | Request Body | Response Model |
| :--- | :--- | :--- | :--- | :--- |
| `/` | `GET` | Health Check | None | `{ "message": "..." }` |
| `/upload` | `POST` | Uploads an Excel/CSV file, converts it to an SQLite table, and returns metadata. | `file: UploadFile` | `FileInfo` |
| `/files` | `GET` | Lists all uploaded files and their corresponding table names. | None | `List[FileInfo]` |
| `/files/{file_id}` | `DELETE` | Deletes a file's metadata and drops its corresponding database table. | None | `{ "message": "..." }` |
| `/query` | `POST` | **Main Query Endpoint.** Processes a natural language question using the LangChain agent. | `QueryRequest` | `QueryResponse` |
| `/tables/{table_name}/sample` | `GET` | Returns a sample of rows from a specific uploaded table. | Query Params: `limit` | `{ "columns": [...], "data": [...] }` |
