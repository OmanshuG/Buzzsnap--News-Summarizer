import streamlit as st
from auth import (
    login_user, register_user, get_bookmarks, get_user_profile,
    update_user_profile, update_profile_picture, subscribe_user, unsubscribe_user, is_subscribed
)
from news import run, show_bookmarks

st.set_page_config(page_title="BuzzSnap", layout="wide")

# Suppress Streamlit warnings
st.set_option('deprecation.showfileUploaderEncoding', False)

# Session state initialization
if 'page' not in st.session_state:
    st.session_state.page = 'login'

if 'show_bookmarks' not in st.session_state:
    st.session_state.show_bookmarks = False

# Login/Register UI
def login_ui():
    st.title("🔐 Welcome to BuzzSnap")
    choice = st.radio("Login or Register", ["Login", "Register"])
    email = st.text_input("User id")
    password = st.text_input("Password", type="password")

    if choice == "Login":
        if st.button("Login"):
            if login_user(email, password):
                st.session_state.page = 'news'
                st.session_state.email = email
                st.experimental_rerun()
            else:
                st.error("Invalid login credentials.")
    else:
        name = st.text_input("Name")
        if st.button("Register"):
            if register_user(name, email, password):
                st.success("Registration successful. Please log in.")
            else:
                st.error("User already exists.")

# Sidebar with newsletter and bookmark toggle
def sidebar_controls():
    st.sidebar.title("📚 BuzzSnap Menu")
    if "email" in st.session_state:
        st.sidebar.markdown(f"👤 Logged in as: `{st.session_state.email}`")

        # Newsletter subscription
        st.sidebar.markdown("### 🗞️ Newsletter")
        if is_subscribed(st.session_state.email):
            if st.sidebar.button("🔕 Unsubscribe from Newsletter"):
                unsubscribe_user(st.session_state.email)
                st.sidebar.success("You have unsubscribed.")
        else:
            if st.sidebar.button("📩 Subscribe to Newsletter"):
                subscribe_user(st.session_state.email)
                st.sidebar.success("You have subscribed.")

        # Bookmark viewer toggle
        if st.sidebar.button("📑 Show Bookmarks"):
            st.session_state.show_bookmarks = True

        if st.sidebar.button("📰 Show News"):
            st.session_state.show_bookmarks = False

        # Logout
        if st.sidebar.button("🔓 Logout"):
            st.session_state.clear()
            st.experimental_rerun()

# Main logic
if st.session_state.page == 'login':
    login_ui()
else:
    sidebar_controls()

    if st.session_state.show_bookmarks:
        # Always fetch latest bookmarks when showing bookmarks
        st.session_state.bookmarked_articles = get_bookmarks(st.session_state.email)
        show_bookmarks()
    else:
        run()
