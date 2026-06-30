import streamlit as st

st.set_page_config(page_title="Unit Converter", page_icon="⚖️", layout="centered")
st.title("⚖️ Unit Converter")

category = st.selectbox("Select Category", ["Length", "Weight", "Temperature"])

if category == "Length":
    units = ["Meters", "Kilometers", "Miles", "Feet", "Inches"]
    col1, col2 = st.columns(2)
    val = col1.number_input("Value", value=1.0)
    from_unit = col1.selectbox("From", units)
    to_unit = col2.selectbox("To", units)
    
    # Base is Meters
    factors = {"Meters": 1.0, "Kilometers": 1000.0, "Miles": 1609.34, "Feet": 0.3048, "Inches": 0.0254}
    result = val * (factors[from_unit] / factors[to_unit])
    
elif category == "Weight":
    units = ["Kilograms", "Grams", "Pounds", "Ounces"]
    col1, col2 = st.columns(2)
    val = col1.number_input("Value", value=1.0)
    from_unit = col1.selectbox("From", units)
    to_unit = col2.selectbox("To", units)
    
    # Base is Kilograms
    factors = {"Kilograms": 1.0, "Grams": 0.001, "Pounds": 0.453592, "Ounces": 0.0283495}
    result = val * (factors[from_unit] / factors[to_unit])
    
else:
    units = ["Celsius", "Fahrenheit", "Kelvin"]
    col1, col2 = st.columns(2)
    val = col1.number_input("Value", value=0.0)
    from_unit = col1.selectbox("From", units)
    to_unit = col2.selectbox("To", units)
    
    # Convert to Celsius first
    if from_unit == "Fahrenheit":
        c = (val - 32) * 5/9
    elif from_unit == "Kelvin":
        c = val - 273.15
    else:
        c = val
        
    # Convert from Celsius to Target
    if to_unit == "Fahrenheit":
        result = (c * 9/5) + 32
    elif to_unit == "Kelvin":
        result = c + 273.15
    else:
        result = c

st.divider()
st.metric("Result", f"{result:,.4f} {to_unit}")
