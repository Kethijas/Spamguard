import os
import re
import sqlite3
from datetime import datetime, timezone
from urllib.parse import urlparse

import joblib
import streamlit as st

DB_PATH = "spamguard.db"

st.set_page_config(
    page_title="SpamGuard",
    page_icon="🛡️",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Compact styles that work well on phone screens.
st.markdown("""
<style>
.block-container {max-width: 760px; padding-top: 1.2rem; padding-bottom: 2rem;}
.hero {padding: 1.2rem; border-radius: 18px; background: linear-gradient(120deg,#102a56,#2563eb); color:white; text-align:center;}
.hero h1 {color:white; margin:0;}
.hero p {color:#e5efff; margin:.35rem 0 0 0;}
div.stButton > button {width:100%; border-radius:12px; min-height:3rem; font-weight:650;}
.small-note {font-size:.82rem; color:#687386;}
</style>
""", unsafe_allow_html=True)

def init_db():
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                category TEXT NOT NULL,
                preview TEXT NOT NULL,
                result TEXT NOT NULL
            )
        """)

def save_history(category, text, result):
    preview = " ".join(text.split())[:180]
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            "INSERT INTO history(created_at, category, preview, result) VALUES(?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(timespec="seconds"),
             category, preview, result)
        )

@st.cache_resource
def load_text_model():
    path = "models/text_model.joblib"
    return joblib.load(path) if os.path.exists(path) else None

@st.cache_resource
def load_url_model():
    path = "models/url_model.joblib"
    return joblib.load(path) if os.path.exists(path) else None

def simple_url_review(value):
    """Transparent lexical flags only; never opens or fetches the URL."""
    raw = value.strip()
    candidate = raw if "://" in raw else "http://" + raw
    parsed = urlparse(candidate)
    host = (parsed.hostname or "").lower()
    flags = []
    if not host:
        flags.append("Could not parse a hostname")
    if parsed.scheme.lower() != "https":
        flags.append("The URL does not use HTTPS")
    if "@" in raw:
        flags.append("Contains an @ symbol")
    if len(host.split(".")) >= 5:
        flags.append("Has an unusually deep subdomain")
    if re.search(r"\\d{5,}", host):
        flags.append("Hostname contains a long digit sequence")
    if len(raw) > 100:
        flags.append("URL is unusually long")
    terms = ["login", "verify", "password", "account", "wallet", "banking", "confirm"]
    if any(term in raw.lower() for term in terms):
        flags.append("Contains account or verification-related wording")
    return flags

init_db()

with st.sidebar:
    st.title("🛡️ SpamGuard")
    page = st.radio(
        "Navigation",
        ["Dashboard", "SMS Scanner", "Email Scanner", "URL Scanner", "History", "About"]
    )

st.markdown("""
<div class="hero">
  <h1>🛡️ SpamGuard</h1>
  <p>Email • SMS Spam • Phishing Screening</p>
</div>
""", unsafe_allow_html=True)

text_model = load_text_model()
url_model = load_url_model()

if page == "Dashboard":
    st.subheader("Mobile security screening")
    st.write("Analyse pasted message text or a URL using locally loaded machine-learning models.")
    c1, c2 = st.columns(2)
    c1.metric("Text model", "Ready" if text_model else "Not trained")
    c2.metric("URL model", "Ready" if url_model else "Not trained")
    st.info("Choose SMS Scanner, Email Scanner or URL Scanner from the navigation menu.")
    st.markdown("**Project modules**")
    st.markdown("- SMS and email text classification\n- Suspicious URL screening\n- Local prediction history\n- Model evaluation through the training script")
    if not text_model:
        st.warning("Text model missing. Add a labelled dataset and run `python train.py`.")

elif page in ("SMS Scanner", "Email Scanner"):
    category = "SMS" if page == "SMS Scanner" else "Email"
    st.subheader(f"{'📱' if category == 'SMS' else '✉️'} {category} Spam Detection")
    message = st.text_area(
        "Paste message text",
        height=190,
        placeholder="Paste the message content here..."
    )
    if st.button("Analyse Message", type="primary"):
        if not message.strip():
            st.warning("Please enter message text.")
        elif not text_model:
            st.error("Text model is not trained. Add data and run `python train.py`.")
        else:
            result = str(text_model.predict([message])[0]).lower()
            if result == "spam":
                st.error("🚨 SPAM MESSAGE")
            else:
                st.success("✅ NOT CLASSIFIED AS SPAM")
            save_history(category, message, result.upper())
            st.caption("Prediction only. Not classified as spam does not mean the message is genuine or safe.")

elif page == "URL Scanner":
    st.subheader("🔗 Suspicious URL Screening")
    url = st.text_input("Paste a URL", placeholder="https://example.com")
    if st.button("Check URL", type="primary"):
        if not url.strip():
            st.warning("Please enter a URL.")
        elif url_model:
            result = str(url_model.predict([url])[0]).lower()
            if result == "phishing":
                st.error("⚠️ MODEL FLAG: POTENTIAL PHISHING")
            else:
                st.warning("Model did not flag this URL. This is not a safety guarantee.")
            save_history("URL", url, result.upper())
            st.caption("The app analyses the URL text; it does not visit the website.")
        else:
            flags = simple_url_review(url)
            if flags:
                st.error("⚠️ REVIEW THIS URL")
                for flag in flags:
                    st.write("• " + flag)
                result = "REVIEW"
            else:
                st.warning("No configured lexical warning was triggered.")
                result = "NO SIMPLE WARNING"
            save_history("URL", url, result)
            st.caption("This is a basic heuristic, not a trained phishing detector or proof of safety.")

elif page == "History":
    st.subheader("🕘 Detection History")
    with sqlite3.connect(DB_PATH) as con:
        rows = con.execute(
            "SELECT created_at, category, preview, result FROM history ORDER BY id DESC LIMIT 100"
        ).fetchall()
    if not rows:
        st.info("No scans recorded yet.")
    else:
        for created, category, preview, result in rows:
            with st.expander(f"{category} · {result} · {created}"):
                st.write(preview)
        if st.button("Clear history"):
            with sqlite3.connect(DB_PATH) as con:
                con.execute("DELETE FROM history")
            st.rerun()

elif page == "About":
    st.subheader("About SpamGuard")
    st.write(
        "SpamGuard is an MCA educational project demonstrating text classification "
        "and URL screening with Python and machine learning."
    )
    st.markdown("""
    **Technologies**
    - Python and Streamlit
    - TF-IDF feature extraction
    - Logistic Regression
    - SQLite for local demo history

    **Limitations**
    - SMS-only training data does not prove email performance.
    - Email classification needs a separate, suitable labelled email dataset.
    - URL phishing classification needs a separate labelled URL dataset.
    - The fallback URL checks are simple heuristics.
    """)

st.divider()
st.markdown(
    '<p class="small-note">Educational screening only. A prediction is not a security guarantee. '
    'Do not click a link based only on this result.</p>',
    unsafe_allow_html=True
)
