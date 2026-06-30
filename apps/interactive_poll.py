import streamlit as st

st.set_page_config(page_title="Interactive Poll", page_icon="📊", layout="centered")

st.title("📊 Live Voting Poll")

if "votes" not in st.session_state:
    st.session_state.votes = {"Python": 10, "JavaScript": 8, "Go": 5, "Rust": 6}
if "has_voted" not in st.session_state:
    st.session_state.has_voted = False

st.subheader("What is your favorite programming language?")

if not st.session_state.has_voted:
    choice = st.radio("Select an option:", list(st.session_state.votes.keys()))
    if st.button("Submit Vote", type="primary"):
        st.session_state.votes[choice] += 1
        st.session_state.has_voted = True
        st.rerun()
else:
    st.success("Thanks for voting!")
    st.divider()
    st.subheader("Current Results")
    
    st.bar_chart(st.session_state.votes)
    
    if st.button("Reset Vote (Debug)"):
        st.session_state.has_voted = False
        st.rerun()
