import streamlit as st
import random

st.set_page_config(page_title="Number Guesser", page_icon="🔢", layout="centered")

st.title("🔢 Number Guessing Game")
st.markdown("I'm thinking of a number between 1 and 100. Can you guess it?")

if "target_number" not in st.session_state:
    st.session_state.target_number = random.randint(1, 100)
    st.session_state.attempts = 0
    st.session_state.game_over = False

guess = st.number_input("Enter your guess:", min_value=1, max_value=100, step=1, disabled=st.session_state.game_over)

if st.button("Submit Guess", disabled=st.session_state.game_over):
    st.session_state.attempts += 1
    
    if guess < st.session_state.target_number:
        st.warning("📉 Too low! Try again.")
    elif guess > st.session_state.target_number:
        st.warning("📈 Too high! Try again.")
    else:
        st.success(f"🎉 Correct! You guessed it in {st.session_state.attempts} attempts.")
        st.balloons()
        st.session_state.game_over = True

if st.session_state.game_over:
    if st.button("Play Again", type="primary"):
        st.session_state.target_number = random.randint(1, 100)
        st.session_state.attempts = 0
        st.session_state.game_over = False
        st.rerun()

st.sidebar.metric("Attempts", st.session_state.attempts)
