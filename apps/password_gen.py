import streamlit as st
import random
import string

st.set_page_config(page_title="Password Generator", page_icon="🔐", layout="centered")

st.title("🔐 Secure Password Generator")
st.markdown("Create strong, random passwords instantly.")

length = st.slider("Password Length", min_value=8, max_value=64, value=16)

col1, col2 = st.columns(2)
with col1:
    use_uppercase = st.checkbox("Include Uppercase (A-Z)", value=True)
    use_numbers = st.checkbox("Include Numbers (0-9)", value=True)
with col2:
    use_lowercase = st.checkbox("Include Lowercase (a-z)", value=True)
    use_symbols = st.checkbox("Include Symbols (!@#$)", value=True)

def generate_password():
    chars = ""
    if use_uppercase: chars += string.ascii_uppercase
    if use_lowercase: chars += string.ascii_lowercase
    if use_numbers: chars += string.digits
    if use_symbols: chars += string.punctuation

    if not chars:
        return "Please select at least one character type."

    return "".join(random.choice(chars) for _ in range(length))

if st.button("Generate Password", type="primary", use_container_width=True):
    password = generate_password()
    if password.startswith("Please"):
        st.error(password)
    else:
        st.success("Password Generated!")
        st.code(password, language="")
