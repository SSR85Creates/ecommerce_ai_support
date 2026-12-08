import html
import sys
from pathlib import Path

import requests
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from integrations.google_sheets.sheets_service import read_records

API_URL = "http://127.0.0.1:8000/chat"
MAX_FILE_SIZE = 5 * 1024 * 1024

st.set_page_config(
    page_title="ShopEase.in Customer Service",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --------------------------------------------------------------------------
# Theme (Amazon.in-style marketplace look)
# --------------------------------------------------------------------------
st.markdown(
    """
<style>
:root {
    --nav-dark: #131921;
    --nav-mid: #232f3e;
    --accent: #febd69;
    --accent-dark: #f3a847;
    --btn-yellow: #ffd814;
    --btn-yellow-border: #fcd200;
    --page-bg: #eaeded;
    --link: #007185;
    --text: #0f1111;
    --muted: #565959;
}

#MainMenu, footer, header[data-testid="stHeader"] { display: none !important; }
.stApp { background: var(--page-bg); font-family: "Amazon Ember", Arial, sans-serif; color: var(--text); }
.block-container { padding: 0 1.5rem 7rem 1.5rem !important; max-width: 100% !important; }

/* ---------- Top navigation ---------- */
.se-topbar {
    background: var(--nav-dark); color: #fff;
    display: flex; align-items: center; gap: 1.4rem;
    padding: .55rem 1.5rem; margin: 0 -1.5rem;
}
.se-logo { font-size: 1.65rem; font-weight: 700; letter-spacing: -.5px; color: #fff; white-space: nowrap; }
.se-logo span { color: var(--accent); font-size: 1rem; font-weight: 400; }
.se-logo small { display:block; height: 3px; width: 70%; margin-top: -4px;
    border-bottom: 3px solid var(--accent); border-radius: 0 0 40px 40px; }
.se-block { line-height: 1.15; white-space: nowrap; }
.se-block .l1 { font-size: .75rem; color: #ccc; }
.se-block .l2 { font-size: .9rem; font-weight: 700; }
.se-search {
    flex: 1; display: flex; height: 40px; border-radius: 6px; overflow: hidden;
    background: #fff; min-width: 200px;
}
.se-search .cat { background: #e6e6e6; color: #555; font-size: .8rem; padding: 0 .8rem;
    display: flex; align-items: center; border-right: 1px solid #cdcdcd; }
.se-search .txt { flex: 1; color: #6f7373; font-size: .95rem; display: flex; align-items: center; padding: 0 .8rem; }
.se-search .go { background: var(--accent); width: 46px; display: flex; align-items: center;
    justify-content: center; font-size: 1.1rem; }
.se-cart { display: flex; align-items: flex-end; gap: .3rem; font-weight: 700; }
.se-cart .count { color: var(--accent); font-size: 1rem; }

.se-subnav {
    background: var(--nav-mid); color: #fff; font-size: .88rem;
    display: flex; gap: 1.3rem; padding: .45rem 1.5rem; margin: 0 -1.5rem 1.2rem -1.5rem;
    white-space: nowrap; overflow-x: auto;
}
.se-subnav b { font-weight: 700; }
.se-subnav .active { border-bottom: 2px solid var(--accent); }

/* ---------- Hero ---------- */
.se-hero h2 { font-size: 1.75rem; font-weight: 400; margin: .2rem 0 .1rem 0; }
.se-hero p { color: var(--muted); margin: 0 0 1rem 0; }

/* ---------- Cards ---------- */
.se-card {
    background: #fff; border-radius: 8px; padding: 1.1rem 1.2rem;
    box-shadow: 0 1px 2px rgba(15,17,17,.15); margin-bottom: 1rem;
}
.se-card h4 { margin: 0 0 .6rem 0; font-size: 1.15rem; font-weight: 700; }
.se-row { display:flex; justify-content: space-between; font-size: .9rem; padding: .25rem 0;
    border-bottom: 1px solid #f0f2f2; }
.se-row:last-child { border-bottom: none; }
.se-row span:first-child { color: var(--muted); }
.se-badge { display:inline-block; background:#067d62; color:#fff; font-size:.72rem;
    padding: .1rem .5rem; border-radius: 3px; font-weight:700; }
.se-link { color: var(--link); font-size: .88rem; }

/* Bordered containers -> white cards */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #fff; border-radius: 8px !important; border: 1px solid #d5d9d9 !important;
}

/* ---------- Help-topic tiles ---------- */
div[class*="st-key-tile_"] button {
    background: #fff !important; color: var(--text) !important;
    border: 1px solid #d5d9d9 !important; border-radius: 8px !important;
    min-height: 74px; width: 100%; text-align: left !important; justify-content: flex-start !important;
    box-shadow: 0 1px 2px rgba(15,17,17,.1); font-size: .95rem !important;
}
div[class*="st-key-tile_"] button:hover { background: #f7fafa !important; border-color: #c7cccc !important; }

/* ---------- Primary (yellow) buttons ---------- */
.stButton > button {
    background: var(--btn-yellow); border: 1px solid var(--btn-yellow-border);
    color: var(--text); border-radius: 100px; font-size: .88rem;
    box-shadow: 0 2px 5px rgba(213,217,217,.5);
}
.stButton > button:hover { background: #f7ca00; border-color: #f2c200; color: var(--text); }

/* ---------- Chat ---------- */
div[data-testid="stChatMessage"] {
    background: #f7f8f8; border: 1px solid #e3e6e6; border-radius: 8px; padding: .7rem .9rem;
}
div[data-testid="stChatInput"] { border: 2px solid var(--accent-dark) !important; border-radius: 8px !important; }
div[data-testid="stBottomBlockContainer"] { background: var(--page-bg); }

/* ---------- File uploader ---------- */
section[data-testid="stFileUploaderDropzone"] { background: #f7fafa; border: 1px dashed #aab7b8; }

/* ---------- Footer ---------- */
.se-footer-top { background: #37475a; color:#fff; text-align:center; padding:.8rem; font-size:.85rem;
    margin: 2rem -1.5rem 0 -1.5rem; }
.se-footer { background: var(--nav-mid); color:#ddd; text-align:center; padding: 1rem; font-size:.8rem;
    margin: 0 -1.5rem; }

@media (max-width: 900px) {
    .se-hide-sm { display: none !important; }
    .se-topbar { gap: .8rem; }
}
</style>
""",
    unsafe_allow_html=True,
)

# --------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------
@st.cache_data(ttl=60)
def load_customers():
    return read_records("Users")


try:
    customers = load_customers()
except Exception as exc:
    st.error(f"Unable to load customer profiles: {exc}")
    st.stop()

active_customers = [
    customer for customer in customers
    if str(customer.get("account_status", "")).strip().lower() == "active"
]

if not active_customers:
    st.warning("No active customer profiles found.")
    st.stop()

customer_options = {
    f"{customer['full_name']} ({customer['user_id']})": customer
    for customer in active_customers
}

# --------------------------------------------------------------------------
# Session state
# --------------------------------------------------------------------------
st.session_state.setdefault("messages", [])
st.session_state.setdefault("pending_prompt", None)
st.session_state.setdefault("customer_key", list(customer_options.keys())[0])

if st.session_state.customer_key not in customer_options:
    st.session_state.customer_key = list(customer_options.keys())[0]

selected_customer = customer_options[st.session_state.customer_key]
user_id = selected_customer["user_id"]

if st.session_state.get("active_user") != user_id:
    st.session_state.messages = []
    st.session_state.active_user = user_id

full_name = str(selected_customer.get("full_name", "Customer"))
first_name = html.escape(full_name.split()[0] if full_name.strip() else "Customer")
safe_name = html.escape(full_name)
safe_email = html.escape(str(selected_customer.get("email", "N/A")))
safe_id = html.escape(str(user_id))
msg_count = len([m for m in st.session_state.messages if m["role"] == "user"])

# --------------------------------------------------------------------------
# Header + sub-navigation
# --------------------------------------------------------------------------
st.markdown(
    f"""
<div class="se-topbar">
  <div class="se-logo">shopease<span>.in</span><small></small></div>
  <div class="se-block se-hide-sm">
    <div class="l1">Delivering to {first_name}</div>
    <div class="l2">📍 Update location</div>
  </div>
  <div class="se-search">
    <div class="cat se-hide-sm">Help ▾</div>
    <div class="txt">Describe your issue in the chat box below…</div>
    <div class="go">🔍</div>
  </div>
  <div class="se-block se-hide-sm"><div class="l1">EN</div><div class="l2">🇮🇳</div></div>
  <div class="se-block">
    <div class="l1">Hello, {first_name}</div>
    <div class="l2">Account &amp; Lists ▾</div>
  </div>
  <div class="se-block se-hide-sm">
    <div class="l1">Returns</div>
    <div class="l2">&amp; Orders</div>
  </div>
  <div class="se-cart">🛒 <span class="count">{msg_count}</span><span class="se-hide-sm">Chats</span></div>
</div>
<div class="se-subnav">
  <b>☰ All</b><span>Today's Deals</span><span class="active">Customer Service</span>
  <span>Your Orders</span><span>Returns &amp; Refunds</span><span>Gift Cards</span>
  <span>Sell</span><span>Mobiles</span><span>Electronics</span><span>Fashion</span>
</div>
""",
    unsafe_allow_html=True,
)

# --------------------------------------------------------------------------
# Hero
# --------------------------------------------------------------------------
st.markdown(
    f"""
<div class="se-hero">
  <h2>Hello, {first_name}. What can we help you with?</h2>
  <p>Pick a topic or chat with ShopEase Assistant, our AI support agent, available 24×7.</p>
</div>
""",
    unsafe_allow_html=True,
)

HELP_TOPICS = [
    ("orders", "📦  Your Orders", "Track packages · Edit or cancel orders",
     "I want to track my most recent order."),
    ("returns", "↩️  Returns & Refunds", "Return or exchange items",
     "I want to return an item and get a refund."),
    ("cancel", "❌  Cancel an Order", "Cancel items not yet shipped",
     "I want to cancel an order that hasn't shipped yet."),
    ("payment", "💳  Payment Issues", "Failed payments · Double charges",
     "My payment failed but money was debited from my account."),
    ("delivery", "🚚  Delivery Problems", "Late, missing or damaged",
     "My package is delayed. Where is it?"),
    ("address", "🏠  Manage Addresses", "Update delivery address",
     "How do I change the delivery address for my order?"),
    ("account", "🔐  Account Settings", "Email, password & profile",
     "I need help updating my account details."),
    ("other", "💬  Something Else", "Talk to ShopEase Assistant",
     "I need help with something else."),
]

tile_rows = [HELP_TOPICS[:4], HELP_TOPICS[4:]]
for row in tile_rows:
    cols = st.columns(4)
    for col, (key, title, sub, prompt_text) in zip(cols, row):
        with col:
            if st.button(f"{title}\n\n{sub}", key=f"tile_{key}", use_container_width=True):
                st.session_state.pending_prompt = prompt_text

st.write("")

# --------------------------------------------------------------------------
# Main layout: chat (left) + account panel (right)
# --------------------------------------------------------------------------
col_main, col_side = st.columns([2.4, 1], gap="large")

with col_side:
    with st.container(border=True):
        st.markdown("#### Signed in as")
        st.selectbox(
            "Switch customer",
            list(customer_options.keys()),
            key="customer_key",
            label_visibility="collapsed",
        )
        st.markdown(
            f"""
<div class="se-row"><span>Name</span><span>{safe_name}</span></div>
<div class="se-row"><span>Customer ID</span><span>{safe_id}</span></div>
<div class="se-row"><span>Email</span><span>{safe_email}</span></div>
<div class="se-row"><span>Status</span><span class="se-badge">ACTIVE</span></div>
""",
            unsafe_allow_html=True,
        )

    with st.container(border=True):
        st.markdown("#### Attach a document")
        uploaded_file = st.file_uploader(
            "Invoice, photo of damaged item, etc. (PDF, PNG, JPG · max 5 MB)",
            type=["pdf", "png", "jpg", "jpeg"],
        )
        valid_attachment = None
        if uploaded_file is not None:
            if uploaded_file.size > MAX_FILE_SIZE:
                st.error("File exceeds the 5 MB upload limit.")
            else:
                valid_attachment = uploaded_file
                st.success(f"Attached: {uploaded_file.name}")
                st.caption(
                    "Attachment is selected for the demo. "
                    "File-content analysis is not connected to the backend yet."
                )

    with st.container(border=True):
        st.markdown("#### Conversation")
        st.caption(f"{msg_count} message(s) sent this session")
        if st.button("Clear Chat History", use_container_width=True):
            st.session_state.messages = []
            st.session_state.pending_prompt = None
            st.rerun()

with col_main:
    chat_box = st.container(border=True)
    with chat_box:
        st.markdown(
            "#### 🛍️ ShopEase Assistant &nbsp;"
            "<span class='se-badge'>● Online</span>",
            unsafe_allow_html=True,
        )
        st.caption("Typically replies in a few seconds · Powered by AI")
        st.divider()

        if not st.session_state.messages:
            with st.chat_message("assistant", avatar="🛍️"):
                st.markdown(
                    f"Hi **{first_name}**! 👋 I'm the ShopEase Assistant. "
                    "I can help with orders, returns, refunds, payments and deliveries. "
                    "Choose a topic above or type your question below."
                )

        for message in st.session_state.messages:
            avatar = "🧑" if message["role"] == "user" else "🛍️"
            with st.chat_message(message["role"], avatar=avatar):
                st.markdown(message["content"])

# --------------------------------------------------------------------------
# Input (pinned to bottom) + request handling
# --------------------------------------------------------------------------
typed_prompt = st.chat_input("Type your question, e.g. “Where is my order?”")
prompt = typed_prompt or st.session_state.pending_prompt
st.session_state.pending_prompt = None

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})

    with chat_box:
        with st.chat_message("user", avatar="🧑"):
            st.markdown(prompt)

        with st.chat_message("assistant", avatar="🛍️"):
            with st.spinner("ShopEase Assistant is looking into this…"):
                try:
                    response = requests.post(
                        API_URL,
                        json={"user_id": user_id, "message": prompt},
                        timeout=180,
                    )
                    response.raise_for_status()
                    answer = response.json()["response"]

                    st.markdown(answer)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": answer}
                    )

                except requests.exceptions.RequestException as exc:
                    st.error(f"Unable to connect to the support API: {exc}")

                except (KeyError, ValueError) as exc:
                    st.error(f"Unexpected API response: {exc}")

# --------------------------------------------------------------------------
# Footer
# --------------------------------------------------------------------------
st.markdown(
    """
<div class="se-footer-top">Back to top</div>
<div class="se-footer">
  ShopEase AI Support · Assignment Demo<br>
  © 2026 ShopEase.in · Conditions of Use · Privacy Notice
</div>
""",
    unsafe_allow_html=True,
)