import streamlit as st
import os

st.set_page_config(page_title="App Gallery Hub", page_icon="🏛️", layout="wide")

st.title("🏛️ App Gallery Hub")
st.markdown("Welcome to your pre-installed library of Streamlit applications. Click any app below to launch it!")

# List of apps and their nice display names
APPS = [
    ("Calculator", "calculator.py", "🧮", "A simple arithmetic calculator."),
    ("To-Do List", "todo_list.py", "📝", "Manage your daily tasks with persistent checkboxes."),
    ("Markdown Editor", "markdown_editor.py", "✍️", "Live preview markdown text editor."),
    ("Stopwatch", "stopwatch.py", "⏱️", "A functional stopwatch with lap tracking."),
    ("Password Gen", "password_gen.py", "🔐", "Customizable secure password creator."),
    ("BMI Calculator", "bmi_calculator.py", "⚖️", "Health tool with color-coded results."),
    ("Text Analyzer", "text_analyzer.py", "📝", "Instant word count, characters, and reading time."),
    ("Expense Tracker", "expense_tracker.py", "💸", "Mini finance dashboard with live bar charts."),
    ("Number Guesser", "number_guesser.py", "🔢", "A minigame where you guess the hidden number."),
    ("Pomodoro Timer", "pomodoro.py", "🍅", "Productivity timer with work and break intervals."),
    ("Unit Converter", "unit_converter.py", "📏", "Converts length, weight, and temperature."),
    ("Weather Mock", "weather_dashboard.py", "🌤️", "Simulated weather data and 7-day forecast chart."),
    ("Habit Tracker", "habit_tracker.py", "✅", "Daily grid tracker for custom habits."),
    ("Quote Gen", "quote_generator.py", "📜", "Fetches random inspirational quotes."),
    ("Live Poll", "interactive_poll.py", "📊", "Interactive voting app with live bar chart results.")
]

st.divider()

# Create a 3-column grid for the gallery
cols = st.columns(3)

for i, (name, filename, icon, desc) in enumerate(APPS):
    col = cols[i % 3]
    with col:
        st.subheader(f"{icon} {name}")
        st.markdown(f"*{desc}*")
        
        # In a real environment, this might use subprocess or Streamlit's multipage feature.
        # Here we display the command to run it.
        st.code(f"streamlit run apps/{filename}", language="bash")
        st.write("") # Spacing

st.divider()
st.info("💡 **Tip**: In your terminal, copy and paste any of the `streamlit run` commands above to instantly launch that app!")
