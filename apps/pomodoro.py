import streamlit as st
import time

st.set_page_config(page_title="Pomodoro Timer", page_icon="🍅", layout="centered")

st.title("🍅 Pomodoro Timer")

work_minutes = st.number_input("Work Duration (minutes)", min_value=1, value=25)
break_minutes = st.number_input("Break Duration (minutes)", min_value=1, value=5)

if "time_left" not in st.session_state:
    st.session_state.time_left = 0
if "timer_running" not in st.session_state:
    st.session_state.timer_running = False
if "mode" not in st.session_state:
    st.session_state.mode = "Work" # Work or Break

timer_display = st.empty()

col1, col2 = st.columns(2)

def format_time(seconds):
    mins, secs = divmod(seconds, 60)
    return f"{mins:02d}:{secs:02d}"

with col1:
    if st.button("Start Work Timer", use_container_width=True, type="primary"):
        st.session_state.time_left = work_minutes * 60
        st.session_state.mode = "Work"
        st.session_state.timer_running = True

with col2:
    if st.button("Start Break Timer", use_container_width=True):
        st.session_state.time_left = break_minutes * 60
        st.session_state.mode = "Break"
        st.session_state.timer_running = True

if st.button("Stop Timer", use_container_width=True):
    st.session_state.timer_running = False
    st.session_state.time_left = 0

if st.session_state.timer_running and st.session_state.time_left > 0:
    st.session_state.time_left -= 1
    time.sleep(1)
    timer_display.metric(f"Current Mode: {st.session_state.mode}", format_time(st.session_state.time_left))
    st.rerun()
elif st.session_state.time_left == 0 and st.session_state.timer_running:
    st.session_state.timer_running = False
    st.success(f"{st.session_state.mode} Session Complete!")
    st.snow()
    timer_display.metric(f"Current Mode: {st.session_state.mode}", "00:00")
else:
    timer_display.metric(f"Current Mode: {st.session_state.mode}", format_time(st.session_state.time_left))
