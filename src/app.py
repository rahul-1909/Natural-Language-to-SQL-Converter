import streamlit as st
import json
import os
import sys
import re

# Ensure src directory is in sys.path for Streamlit Cloud deployment
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from datetime import datetime
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage
from database import (
    init_mysql_database, 
    init_sqlite_database, 
    init_csv_database, 
    get_response,
    transcribe_audio
)
import pandas as pd
import plotly.express as px
from logging_utils import setup_logging

load_dotenv()

# Page Configuration & Custom CSS
st.set_page_config(
    page_title="QueryAI • Text-to-SQL Copilot",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# QueryAI visual system: clean enterprise product site (white, navy, one brand blue).
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');
    :root { --navy:#0b1f3a; --brand:#2f5bff; --brand-d:#1e43d6; --soft:#eef2ff; --surface:#f6f8fc; --rule:#e3e8f0; --muted:#5b6b82; --good:#12a174; }
    html, body, [class*="css"], .stApp { font-family: 'Manrope', system-ui, sans-serif; color: var(--navy); }
    .stApp { background: #fff; }
    [data-testid="stHeader"] { background: rgba(255,255,255,0.9); backdrop-filter: blur(6px); border-bottom: 1px solid var(--rule); }
    #MainMenu, footer { visibility: hidden; }
    code, pre, kbd, samp, [data-testid="stCode"] * { font-family: 'JetBrains Mono', ui-monospace, monospace !important; font-size: 0.82rem; }
    .block-container { max-width: 1040px; padding-top: 3.6rem; padding-bottom: 10rem; }

    /* Sidebar */
    [data-testid="stSidebar"] { background: var(--surface); border-right: 1px solid var(--rule); }
    [data-testid="stSidebar"] * { color: var(--navy); }
    [data-testid="stSidebar"] h3 { font-size: 1.35rem; font-weight: 800; letter-spacing: -0.02em; margin-bottom: 0; }
    [data-testid="stSidebar"] h5 { font-size: 0.85rem; font-weight: 700; color: var(--muted); margin: 0.4rem 0 0.2rem; }
    [data-testid="stSidebar"] hr { border-color: var(--rule); margin: 1rem 0; }

    /* Top bar */
    .topbar { display:flex; align-items:center; gap:10px; font-weight:800; font-size:1.2rem; letter-spacing:-0.02em; }
    .logo { width:30px; height:30px; border-radius:8px; background:linear-gradient(135deg,#4a73ff,#1e43d6); color:#fff; display:grid; place-items:center; font-weight:800; font-size:1rem; }
    .status-line { display:flex; gap:10px; align-items:center; justify-content:flex-end; font-size:0.85rem; }
    .db-badge, .model-badge { display:inline-block; padding:5px 12px; border-radius:999px; border:1px solid var(--rule); background:#fff; font-size:0.82rem; color:var(--muted); font-weight:600; }
    .db-badge { background: var(--soft); color: var(--brand-d); border-color:#d6defc; }

    /* Hero */
    .hero { padding: 3.2rem 0 1rem; text-align: center; }
    .hero h1 { font-size: 3.4rem; line-height: 1.08; font-weight: 800; letter-spacing: -0.035em; margin: 0 auto 1.1rem; padding: 0; max-width: 780px; }
    .hero p { font-size: 1.15rem; line-height: 1.6; color: var(--muted); max-width: 600px; margin: 0 auto 2rem; }
    .pills { display:flex; gap:10px; justify-content:center; flex-wrap:wrap; margin-bottom: 2.4rem; }
    .pill { font-size:0.85rem; font-weight:600; color: var(--brand-d); background: var(--soft); border-radius:999px; padding:6px 14px; }

    /* Product window */
    .window { max-width: 760px; margin: 0 auto; text-align:left; background:#fff; border:1px solid var(--rule); border-radius:16px; box-shadow: 0 24px 60px -20px rgba(15,40,100,0.25), 0 2px 6px rgba(15,40,100,0.06); overflow:hidden; }
    .win-bar { display:flex; gap:6px; align-items:center; padding:12px 16px; background:var(--surface); border-bottom:1px solid var(--rule); }
    .win-bar i { width:10px; height:10px; border-radius:50%; background:#d5dbe6; display:block; }
    .win-bar span { margin-left:10px; font-size:0.78rem; color:var(--muted); font-weight:600; }
    .win-body { padding: 20px 22px 22px; }
    .bubble { display:inline-block; background: var(--brand); color:#fff; padding:10px 16px; border-radius:14px 14px 4px 14px; font-weight:600; font-size:0.98rem; margin-left:auto; }
    .bubble-row { display:flex; justify-content:flex-end; margin-bottom:14px; }
    .sqlbox { background:#0f1b30; color:#d8e2f5; border-radius:10px; padding:14px 16px; font-family:'JetBrains Mono',monospace; font-size:0.8rem; line-height:1.75; white-space:pre-wrap; margin-bottom:12px; }
    .sqlbox b { color:#7fa2ff; font-weight:500; }
    .restable { width:100%; border-collapse:collapse; font-size:0.88rem; }
    .restable th { text-align:left; color:var(--muted); font-weight:700; padding:8px 10px; border-bottom:1px solid var(--rule); background:var(--surface); }
    .restable td { padding:8px 10px; border-bottom:1px solid var(--rule); }

    .section-h { text-align:center; font-size:1.7rem; font-weight:800; letter-spacing:-0.025em; margin: 4rem 0 0.4rem; }
    .section-s { text-align:center; color: var(--muted); margin-bottom: 1.6rem; }

    /* Starter cards */
    .st-key-starters .stButton > button { width:100%; min-height: 112px; justify-content:flex-start; align-items:flex-start; text-align:left; background:#fff !important;
        border:1px solid var(--rule) !important; border-radius:14px !important; padding:18px 20px; box-shadow: 0 1px 2px rgba(15,40,100,0.05); transition: box-shadow .15s, border-color .15s, transform .15s; }
    .st-key-starters .stButton > button > div, .st-key-starters [data-testid="stMarkdownContainer"] { width:100%; justify-content:flex-start !important; text-align:left !important; }
    .st-key-starters .stButton > button p { white-space: normal !important; overflow: visible !important; text-overflow: clip !important; text-align:left; margin:0; font-size:0.95rem; line-height:1.5; color:var(--muted); }
    .st-key-starters .stButton > button p strong { display:block; color:var(--navy); font-size:1.05rem; font-weight:700; margin-bottom:4px; }
    .st-key-starters .stButton > button p em { font-style:normal; }
    .st-key-starters .stButton > button:hover { border-color:#b8c7ff !important; box-shadow: 0 10px 28px -12px rgba(47,91,255,0.35); transform: translateY(-2px); color: var(--navy) !important; background:#fff !important; }

    /* Feature row */
    .features { display:grid; grid-template-columns:repeat(3,1fr); gap:20px; margin-top:1rem; }
    .feat { padding:22px; border-radius:14px; background:var(--surface); }
    .feat .ic { width:38px; height:38px; border-radius:10px; background:var(--soft); color:var(--brand-d); display:grid; place-items:center; font-weight:800; margin-bottom:12px; }
    .feat h4 { margin:0 0 6px; font-size:1.05rem; font-weight:700; }
    .feat p { margin:0; color:var(--muted); font-size:0.92rem; line-height:1.55; }
    @media (max-width: 800px) { .features { grid-template-columns:1fr; } .hero h1 { font-size:2.3rem; } }

    /* Buttons */
    .stButton > button, .stDownloadButton > button, [data-testid="stPopover"] > div > button { background:#fff !important; color:var(--navy) !important; border:1px solid #cdd6e4 !important; border-radius:10px !important; font-weight:700; box-shadow:none; }
    .stButton > button:hover, [data-testid="stPopover"] > div > button:hover { border-color: var(--brand) !important; color: var(--brand) !important; }

    /* Conversation */
    [data-testid="stChatMessage"] { background: transparent; padding: 0.5rem 0; }
    [data-testid="stChatMessageAvatarUser"] { background: var(--navy) !important; }
    [data-testid="stChatMessageAvatarAssistant"] { background: var(--brand) !important; }
    [data-testid="stChatMessageAvatarUser"] *, [data-testid="stChatMessageAvatarAssistant"] * { color: #fff !important; }
    [data-testid="stChatMessage"] [data-testid="stCode"] { border-radius: 10px; border: 1px solid var(--rule); border-left: 4px solid var(--brand); }
    [data-testid="stExpander"] { border: 1px solid var(--rule); border-radius: 10px; background:#fff; }
    [data-testid="stExpander"] summary { font-weight: 700; }
    [data-testid="stBottomBlockContainer"] { max-width: 1040px; margin: 0 auto; padding-left: 5rem; padding-right: 5rem; padding-bottom: 1.5rem; }
    @media (max-width: 800px) { [data-testid="stBottomBlockContainer"] { padding-left: 1rem; padding-right: 1rem; } }
    [data-testid="stChatInput"] { border: 1px solid #cdd6e4; border-radius: 14px; background:#fff; box-shadow: 0 8px 30px -12px rgba(15,40,100,0.25); }
    [data-testid="stChatInput"] textarea { color: var(--navy) !important; font-family:'Manrope',sans-serif; }
    [data-testid="stChatInput"] textarea::placeholder { color:#7d8ca3 !important; }
    code { background: var(--soft) !important; color: var(--brand-d) !important; }
    textarea:focus-visible, input:focus-visible, button:focus-visible { outline: 3px solid #9db4ff !important; outline-offset: 2px; }
    @media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
</style>
""", unsafe_allow_html=True)

if 'logging_initialized' not in st.session_state:
    setup_logging()
    st.session_state.logging_initialized = True

def get_server_api_key():
    try:
        if hasattr(st, "secrets") and "GROQ_API_KEY" in st.secrets:
            return st.secrets["GROQ_API_KEY"]
    except Exception:
        pass
    return os.getenv("GROQ_API_KEY", "")

# Session State Initialization
if 'visualizations' not in st.session_state:
    st.session_state.visualizations = {}
if 'sql_history' not in st.session_state:
    st.session_state.sql_history = {}
if 'chat_history_data' not in st.session_state:
    st.session_state.chat_history_data = []
if 'db' not in st.session_state:
    demo_db_path = "data/demo.db"
    if os.path.exists(demo_db_path):
        st.session_state.db = init_sqlite_database(demo_db_path)
        st.session_state.current_db = "student_db"
        st.session_state.db_type = "🎓 Student DB"
        st.session_state.source_mode = "🎓 Student DB (Instant Demo)"
    else:
        st.session_state.db = None
        st.session_state.current_db = None
        st.session_state.db_type = None
        st.session_state.source_mode = "🎓 Student DB (Instant Demo)"

if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'pending_voice_prompt' not in st.session_state:
    st.session_state.pending_voice_prompt = None

def reset_chat():
    st.session_state.chat_history = []
    st.session_state.visualizations = {}
    st.session_state.sql_history = {}
    st.rerun()

def process_user_prompt(prompt):
    if not prompt or not prompt.strip():
        return

    if prompt.strip().lower() in ["clear", "reset", "new chat", "cls"]:
        reset_chat()
        return

    server_key = get_server_api_key()
    user_key = st.session_state.get("custom_groq_key", "").strip()
    active_key = user_key or server_key

    if not active_key:
        st.toast("No Groq API key found. Add one under Model and API key in the sidebar.", icon="⚠️")
        return

    if not st.session_state.db:
        st.toast("Pick or connect a database in the sidebar first.", icon="⚠️")
        return

    st.session_state.chat_history.append(HumanMessage(content=prompt))
    
    with st.chat_message("user", avatar=None):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar=None):
        with st.spinner("Writing the SQL and running it..."):
            model_to_use = st.session_state.get("selected_model", "openai/gpt-oss-20b")
            response, query_result, is_visualization_requested, sanitized_query = get_response(
                prompt, 
                st.session_state.db, 
                st.session_state.chat_history,
                st.session_state.current_db or "student_db",
                model_name=model_to_use,
                api_key=active_key
            )
            
            if sanitized_query:
                with st.expander("SQL used for this answer", expanded=True):
                    st.code(sanitized_query, language="sql")
            
            st.markdown(response)

            viz_data = None
            if is_visualization_requested and query_result and isinstance(query_result, list) and len(query_result) > 0:
                try:
                    df = pd.DataFrame(query_result)
                    if len(df.columns) >= 2:
                        if "pie" in prompt.lower():
                            fig = px.pie(df, names=df.columns[0], values=df.columns[1], title="Data Breakdown", template="plotly_white", color_discrete_sequence=["#1f4bd8","#ffb000","#0e1a2b","#7a8aa0"])
                            chart_type = "pie"
                        else:
                            fig = px.bar(df, x=df.columns[0], y=df.columns[1], title="Data Comparison", template="plotly_white", color_discrete_sequence=["#1f4bd8","#ffb000","#0e1a2b","#7a8aa0"])
                            chart_type = "bar"
                        
                        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(255,255,255,0.9)", font=dict(family="Bricolage Grotesque, sans-serif", color="#0e1a2b"))
                        st.plotly_chart(fig, use_container_width=True, key=f"viz_{datetime.now().timestamp()}")
                        viz_data = {
                            "type": chart_type,
                            "columns": df.columns.tolist(),
                            "data": df.to_dict('list')
                        }
                    else:
                        st.info("💡 Single column result; chart omitted.")
                except Exception as e:
                    st.error(f"Visualization error: {str(e)}")

            msg_index = len(st.session_state.chat_history)
            st.session_state.visualizations[msg_index] = viz_data
            st.session_state.sql_history[msg_index] = sanitized_query
            
            history_entry = {
                'timestamp': datetime.now().strftime("%H:%M"),
                'database': st.session_state.current_db,
                'query': prompt,
                'response': response,
                'sql': sanitized_query,
                'visualization': viz_data
            }
            st.session_state.chat_history_data.append(history_entry)

    st.session_state.chat_history.append(AIMessage(content=response))

def render_sidebar():
    st.markdown("### QueryAI")
    st.caption("Ask your database in plain English")
    
    if st.button("New chat", use_container_width=True):
        reset_chat()
    
    st.markdown("---")
    
    # 1. VISIBLE RADIO SELECTION (No dropdown hiding features!)
    st.markdown("##### Data source")
    source_options = [
        "🎓 Student DB (Instant Demo)",
        "👕 Clothing DB (Instant Demo)",
        "📁 Upload CSV / SQLite",
        "🔌 Remote MySQL Server"
    ]
    
    current_index = 0
    if st.session_state.get("source_mode") in source_options:
        current_index = source_options.index(st.session_state["source_mode"])
        
    chosen_source = st.radio(
        "Choose Data Source:",
        source_options,
        index=current_index,
        label_visibility="collapsed",
        format_func=lambda o: re.sub(r"^[^\w]+", "", o)
    )
    
    if chosen_source != st.session_state.get("source_mode"):
        st.session_state.source_mode = chosen_source
        if chosen_source == "🎓 Student DB (Instant Demo)":
            st.session_state.db = init_sqlite_database("data/demo.db")
            st.session_state.current_db = "student_db"
            st.session_state.db_type = "🎓 Student DB"
            reset_chat()
        elif chosen_source == "👕 Clothing DB (Instant Demo)":
            st.session_state.db = init_sqlite_database("data/demo.db")
            st.session_state.current_db = "clothing"
            st.session_state.db_type = "👕 Clothing DB"
            reset_chat()
        elif chosen_source == "📁 Upload CSV / SQLite":
            st.session_state.db_type = "📁 Custom Upload"
        elif chosen_source == "🔌 Remote MySQL Server":
            st.session_state.db_type = "🔌 MySQL"

    # Contextual controls for Upload or MySQL
    if chosen_source == "🎓 Student DB (Instant Demo)":
        st.caption("Includes the tables `students`, `courses` and `marks`.")

    elif chosen_source == "👕 Clothing DB (Instant Demo)":
        st.caption("Includes the tables `t_shirts` and `discounts`.")

    elif chosen_source == "📁 Upload CSV / SQLite":
        st.caption("Upload a CSV or SQLite file to query it.")
        uploaded_file = st.file_uploader("Upload dataset", type=["csv", "db", "sqlite"], label_visibility="collapsed")
        if uploaded_file:
            if uploaded_file.name.endswith(".csv"):
                df = pd.read_csv(uploaded_file)
                st.dataframe(df.head(2), use_container_width=True)
                t_name = uploaded_file.name.rsplit(".", 1)[0]
                if st.button(f"Load `{t_name}` Table", use_container_width=True):
                    st.session_state.db = init_csv_database(df, t_name)
                    st.session_state.current_db = t_name
                    st.session_state.db_type = f"CSV: {t_name}"
                    st.success(f"Connected to `{t_name}`!")
                    reset_chat()
            else:
                with open(f"data/{uploaded_file.name}", "wb") as f:
                    f.write(uploaded_file.getbuffer())
                st.session_state.db = init_sqlite_database(f"data/{uploaded_file.name}")
                st.session_state.current_db = uploaded_file.name
                st.session_state.db_type = f"SQLite: {uploaded_file.name}"
                st.success(f"Connected to `{uploaded_file.name}`!")
                reset_chat()

    elif chosen_source == "🔌 Remote MySQL Server":
        host = st.text_input("Host", value="localhost")
        port = st.text_input("Port", value="3306")
        user = st.text_input("User", value="root")
        pwd = st.text_input("Password", type="password", value="root")
        db_name = st.selectbox("Database", ["student_db", "clothing"])
        if st.button("Connect MySQL", use_container_width=True):
            try:
                st.session_state.db = init_mysql_database(user, pwd, host, port, db_name)
                st.session_state.current_db = db_name
                st.session_state.db_type = f"MySQL: {db_name}"
                st.success(f"Connected to `{db_name}`!")
                reset_chat()
            except Exception as e:
                st.error(f"Connection failed: {e}")

    # Schema inspector
    if st.session_state.db:
        with st.expander("Tables in this database"):
            tables = st.session_state.db.get_usable_table_names()
            st.write("**Tables:**", tables)

    st.markdown("---")
    
    # Recent Chats list
    st.markdown("##### Recent questions")
    history = st.session_state.chat_history_data
    if history:
        for i, item in enumerate(reversed(history[-5:])):
            q_text = item.get('query', 'Query')
            if len(q_text) > 26:
                q_text = q_text[:23] + "..."
            col_a, col_b = st.columns([4, 1])
            with col_a:
                st.caption(q_text)
            with col_b:
                st.caption(f"{item.get('timestamp', '')}")
        
        if st.button("Clear history", use_container_width=True):
            st.session_state.chat_history_data = []
            reset_chat()
    else:
        st.caption("Questions you ask will show up here.")

    # Settings popover for LLM & API key
    st.markdown("<br>", unsafe_allow_html=True)
    with st.popover("Model and API key", use_container_width=True):
        st.markdown("#### Model and API key")
        model_options = ["openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b"]
        st.session_state.selected_model = st.selectbox("Active LLM:", model_options, index=0)
        
        s_key = get_server_api_key()
        if s_key:
            st.success("A server API key is set.")
            st.caption("Your master key is safely stored on the cloud server.")
            st.text_input("Custom API Key (Optional Override)", type="password", placeholder="gsk_...", key="custom_groq_key")
        else:
            st.text_input("Groq API Key", type="password", placeholder="gsk_...", key="custom_groq_key", help="Free key from console.groq.com")

def render_main():
    # Top bar: brand on the left, connection status and tools on the right
    top_col1, top_col2, top_col3, top_col5, top_col4 = st.columns([2.6, 2.8, 1.3, 1.2, 1.5])
    cur_db = re.sub(r"^[^\w]+", "", st.session_state.get("db_type") or "No database")
    cur_model = st.session_state.get("selected_model", "openai/gpt-oss-20b").split("/")[-1]
    with top_col1:
        st.markdown('<div class="topbar"><div class="logo">Q</div>QueryAI</div>', unsafe_allow_html=True)
    with top_col2:
        st.markdown(f'<div class="status-line"><span class="db-badge">{cur_db}</span><span class="model-badge">{cur_model}</span></div>', unsafe_allow_html=True)
    with top_col3:
        with st.popover("Schema"):
            if st.session_state.db:
                st.write("**Active tables:**")
                st.write(st.session_state.db.get_usable_table_names())
            else:
                st.write("No database connected.")
    with top_col5:
        with st.popover("Speak", help="Speak your question"):
            st.markdown("##### Speak your question")
            st.caption("Groq Whisper will transcribe and auto-run:")
            audio_val = st.audio_input("Record audio", label_visibility="collapsed")
            if audio_val:
                s_key = get_server_api_key()
                u_key = st.session_state.get("custom_groq_key", "").strip()
                active_key = u_key or s_key
                if active_key:
                    with st.spinner("Transcribing with Groq Whisper..."):
                        transcription = transcribe_audio(audio_val.read(), active_key)
                        if transcription:
                            st.session_state.pending_voice_prompt = transcription
                            st.rerun()
    with top_col4:
        if st.button("Clear chat", use_container_width=True):
            reset_chat()

    st.markdown("<hr style='margin:8px 0 0; border:none; border-top:1px solid #e3e8f0;'>", unsafe_allow_html=True)

    # Empty State: Dynamic Suggestions Based on Active Data Source!
    if not st.session_state.chat_history:
        current_db_id = st.session_state.get("current_db", "student_db")
        source_mode = st.session_state.get("source_mode", "")
        
        demo = {
            "student_db": ("Which students scored above 90 in Machine Learning?", "<b>SELECT</b> s.name, m.score\n<b>FROM</b> students s\n<b>JOIN</b> marks m <b>ON</b> m.student_id = s.id\n<b>JOIN</b> courses c <b>ON</b> c.id = m.course_id\n<b>WHERE</b> c.name = 'Machine Learning' <b>AND</b> m.score &gt; 90;", [("Ananya R.", "96"), ("Karthik S.", "93"), ("Meera P.", "91")], ("Student", "Score")),
            "clothing": ("Which brand offers the highest discount?", "<b>SELECT</b> t.brand, <b>MAX</b>(d.pct_discount)\n<b>FROM</b> t_shirts t <b>JOIN</b> discounts d\n  <b>ON</b> d.t_shirt_id = t.t_shirt_id\n<b>GROUP BY</b> t.brand <b>ORDER BY</b> 2 <b>DESC</b> <b>LIMIT</b> 1;", [("Nike", "30%")], ("Brand", "Max discount")),
        }.get(current_db_id, ("How many rows are in this table?", "<b>SELECT</b> <b>COUNT</b>(*) <b>FROM</b> your_table;", [("1,240", "")], ("Rows", "")))
        dq, dsql, drows, dcols = demo
        rows_html = "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in drows)
        head_html = f"<th>{dcols[0]}</th><th>{dcols[1]}</th>"
        st.markdown(f"""
        <div class="hero">
            <h1>Get answers from your database without writing SQL.</h1>
            <p>Ask in plain English. QueryAI writes the query, runs it on your data, and returns the result with the SQL so you can check it.</p>
            <div class="pills"><span class="pill">Works with SQLite, CSV and MySQL</span><span class="pill">Charts on request</span><span class="pill">Voice questions</span></div>
            <div class="window">
                <div class="win-bar"><i></i><i></i><i></i><span>Example question</span></div>
                <div class="win-body">
                    <div class="bubble-row"><div class="bubble">{dq}</div></div>
                    <div class="sqlbox">{dsql}</div>
                    <table class="restable"><tr>{head_html}</tr>{rows_html}</table>
                </div>
            </div>
            <div class="section-h">Try a sample question</div>
            <div class="section-s">Pick one to run it on the connected database.</div>
        </div>
        """, unsafe_allow_html=True)

        starters = st.container(key="starters")
        with starters:
            card_c1, card_c2 = st.columns(2)
        
        # 1. STUDENT DB SUGGESTIONS
        if "Student" in source_mode or current_db_id == "student_db":
            with card_c1:
                if st.button("**Students Enrolled in 2021**\n\n*List all students who enrolled in year 2021*", use_container_width=True):
                    process_user_prompt("List all students enrolled in 2021.")
                if st.button("**All Available Courses**\n\n*List all courses offered with their course IDs*", use_container_width=True):
                    process_user_prompt("List all courses with their course IDs.")
            with card_c2:
                if st.button("**Average Marks per Course (Chart)**\n\n*Calculate average student marks per course and plot as bar chart*", use_container_width=True):
                    process_user_prompt("Show average marks for each course as a bar chart.")
                if st.button("**Top Scorers in Machine Learning**\n\n*Find names of students who scored more than 90 in Machine Learning*", use_container_width=True):
                    process_user_prompt("List all students who scored above 90 in Machine Learning.")

        # 2. CLOTHING DB SUGGESTIONS
        elif "Clothing" in source_mode or current_db_id == "clothing":
            with card_c1:
                if st.button("**T-Shirts Stock by Brand (Chart)**\n\n*Show total stock quantity per brand as a bar chart*", use_container_width=True):
                    process_user_prompt("Show total stock of t-shirts by brand as a bar chart.")
                if st.button("**Available Colors**\n\n*List all unique colors of t-shirts currently in stock*", use_container_width=True):
                    process_user_prompt("List all available colors of t-shirts.")
            with card_c2:
                if st.button("**Highest Brand Discount**\n\n*Find which clothing brand offers the highest maximum discount*", use_container_width=True):
                    process_user_prompt("Which brand offers the highest discount?")
                if st.button("**Discounted Revenue Potential**\n\n*Calculate total revenue if all stock is sold at discounted price*", use_container_width=True):
                    process_user_prompt("What is the total revenue if all stock of each t-shirt is sold at discounted price?")

        # 3. CSV / SQLITE UPLOADED DATASET SUGGESTIONS
        elif "Upload" in source_mode or "CSV" in str(st.session_state.get("db_type")):
            table_name = st.session_state.get("current_db", "dataset")
            with card_c1:
                if st.button(f"**Preview `{table_name}`**\n\n*Display the first 5 records from this uploaded table*", use_container_width=True):
                    process_user_prompt(f"Show the first 5 rows from {table_name}.")
                if st.button(f"**Total Records Count**\n\n*Count the total number of rows in this dataset*", use_container_width=True):
                    process_user_prompt(f"How many total records are in {table_name}?")
            with card_c2:
                if st.button(f"**Column Breakdown (Chart)**\n\n*Show count of records grouped by first categorical column as a bar chart*", use_container_width=True):
                    process_user_prompt(f"Show the distribution of records in {table_name} as a bar chart.")
                if st.button(f"**Summary Overview**\n\n*Provide descriptive summary of numeric columns*", use_container_width=True):
                    process_user_prompt(f"Summarize the key columns in {table_name}.")

        # 4. REMOTE MYSQL SUGGESTIONS
        else:
            with card_c1:
                if st.button("**List Database Tables**\n\n*Show all available tables in this remote MySQL database*", use_container_width=True):
                    process_user_prompt("SHOW TABLES;")
            with card_c2:
                if st.button("**Inspect Table Row Counts**\n\n*Count total records in the primary table*", use_container_width=True):
                    process_user_prompt("Count the total records in each table.")
    
        st.markdown("""
        <div class="section-h">Built for checking, not guessing</div>
        <div class="section-s">Every answer shows the query behind it.</div>
        <div class="features">
            <div class="feat"><div class="ic">1</div><h4>Ask in plain English</h4><p>Describe what you want to know. No table names or joins required.</p></div>
            <div class="feat"><div class="ic">2</div><h4>See the SQL</h4><p>The generated query is shown with every answer so you can review it before you rely on it.</p></div>
            <div class="feat"><div class="ic">3</div><h4>Chart the result</h4><p>Add "as a bar chart" or "as a pie chart" to your question to get a chart.</p></div>
        </div>
        """, unsafe_allow_html=True)

    else:
        # Render Chat Stream
        for i, message in enumerate(st.session_state.chat_history):
            if isinstance(message, AIMessage):
                with st.chat_message("assistant", avatar=None):
                    sql = st.session_state.sql_history.get(i)
                    if sql:
                        with st.expander("SQL used for this answer", expanded=True):
                            st.code(sql, language="sql")
                    
                    st.markdown(message.content)
                    
                    viz_data = st.session_state.visualizations.get(i)
                    if viz_data:
                        try:
                            df = pd.DataFrame(viz_data['data'])
                            if viz_data['type'] == "pie":
                                fig = px.pie(df, names=df.columns[0], values=df.columns[1], template="plotly_white", color_discrete_sequence=["#1f4bd8","#ffb000","#0e1a2b","#7a8aa0"])
                            else:
                                fig = px.bar(df, x=df.columns[0], y=df.columns[1], template="plotly_white", color_discrete_sequence=["#1f4bd8","#ffb000","#0e1a2b","#7a8aa0"])
                            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(255,255,255,0.9)", font=dict(family="Bricolage Grotesque, sans-serif", color="#0e1a2b"))
                            st.plotly_chart(fig, use_container_width=True, key=f"chat_viz_{i}")
                        except Exception as e:
                            st.error(f"Visualization error: {str(e)}")
                            
            elif isinstance(message, HumanMessage):
                with st.chat_message("user", avatar=None):
                    st.markdown(message.content)

    # Chat input sits at the root so Streamlit pins it to the bottom of the page, full width.
    prompt = st.chat_input("Ask a question, e.g. show average marks per course as a bar chart")

    # If voice was recorded, process immediately
    if st.session_state.pending_voice_prompt:
        voice_query = st.session_state.pending_voice_prompt
        st.session_state.pending_voice_prompt = None
        process_user_prompt(voice_query)
    elif prompt:
        process_user_prompt(prompt)

def main():
    with st.sidebar:
        render_sidebar()
    render_main()

if __name__ == "__main__":
    main()
