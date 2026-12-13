
import streamlit as st

st.set_page_config(
    page_title="LearnAI X 2.0",
    page_icon="🎓",
    layout="wide"
)

st.title("🎓 LearnAI X 2.0")
st.subheader("AI-Powered Learning Platform")

st.markdown("""
Welcome to LearnAI X 2.0!

Your personal platform for:
- 📚 Personalized Learning
- 🎯 Career Goal Tracking
- 📊 Learning Progress
- 🤖 AI Learning Assistant
- 💼 Career Development
""")

st.divider()

st.header("🚀 Student Dashboard")

name = st.text_input("Enter your name")
department = st.selectbox(
    "Select your department",
    ["AI & Data Science", "Computer Science", "Information Technology"]
)

goal = st.selectbox(
    "Your career goal",
    ["AI Engineer", "Data Scientist", "Software Developer"]
)

if st.button("Get Started"):
    if name.strip():
        st.success(f"Welcome, {name}!")
        st.write("Department:", department)
        st.write("Career Goal:", goal)
    else:
        st.warning("Please enter your name.")

st.divider()
st.caption("Developed by Balaji Arikicherla | LearnAI X 2.0")
