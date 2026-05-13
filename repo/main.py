import streamlit as st
from streamlit_folium import st_folium
import folium
import pandas as pd
import numpy as np
import math

# Create a Streamlit app
st.set_page_config(page_title="Calculator", page_icon="calculator")

# Set up the main layout
with st.container():
    # Header with title and logo
    header = st.container()
    with header:
        st.title("Calculator")
        st_folium.st_folium(folium.Map(location=[45.5236, -122.6750], zoom_start=13))

    # Main section for calculations
    main_section = st.container()
    with main_section:
        st.write("Select a calculator operation:")
        
        # Add selectbox for operations
        operations = ["Addition", "Subtraction", "Multiplication", "Division"]
        op = st.selectbox("Operation:", operations)

        if op == "Addition":
            num1, num2 = map(int, st.text_input("Enter first number:").split(), 2)
            result = num1 + num2
        elif op == "Subtraction":
            num1, num2 = map(int, st.text_input("Enter first number:").split(), 2)
            result = num1 - num2
        elif op == "Multiplication":
            num1, num2 = map(float, st.text_input("Enter first number:").split(), 2)
            result = num1 * num2
        elif op == "Division":
            num1, num2 = map(float, st.text_input("Enter first number:").split(), 2)
            if num2 != 0:
                result = num1 / num2
            else:
                result = "Error! Division by zero."
        
        # Display the result
        st.write(f"Result: {result}")