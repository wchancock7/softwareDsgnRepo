
import tkinter as tk
from tkinter import messagebox

# Add a new task
def add_task():
    task = task_entry.get()

    if task.strip() == "":
        messagebox.showwarning("Warning", "Enter a task first!")
        return

    task_list.insert(tk.END, task)
    task_entry.delete(0, tk.END)


# Delete the selected task
def delete_task():
    selected = task_list.curselection()

    if selected:
        task_list.delete(selected)
    else:
        messagebox.showwarning("Warning", "Select a task first!")


# Create the main window
window = tk.Tk()
window.title("Task Manager")
window.geometry("400x400")

# Application heading
heading = tk.Label(
    window,
    text="My Task Manager",
    font=("Arial", 18)
)
heading.pack(pady=10)

# Task entry field
task_entry = tk.Entry(window, width=35)
task_entry.pack(pady=10)

# Add task button
add_button = tk.Button(
    window,
    text="Add Task",
    command=add_task
)
add_button.pack(pady=5)

# Task list
task_list = tk.Listbox(window, width=45, height=10)
task_list.pack(pady=10)

# Delete task button
delete_button = tk.Button(
    window,
    text="Delete Selected Task",
    command=delete_task
)
delete_button.pack(pady=5)

# Start the application
window.mainloop()
