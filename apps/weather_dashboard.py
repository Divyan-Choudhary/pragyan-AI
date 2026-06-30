import streamlit as st
import random

st.set_page_config(page_title="Weather Dashboard", page_icon="🌤️", layout="centered")

st.title("🌤️ Weather Dashboard (Mock)")
st.markdown("Enter a city name to see simulated weather data.")

city = st.text_input("Enter City Name:", value="London")

if st.button("Get Weather", type="primary"):
    # Generate mock data
    temp = random.randint(-5, 40)
    humidity = random.randint(30, 90)
    wind_speed = random.randint(0, 50)
    conditions = random.choice(["Sunny", "Cloudy", "Rainy", "Snowy", "Windy"])
    
    st.subheader(f"Current Weather in {city.title()}")
    col1, col2, col3 = st.columns(3)
    col1.metric("Temperature", f"{temp} °C", f"{random.randint(-2, 2)} °C")
    col2.metric("Humidity", f"{humidity} %", f"{random.randint(-5, 5)} %")
    col3.metric("Condition", conditions)
    
    st.divider()
    st.subheader("7-Day Temperature Forecast")
    
    forecast_data = {
        f"Day {i}": temp + random.randint(-5, 5) for i in range(1, 8)
    }
    st.line_chart(forecast_data)
