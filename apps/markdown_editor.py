import streamlit as st

st.set_page_config(page_title="Markdown Editor", page_icon="✍️", layout="wide")

st.title("✍️ Live Markdown Editor")
st.markdown("Type Markdown on the left and see the rendered result on the right.")

# Create a two-column layout
col1, col2 = st.columns(2)

with col1:
    st.subheader("Editor")
    # Default text for the editor
    default_md = """# Hello, Markdown!
    
This is a live preview editor.

## Features
- **Bold text**
- *Italic text*
- [Links](https://streamlit.io)

### Code snippet
```python
def greet():
    print("Hello, world!")
```

> "Streamlit is awesome!"
"""
    # The text area where the user types
    md_input = st.text_area("Markdown Input", value=default_md, height=500, label_visibility="collapsed")

with col2:
    st.subheader("Preview")
    st.markdown("---")
    # Render the user's input as markdown
    st.markdown(md_input)
    st.markdown("---")
