# TaskFlow — AI-Powered Desktop To-Do Manager

A desktop To-Do application built with Python and `tkinter`, featuring priority levels, task filtering, local JSON persistence (`tasks.json`), and AI-powered sub-task breakdown via the Google GenAI SDK.

## Problem Statement
Many simple desktop to-do tools either lack structured organization—such as clear priority levels, status filtering, and reliable local saving—or leave users stuck figuring out how to break large, vague goals into concrete next steps without freezing the interface when external AI requests are slow or busy.

## Benefits
- **Clearer daily focus:** Color-coded priority levels (**High**, **Normal**, **Low**) and **All / Active / Completed** filters make urgent work easy to spot and track.
- **Faster action on big goals:** The **✨ Break Down** feature turns broad tasks into short, actionable sub-tasks using Gemini models.
- **Responsive & persistent workflow:** Background threading keeps the desktop GUI responsive during AI generation, while `tasks.json` preserves tasks automatically across sessions.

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
