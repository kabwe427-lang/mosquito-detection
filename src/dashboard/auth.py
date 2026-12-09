import streamlit as st
from argon2 import PasswordHasher
from argon2.exceptions import (
    VerifyMismatchError,
    VerificationError,
    InvalidHashError,
)


def require_login():
    """Require valid credentials before displaying the dashboard."""

    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False

    if st.session_state["authenticated"]:
        if st.sidebar.button("Log out"):
            st.session_state["authenticated"] = False
            st.rerun()
        return

    st.title("MosquitoWatch")
    st.subheader("Secure Login")
    st.write("Please log in to access the dashboard.")

    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in")

    if submitted:
        try:
            expected_username = st.secrets["auth"]["username"]
            password_hash = st.secrets["auth"]["password_hash"]

            if username != expected_username:
                st.error("Incorrect username or password.")
                st.stop()

            PasswordHasher().verify(password_hash, password)

            st.session_state["authenticated"] = True
            st.rerun()

        except VerifyMismatchError:
            st.error("Incorrect username or password.")
        except (VerificationError, InvalidHashError, KeyError):
            st.error("Login configuration error. Check the secrets file.")

    st.stop()