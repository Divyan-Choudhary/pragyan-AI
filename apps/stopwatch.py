import streamlit as st
import time

st.set_page_config(page_title="Stopwatch", page_icon="⏱️", layout="centered")

st.title("⏱️ Stopwatch & Timer")

if "start_time" not in st.session_state:
    st.session_state.start_time = None
if "elapsed_time" not in st.session_state:
    st.session_state.elapsed_time = 0.0
if "running" not in st.session_state:
    st.session_state.running = False
if "laps" not in st.session_state:
    st.session_state.laps = []

def format_time(seconds):
    mins, secs = divmod(seconds, 60)
    hours, mins = divmod(mins, 60)
    millis = int((seconds - int(seconds)) * 100)
    return f"{int(hours):02d}:{int(mins):02d}:{int(secs):02d}.{millis:02d}"

col1, col2, col3 = st.columns(3)

with col1:
    if st.button("▶ Start", use_container_width=True, disabled=st.session_state.running):
        st.session_state.start_time = time.time() - st.session_state.elapsed_time
        st.session_state.running = True

with col2:
    if st.button("⏸ Pause", use_container_width=True, disabled=not st.session_state.running):
        st.session_state.elapsed_time = time.time() - st.session_state.start_time
        st.session_state.running = False

with col3:
    if st.button("⏹ Reset", use_container_width=True):
        st.session_state.start_time = None
        st.session_state.elapsed_time = 0.0
        st.session_state.running = False
        st.session_state.laps = []

# Display Timer
timer_placeholder = st.empty()

if st.session_state.running:
    st.session_state.elapsed_time = time.time() - st.session_state.start_time

timer_placeholder.metric("Elapsed Time", format_time(st.session_state.elapsed_time))

if st.button("🏁 Lap", disabled=not st.session_state.running):
    st.session_state.laps.append(st.session_state.elapsed_time)

if st.session_state.laps:
    st.subheader("Laps")
    for i, lap in enumerate(reversed(st.session_state.laps)):
        st.write(f"Lap {len(st.session_state.laps) - i}: {format_time(lap)}")

# Auto-refresh if running
if st.session_state.running:
    time.sleep(0.05)
    st.rerun()
