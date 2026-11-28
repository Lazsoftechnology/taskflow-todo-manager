import json
import os
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox
from google import genai

DATA_FILE = "tasks.json"
_gemini_client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

def call_gpt(prompt: str) -> str:
    models_to_try = [
        "gemini-3.8-flash",
        "gemini-3.5-flash-lite",
        "gemini-3.7-flash",
    ]
    last_error = None

    for model_name in models_to_try:
        for attempt in range(2):
            try:
                response = _gemini_client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                return response.text or ""
            except Exception as exc:
                last_error = exc
                message = str(exc)
                if "503" in message or "UNAVAILABLE" in message:
                    time.sleep(1.0 * (attempt + 1))
                    continue
                if "404" in message or "NOT_FOUND" in message:
                    break
                raise

    raise last_error
    
class ModernTodoApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("TaskFlow — To-Do Manager")
        self.root.geometry("560x650")
        self.root.minsize(480, 520)

        self.colors = {
            "bg": "#F4F6F9",
            "card": "#FFFFFF",
            "primary": "#4F46E5",
            "primary_hover": "#4338CA",
            "text": "#1E293B",
            "muted": "#64748B",
            "border": "#E2E8F0",
            "select_bg": "#EEF2FF",
        }

        self.root.configure(bg=self.colors["bg"])
        self.tasks = []
        self.visible_indices = []
        self.current_filter = tk.StringVar(value="All")
        self._is_loading = False
        self._dot_count = 0
        self._setup_styles()
        self._build_ui()
        self._load_tasks()
        self._refresh_list()

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("TFrame", background=self.colors["bg"])
        style.configure("Card.TFrame", background=self.colors["card"])

        style.configure(
            "Title.TLabel",
            background=self.colors["bg"],
            foreground=self.colors["text"],
            font=("Segoe UI", 20, "bold"),
        )
        style.configure(
            "Subtitle.TLabel",
            background=self.colors["bg"],
            foreground=self.colors["muted"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "Status.TLabel",
            background=self.colors["bg"],
            foreground=self.colors["muted"],
            font=("Segoe UI", 9),
        )

        # Primary button for adding tasks
        style.configure(
            "Primary.TButton",
            background=self.colors["primary"],
            foreground="#FFFFFF",
            font=("Segoe UI", 10, "bold"),
            borderwidth=0,
            padding=(14, 8),
        )
        style.map(
            "Primary.TButton",
            background=[("active", self.colors["primary_hover"])],
        )

        # Secondary buttons for AI breakdown and task actions
        style.configure(
            "Action.TButton",
            background=self.colors["card"],
            foreground=self.colors["text"],
            font=("Segoe UI", 9, "bold"),
            bordercolor=self.colors["border"],
            borderwidth=1,
            padding=(12, 6),
        )
        style.map(
            "Action.TButton",
            background=[("active", self.colors["select_bg"])],
        )

        # Filter options styled cleanly
        style.configure(
            "Filter.TRadiobutton",
            background=self.colors["bg"],
            foreground=self.colors["muted"],
            font=("Segoe UI", 9, "bold"),
            indicatorcolor=self.colors["bg"],
            padding=(8, 4),
        )
        style.map(
            "Filter.TRadiobutton",
            foreground=[("selected", self.colors["primary"])],
        )

    def _build_ui(self):
        container = ttk.Frame(self.root, padding=24)
        container.pack(fill=tk.BOTH, expand=True)

        # 1. Header
        header = ttk.Frame(container)
        header.pack(fill=tk.X, pady=(0, 16))

        ttk.Label(header, text="TaskFlow", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Press Enter to add, click ✨ Break Down for AI steps, double-click to toggle done",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(2, 0))

        # 2. Input Card (Task entry + Priority + AI Break Down + Add)
        input_card = ttk.Frame(container, style="Card.TFrame", padding=12)
        input_card.pack(fill=tk.X, pady=(0, 14))

        self.task_entry = tk.Entry(
            input_card,
            font=("Segoe UI", 11),
            fg=self.colors["text"],
            bg=self.colors["card"],
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=self.colors["border"],
            highlightcolor=self.colors["primary"],
        )
        self.task_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=7, padx=(0, 10))
        self.task_entry.focus()

        self.priority_var = tk.StringVar(value="Normal")
        priority_menu = ttk.Combobox(
            input_card,
            textvariable=self.priority_var,
            values=["High", "Normal", "Low"],
            state="readonly",
            width=8,
            font=("Segoe UI", 9),
        )
        priority_menu.pack(side=tk.LEFT, padx=(0, 10), ipady=5)

        add_btn = ttk.Button(
            input_card,
            text="+ Add",
            style="Primary.TButton",
            command=lambda: self.add_task(),
        )
        add_btn.pack(side=tk.RIGHT)

        self.breakdown_btn = ttk.Button(
            input_card,
            text="✨ Break Down",
            style="Action.TButton",
            command=lambda: self.breakdown_task(),
        )
        self.breakdown_btn.pack(side=tk.RIGHT, padx=(0, 8))

        # 3. Filter Bar
        filter_bar = ttk.Frame(container)
        filter_bar.pack(fill=tk.X, pady=(0, 8))

        for label in ("All", "Active", "Completed"):
            rb = ttk.Radiobutton(
                filter_bar,
                text=label,
                value=label,
                variable=self.current_filter,
                style="Filter.TRadiobutton",
                command=lambda: self._refresh_list(),
            )
            rb.pack(side=tk.LEFT, padx=(0, 6))

        # 4. Task List Card
        list_card = ttk.Frame(container, style="Card.TFrame", padding=8)
        list_card.pack(fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(list_card)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.listbox = tk.Listbox(
            list_card,
            font=("Segoe UI", 11),
            bg=self.colors["card"],
            fg=self.colors["text"],
            selectbackground=self.colors["select_bg"],
            selectforeground=self.colors["primary"],
            activestyle="none",
            borderwidth=0,
            highlightthickness=0,
            yscrollcommand=scrollbar.set,
        )
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4, pady=4)
        scrollbar.config(command=self.listbox.yview)

        # 5. Bottom Action Controls
        controls = ttk.Frame(container)
        controls.pack(fill=tk.X, pady=(14, 0))

        ttk.Button(
            controls,
            text="✓ Toggle Done",
            style="Action.TButton",
            command=lambda: self.toggle_complete(),
        ).pack(side=tk.LEFT, padx=(0, 8))

        ttk.Button(
            controls,
            text="Delete Selected",
            style="Action.TButton",
            command=lambda: self.delete_task(),
        ).pack(side=tk.LEFT)

        ttk.Button(
            controls,
            text="Edit Selected",
            style="Action.TButton",
            command=lambda: self.edit_task(),
        ).pack(side=tk.LEFT, padx=(8, 0))

        ttk.Button(
            controls,
            text="Clear Completed",
            style="Action.TButton",
            command=lambda: self.clear_completed(),
        ).pack(side=tk.RIGHT)

        # 6. Status Bar
        self.status_label = ttk.Label(container, text="Ready", style="Status.TLabel")
        self.status_label.pack(anchor="w", pady=(10, 0))

        self.task_entry.bind("<Return>", lambda event: self.add_task())
        self.listbox.bind("<Double-Button-1>", lambda event: self.toggle_complete())
        self.listbox.bind("<Delete>", lambda event: self.delete_task())
        self.listbox.bind("<Button-3>", self._on_right_click_task)
        # --- Data Persistence ---
    def _load_tasks(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as file:
                    loaded = json.load(file)
                    if isinstance(loaded, list):
                        self.tasks = loaded
            except (json.JSONDecodeError, OSError):
                self.tasks = []

    def _save_tasks(self):
        with open(DATA_FILE, "w", encoding="utf-8") as file:
            json.dump(self.tasks, file, indent=4)

    # --- Filtering & Display ---
    def _get_filtered_indices(self):
        mode = self.current_filter.get()
        filtered = []
        for idx, task in enumerate(self.tasks):
            if mode == "Active" and task.get("done"):
                continue
            if mode == "Completed" and not task.get("done"):
                continue
            filtered.append(idx)
        return filtered

    def _refresh_list(self):
        self.listbox.delete(0, tk.END)
        self.visible_indices = self._get_filtered_indices()

        priority_badges = {
            "High": "🔴",
            "Normal": "🔵",
            "Low": "⚪",
        }
        priority_colors = {
            "High": "#DC2626",
            "Normal": "#2563EB",
            "Low": "#475569",
        }

        for row_pos, task_idx in enumerate(self.visible_indices):
            task = self.tasks[task_idx]
            is_done = bool(task.get("done"))
            priority = task.get("priority", "Normal")
            check = "✓" if is_done else " "
            badge = priority_badges.get(priority, "🔵")
            title = task.get("title", "")
            self.listbox.insert(tk.END, f" [{check}]  {badge}  {title}")

            if is_done:
                self.listbox.itemconfig(row_pos, fg=self.colors["muted"])
            else:
                self.listbox.itemconfig(
                    row_pos,
                    fg=priority_colors.get(priority, self.colors["text"]),
                )

        remaining = sum(1 for t in self.tasks if not t.get("done"))
        total = len(self.tasks)
        completed = total - remaining
        self.status_label.config(
            text=f"{remaining} remaining • {completed} completed • {total} total"
        )
    # --- Task Actions ---
    def add_task(self):
        title = self.task_entry.get().strip()
        if not title:
            return

        self.tasks.append({
            "title": title,
            "priority": self.priority_var.get(),
            "done": False,
        })
        self.task_entry.delete(0, tk.END)
        self._save_tasks()
        self._refresh_list()

    def _get_selected_task_index(self):
        selected = self.listbox.curselection()
        if not selected:
            messagebox.showinfo("No Selection", "Please select a task in the list first.")
            return None
        return self.visible_indices[selected[0]]

    def toggle_complete(self):
        task_idx = self._get_selected_task_index()
        if task_idx is None:
            return
        self.tasks[task_idx]["done"] = not self.tasks[task_idx].get("done", False)
        self._save_tasks()
        self._refresh_list()

    def delete_task(self):
        task_idx = self._get_selected_task_index()
        if task_idx is None:
            return
        del self.tasks[task_idx]
        self._save_tasks()
        self._refresh_list()

    def clear_completed(self):
        self.tasks = [t for t in self.tasks if not t.get("done")]
        self._save_tasks()
        self._refresh_list()
    def edit_task(self):
        task_idx = self._get_selected_task_index()
        if task_idx is None:
            return

        task = self.tasks[task_idx]

        modal = tk.Toplevel(self.root)
        modal.title("Edit Task")
        modal.geometry("380x185")
        modal.resizable(False, False)
        modal.configure(bg=self.colors["bg"])
        modal.transient(self.root)
        modal.grab_set()

        frame = ttk.Frame(modal, padding=16)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="Task Title:", style="Status.TLabel").pack(anchor="w")
        title_var = tk.StringVar(value=task.get("title", ""))
        title_entry = ttk.Entry(frame, textvariable=title_var, font=("Segoe UI", 10))
        title_entry.pack(fill=tk.X, pady=(4, 12), ipady=3)
        title_entry.focus()
        title_entry.select_range(0, tk.END)

        ttk.Label(frame, text="Priority:", style="Status.TLabel").pack(anchor="w")
        prio_var = tk.StringVar(value=task.get("priority", "Normal"))
        prio_combo = ttk.Combobox(
            frame,
            textvariable=prio_var,
            values=["High", "Normal", "Low"],
            state="readonly",
            font=("Segoe UI", 9),
        )
        prio_combo.pack(fill=tk.X, pady=(4, 14), ipady=2)

        def save_changes(event=None):
            new_title = title_var.get().strip()
            if not new_title:
                messagebox.showwarning("Empty Title", "Task title cannot be empty.", parent=modal)
                return
            self.tasks[task_idx]["title"] = new_title
            self.tasks[task_idx]["priority"] = prio_var.get()
            self._save_tasks()
            self._refresh_list()
            modal.destroy()

        btn_row = ttk.Frame(frame)
        btn_row.pack(fill=tk.X)

        ttk.Button(btn_row, text="Save", style="Primary.TButton", command=save_changes).pack(
            side=tk.RIGHT
        )
        ttk.Button(
            btn_row, text="Cancel", style="Action.TButton", command=modal.destroy
        ).pack(side=tk.RIGHT, padx=(0, 8))

        title_entry.bind("<Return>", save_changes)

    def _on_right_click_task(self, event):
        clicked_row = self.listbox.nearest(event.y)
        if clicked_row >= 0 and self.listbox.size() > 0:
            self.listbox.selection_clear(0, tk.END)
            self.listbox.selection_set(clicked_row)
            self.listbox.activate(clicked_row)
            self.edit_task()

    # --- AI Breakdown with Loading Indicator ---
    def breakdown_task(self):
        if self._is_loading:
            return

        goal = self.task_entry.get().strip()
        if not goal:
            messagebox.showinfo("Enter a Goal", "Type a task or goal first to break it down.")
            return

        self._is_loading = True
        self._dot_count = 0
        self.task_entry.delete(0, tk.END)
        self.breakdown_btn.config(state="disabled", text="⏳ Thinking...")
        self._animate_loading(goal)

        def worker():
            prompt = (
                f"Break this task into 4 short, actionable to-do steps. "
                f"Return ONLY one step per line, no numbers or bullets:\n{goal}"
            )
            try:
                raw_response = call_gpt(prompt)
                steps = [
                    line.strip(" -•*0123456789. ")
                    for line in raw_response.splitlines()
                    if line.strip()
                ]
            except Exception as exc:
                steps = []
                self.root.after(0, lambda err=exc: messagebox.showerror("AI Error", str(err)))

            self.root.after(0, lambda: self._finish_breakdown(steps))

        threading.Thread(target=worker, daemon=True).start()

    def _animate_loading(self, goal):
        if not self._is_loading:
            return
        dots = "." * ((self._dot_count % 3) + 1)
        self._dot_count += 1
        self.status_label.config(text=f"⏳ Generating sub-tasks for '{goal}'{dots}")
        self.root.after(400, lambda: self._animate_loading(goal))

    def _finish_breakdown(self, steps):
        self._is_loading = False
        self.breakdown_btn.config(state="normal", text="✨ Break Down")
        self._insert_subtasks(steps)

    def _insert_subtasks(self, steps):
        for step in steps[:6]:
            self.tasks.append({
                "title": step,
                "priority": self.priority_var.get(),
                "done": False,
            })
        if steps:
            self._save_tasks()
        self._refresh_list()


if __name__ == "__main__":
    root = tk.Tk()
    app = ModernTodoApp(root)
    root.mainloop()


