import streamlit as st

st.set_page_config(page_title="Text Analyzer", page_icon="📝", layout="centered")

st.title("📝 Text Analyzer")
st.markdown("Instantly count words, characters, and estimate reading time.")

text = st.text_area("Enter your text here:", height=250)

if text:
    words = len(text.split())
    chars = len(text)
    chars_no_spaces = len(text.replace(" ", ""))
    sentences = max(1, text.count('.') + text.count('!') + text.count('?'))
    reading_time = max(1, round(words / 200)) # Avg reading speed ~200 wpm

    col1, col2, col3 = st.columns(3)
    col1.metric("Words", words)
    col2.metric("Characters", chars)
    col3.metric("Sentences", sentences)
    
    st.divider()
    col4, col5 = st.columns(2)
    col4.metric("Chars (No Spaces)", chars_no_spaces)
    col5.metric("Est. Reading Time", f"{reading_time} min")
else:
    st.info("Start typing to see analytics.")
