import streamlit as st

st.set_page_config(page_title="Habit Tracker", page_icon="✅", layout="centered")

st.title("✅ Daily Habit Tracker")

if "habits" not in st.session_state:
    st.session_state.habits = {"Drink Water": False, "Exercise": False, "Read 10 Pages": False}

new_habit = st.text_input("Add a new habit:")
if st.button("Add Habit") and new_habit:
    if new_habit not in st.session_state.habits:
        st.session_state.habits[new_habit] = False
        st.success(f"Added {new_habit}!")

st.divider()

st.subheader("Today's Habits")
completed = 0
for habit, is_done in st.session_state.habits.items():
    checked = st.checkbox(habit, value=is_done, key=habit)
    st.session_state.habits[habit] = checked
    if checked:
        completed += 1

total = len(st.session_state.habits)
if total > 0:
    progress = completed / total
    st.progress(progress)
    st.write(f"**Progress:** {completed} / {total} completed")
    
    if progress == 1.0:
        st.success("Amazing! You completed all your habits today!")
        st.balloons()
