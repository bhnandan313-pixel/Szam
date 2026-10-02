# AI Website Builder

A small-scale Emergent-style AI website builder using
multiple agents to generate, review, test and preview
web applications.

## Architecture

User
→ React
→ Flask API
→ Agent Orchestrator
→ Planner
→ Coder
→ Project Workspace
→ Reviewer
→ Tester
→ Docker Sandbox
→ Preview

## Tech Stack

### Frontend
- React
- Vite

### Backend
- Python
- Flask
- Flask-CORS

### AI
- DeepSeek API

### Sandbox
- Docker

## Agents

### Planner
Converts a user request into a structured project plan.

### Coder
Generates project files from the plan.

### Reviewer
Reviews generated files and identifies problems.

### Tester
Sends the project to the execution layer.

### Orchestrator
Controls the complete agent workflow.

## Running the Backend

```bash
cd backend

pip install -r requirements.txt

python app.py