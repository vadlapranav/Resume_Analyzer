# How to Run ResumeAnalyzer Locally in VS Code

This guide explains how to start the `ResumeAnalyzer` project locally on your machine using Visual Studio Code. The project consists of a **Python FastAPI backend** and a **Next.js React frontend**.

## Prerequisites
1. Ensure you have a valid AI Provider API Key (like Google Gemini, OpenAI, or Groq) in your `.env` file at the root of the project. If you don't have one, the AI features will fail.

---

## Step-by-Step Instructions

### 1. Open the Project in VS Code
Open VS Code, click **File > Open Folder**, and select the `ResumeAnalyzer` folder.

### 2. Start the Backend Server (FastAPI)
You need a terminal window running the Python backend.
1. In VS Code, open a new terminal by clicking **Terminal > New Terminal** in the top menu bar.
2. Activate your Python virtual environment by typing this command and pressing Enter:
   ```powershell
   .\venv\Scripts\activate
   ```
   *(You should see `(venv)` appear in green at the start of your terminal line).*
3. Start the backend server by running:
   ```powershell
   python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
   ```
4. You should see a message saying `Application startup complete.` The backend is now running on `http://localhost:8000`.

### 3. Start the Frontend Server (Next.js)
You need a **second** terminal window for the React frontend.
1. Open a second terminal window by clicking the **`+` (plus) icon** in the top right corner of your existing terminal panel in VS Code.
2. Navigate into the frontend folder:
   ```powershell
   cd frontend
   ```
3. Start the frontend development server:
   ```powershell
   npm run dev
   ```
4. You should see a message saying `Ready in ...ms`. The frontend is now running on `http://localhost:3000`.

### 4. Access the Application
Open your web browser (Chrome, Edge, Safari, etc.) and navigate to:
**[http://localhost:3000](http://localhost:3000)**

You can now upload PDFs, analyze resumes, and generate custom DOCX exports!

*(When you are finished, you can stop the servers by clicking into each terminal window and pressing `Ctrl + C`.)*
