# TaskFlow — To-Do Manager

A desktop To-Do application built with Python and `tkinter`, featuring priority levels, task filtering, local JSON persistence (`tasks.json`), and AI-powered sub-task breakdown via the Google GenAI SDK.

## Features
- Add tasks with **High**, **Normal**, or **Low** priority and visual color indicators.
- Edit existing tasks via **Edit Selected** or by **right-clicking** a task.
- Toggle completion (double-click or **✓ Toggle Done**), filter by **All / Active / Completed**, delete items, or clear completed tasks.
- Automatic local saving and loading through `tasks.json`.
- **✨ Break Down** button that generates actionable sub-tasks in a background thread with loading feedback and fallback model handling.

## Setup & Run
1. Install the Google GenAI SDK: `pip install google-genai`
2. Set your environment variable: `setx GEMINI_API_KEY "your_api_key_here"`
3. Run the app: `python my_project.py`
