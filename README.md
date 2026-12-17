# LearnLoop
### AI-Powered Personalized Learning & Coding Platform

**Learn. Remember. Explain. Repeat.**

LearnLoop is an AI-powered learning platform that transforms the way students approach coding and technical learning. It combines intelligent coding assistance, personalized revision, structured note-taking, and interactive self-explanation into a unified learning environment.

Rather than simply delivering solutions, LearnLoop focuses on helping learners understand concepts, develop problem-solving skills, retain knowledge, and become independent thinkers.

---

## Overview

Traditional coding platforms primarily focus on solving problems and evaluating submissions. However, understanding the logic behind a solution, remembering concepts, and explaining technical knowledge are equally important parts of learning.

LearnLoop addresses this gap through an integrated learning experience that encourages users to:

- Understand problems before writing code.
- Learn through progressive AI-guided assistance.
- Practice coding in an interactive environment.
- Organize knowledge through structured notes.
- Reinforce concepts using active recall and revision.
- Evaluate understanding by explaining concepts to AI.

## Key Features

### 1. AI Coding Mentor
An intelligent coding assistant that supports learners throughout the problem-solving process.

- Context-aware problem explanations.
- Progressive hints to encourage independent thinking.
- Code analysis and optimization suggestions.
- Alternative approaches and solution comparisons.
- Time and space complexity analysis.
- Dry runs and edge-case discussions.

### 2. Interactive Coding Workspace
A browser-based coding environment designed for hands-on practice.

- Integrated Monaco code editor.
- Support for Python, C++, Java, and JavaScript.
- Remote code execution through OnlineCompiler.
- Custom standard input.
- Expected-output comparison with execution results.
- Save and manage problem-specific solutions.

### 3. Smart Notebook
A centralized knowledge-management system for coding practice.

- Create notes for individual problems.
- Automatically save notes.
- Search and organize learning notes.
- Edit and manage previously saved notes.
- Access all notes from a dedicated notebook.

### 4. AI Revision Assistant
An AI-powered revision system that helps learners retain technical knowledge.

- Generate summaries from saved notes.
- Explain difficult concepts.
- Create revision questions and quizzes.
- Practice active recall.
- Receive feedback on answers.

### 5. AI Teaching Partner
An interactive learning experience based on the principle of learning by teaching.

- Explain technical concepts in your own words.
- Interact with AI through contextual questions.
- Identify gaps in conceptual understanding.
- Receive feedback based on your explanations.
- Strengthen knowledge through active learning.

### 6. Learning Progress & History
Monitor learning activity and maintain consistency.

- Track coding problem progress.
- View learning history.
- Monitor completed and attempted problems.
- Review previous learning activities.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, Vite, JavaScript |
| UI & Styling | CSS, Lucide React |
| Code Editor | Monaco Editor |
| Backend | Python, FastAPI |
| Database | SQLAlchemy, SQLite, PostgreSQL |
| AI Integration | Google Gemini, Groq |
| Code Execution | OnlineCompiler API |
| Authentication | JWT |
| Database Migrations | Alembic |
| Testing | Pytest, Vitest |
| Deployment | Vercel, Render |
| Version Control | Git, GitHub |

---

## System Architecture

```text
                 LEARNLOOP
                     |
          +----------+----------+
          |                     |
      Frontend              Backend API
      React + Vite          FastAPI
          |                     |
          |          +----------+----------+
          |          |          |          |
          |        AI Layer  Database  Execution
          |          |          |          |
          |       Gemini      SQLite    OnlineCompiler
          |       Groq        PostgreSQL
          |                     |
          +----------+----------+
                     |
              Learning Experience
```

## Project Structure

```text
LearnLoop/
│
├── backend/
│   ├── app/
│   │   ├── routers/
│   │   ├── services/
│   │   ├── main.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   └── config.py
│   │
│   ├── migrations/
│   ├── tests/
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── App.jsx
│   │   └── api.js
│   │
│   ├── package.json
│   └── vercel.json
│
├── scripts/
├── e2e/
├── render.yaml
└── start_learnloop.bat
```

---

## Getting Started

### Prerequisites

- Python 3.12+
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Archupola/LearnLoop.git
cd LearnLoop
```

### 2. Configure the Backend

Create the backend environment file:

```powershell
Copy-Item backend/.env.example backend/.env
```

Configure the required environment variables in `backend/.env`, including the AI provider, authentication, database, and code execution settings.

### 3. Install Dependencies and Start

On Windows, run the provided startup script:

```powershell
.\start_learnloop.bat
```

The script prepares the application environment, installs dependencies, initializes the database, builds the frontend, and starts the backend server.

### 4. Access the Application

Open your browser:

**http://127.0.0.1:8000**

---

## Environment Configuration

The application uses environment-based configuration for:

- AI provider credentials and model selection.
- Authentication and JWT security.
- Database connectivity.
- CORS configuration.
- Remote code execution.

Refer to the provided `.env.example` files for the configuration variables and their descriptions.

## Current Development Status

| Feature | Status |
|---|---|
| User authentication | Implemented |
| AI Coding Mentor | Implemented |
| Coding workspace | Implemented |
| Multi-language code execution | Implemented |
| Manual expected-output comparison | Implemented |
| Smart Notebook | Implemented |
| AI Revision Assistant | Implemented |
| AI Teaching Partner | Implemented |
| Learning progress tracking | Implemented |
| Production deployment | In progress |

## Future Enhancements

- Automated sample and hidden test-case evaluation.
- Enhanced personalized learning recommendations.
- More programming language support.
- Advanced learning analytics.
- Improved AI-powered knowledge assessment.
- Additional collaborative learning capabilities.

---

## Vision

LearnLoop is built around a simple belief:

**True learning is not about finding the right answer. It is about understanding why it is right.**

By bringing coding practice, AI mentorship, revision, and self-explanation together, LearnLoop aims to create a more effective and engaging approach to technical learning.

---

**Built with a focus on learning, understanding, and continuous improvement.**
