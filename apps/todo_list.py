import streamlit as st

st.set_page_config(page_title="To-Do List", page_icon="📝", layout="centered")

st.title("📝 To-Do List")
st.markdown("Manage your daily tasks.")

if "tasks" not in st.session_state:
    st.session_state.tasks = []

def add_task():
    new_task = st.session_state.new_task_input
    if new_task:
        st.session_state.tasks.append({"task": new_task, "done": False})
        st.session_state.new_task_input = "" # Clear input

def clear_completed():
    st.session_state.tasks = [t for t in st.session_state.tasks if not t["done"]]

# Input for new task
st.text_input("Add a new task:", key="new_task_input", on_change=add_task)
st.button("Add Task", on_click=add_task, type="primary")

st.divider()

# Display tasks
if not st.session_state.tasks:
    st.info("No tasks yet. Add one above!")
else:
    st.subheader("Your Tasks")
    for i, task_info in enumerate(st.session_state.tasks):
        # Use a checkbox for completion status
        is_done = st.checkbox(
            task_info["task"], 
            value=task_info["done"], 
            key=f"task_{i}"
        )
        st.session_state.tasks[i]["done"] = is_done

    st.divider()
    st.button("🧹 Clear Completed Tasks", on_click=clear_completed)
