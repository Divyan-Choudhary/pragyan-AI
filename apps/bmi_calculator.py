import streamlit as st

st.set_page_config(page_title="BMI Calculator", page_icon="⚖️", layout="centered")

st.title("⚖️ BMI Calculator")
st.markdown("Calculate your Body Mass Index (BMI).")

system = st.radio("Measurement System", ["Metric (kg/cm)", "Imperial (lbs/in)"], horizontal=True)

if system.startswith("Metric"):
    weight = st.number_input("Weight (kg)", min_value=1.0, value=70.0, step=0.1)
    height = st.number_input("Height (cm)", min_value=10.0, value=170.0, step=1.0)
    bmi = weight / ((height / 100) ** 2)
else:
    weight = st.number_input("Weight (lbs)", min_value=1.0, value=150.0, step=0.1)
    height = st.number_input("Height (in)", min_value=10.0, value=65.0, step=1.0)
    bmi = (weight / (height ** 2)) * 703

if st.button("Calculate BMI", type="primary"):
    st.divider()
    st.metric("Your BMI", f"{bmi:.1f}")
    
    if bmi < 18.5:
        st.warning("You are categorized as: **Underweight**")
        st.progress(0.2)
    elif 18.5 <= bmi < 25:
        st.success("You are categorized as: **Normal weight**")
        st.progress(0.5)
    elif 25 <= bmi < 30:
        st.warning("You are categorized as: **Overweight**")
        st.progress(0.8)
    else:
        st.error("You are categorized as: **Obese**")
        st.progress(1.0)
