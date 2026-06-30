import streamlit as st

st.set_page_config(page_title="Calculator", page_icon="🧮", layout="centered")

st.title("🧮 Calculator")
st.markdown("A simple arithmetic calculator.")

# Initialize session state for the expression
if "calc_expr" not in st.session_state:
    st.session_state.calc_expr = ""

def button_click(val):
    if val == "=":
        try:
            # Evaluate the expression safely
            # Only allow basic math operations
            allowed_chars = set("0123456789+-*/.()")
            if all(c in allowed_chars for c in st.session_state.calc_expr):
                result = str(eval(st.session_state.calc_expr))
                st.session_state.calc_expr = result
            else:
                st.session_state.calc_expr = "Error"
        except Exception:
            st.session_state.calc_expr = "Error"
    elif val == "C":
        st.session_state.calc_expr = ""
    else:
        # Don't append if there's an error
        if st.session_state.calc_expr == "Error":
            st.session_state.calc_expr = ""
        st.session_state.calc_expr += str(val)

# Display the expression
st.text_input("Result", value=st.session_state.calc_expr, disabled=True, key="display")

# Create the button grid
buttons = [
    ["7", "8", "9", "/"],
    ["4", "5", "6", "*"],
    ["1", "2", "3", "-"],
    ["C", "0", "=", "+"]
]

for row in buttons:
    cols = st.columns(4)
    for i, button_label in enumerate(row):
        with cols[i]:
            st.button(
                button_label,
                use_container_width=True,
                on_click=button_click,
                args=(button_label,)
            )
