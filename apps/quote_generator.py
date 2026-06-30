import streamlit as st
import random

st.set_page_config(page_title="Random Quote Generator", page_icon="📜", layout="centered")

st.title("📜 Inspirational Quotes")

quotes = [
    {"quote": "The only way to do great work is to love what you do.", "author": "Steve Jobs"},
    {"quote": "Innovation distinguishes between a leader and a follower.", "author": "Steve Jobs"},
    {"quote": "Stay hungry, stay foolish.", "author": "Steve Jobs"},
    {"quote": "The future belongs to those who believe in the beauty of their dreams.", "author": "Eleanor Roosevelt"},
    {"quote": "It does not matter how slowly you go as long as you do not stop.", "author": "Confucius"},
    {"quote": "Success is not final, failure is not fatal: it is the courage to continue that counts.", "author": "Winston Churchill"},
    {"quote": "Believe you can and you're halfway there.", "author": "Theodore Roosevelt"},
    {"quote": "The secret of getting ahead is getting started.", "author": "Mark Twain"},
    {"quote": "If you can dream it, you can do it.", "author": "Walt Disney"}
]

if "current_quote" not in st.session_state:
    st.session_state.current_quote = random.choice(quotes)

st.markdown("---")
st.markdown(f"### *\"{st.session_state.current_quote['quote']}\"*")
st.markdown(f"**— {st.session_state.current_quote['author']}**")
st.markdown("---")

if st.button("✨ Generate Another Quote", type="primary", use_container_width=True):
    st.session_state.current_quote = random.choice(quotes)
    st.rerun()
