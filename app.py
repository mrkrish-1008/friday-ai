import streamlit as st
from groq import Groq
from google import genai
from duckduckgo_search import DDGS
import edge_tts
import asyncio
import json
import re
import requests

st.set_page_config(
    page_title="F.R.I.D.A.Y. OS | Universal AI",
    page_icon="💠",
    layout="centered",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    @import url('https://googleapis.com');

    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    .stApp {
        background: radial-gradient(circle at 50% 0%, #0c2d48 0%, #050a14 55%, #020408 100%);
        color: #e0f2fe;
        font-family: 'Plus Jakarta Sans', sans-serif;
    }

    .hud-header {
        background: linear-gradient(135deg, rgba(6, 182, 212, 0.18) 0%, rgba(15, 23, 42, 0.9) 100%);
        border: 1px solid rgba(34, 211, 238, 0.5);
        border-radius: 20px;
        padding: 20px 16px;
        text-align: center;
        margin-bottom: 16px;
        box-shadow: 0 0 28px rgba(6, 182, 212, 0.25);
    }
    .hud-title {
        font-family: 'Orbitron', sans-serif;
        font-size: 1.9rem;
        font-weight: 800;
        letter-spacing: 3px;
        color: #22d3ee;
        text-shadow: 0 0 14px rgba(34, 211, 238, 0.65);
        margin: 0;
    }
    .hud-sub {
        color: #94a3b8;
        font-size: 0.85rem;
        letter-spacing: 1px;
        margin-top: 5px;
    }

    .device-card {
        background: rgba(15, 23, 42, 0.85);
        border: 1px solid rgba(56, 189, 248, 0.25);
        border-radius: 12px;
        padding: 10px 8px;
        text-align: center;
        margin-bottom: 8px;
    }
    .device-on {
        border-color: #22d3ee;
        box-shadow: 0 0 14px rgba(34, 211, 238, 0.3);
    }
    .dev-name {
        font-size: 0.8rem;
        font-weight: 600;
        color: #cbd5e1;
    }
    .dev-status-on {
        font-size: 0.75rem;
        font-weight: 700;
        color: #22d3ee;
        margin-top: 3px;
    }
    .dev-status-off {
        font-size: 0.75rem;
        font-weight: 600;
        color: #64748b;
        margin-top: 3px;
    }
</style>
""", unsafe_allow_html=True)

groq_client = Groq(api_key=st.secrets["GROQ_API_KEY"])
gemini_client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

if "devices" not in st.session_state:
    st.session_state.devices = {
        "Living Room Lights": False,
        "Bedroom AC": False,
        "Ceiling Fan": False,
        "Main Door Lock": True,
        "Smart TV": False,
        "Desk Setup": False
    }

if "tasks" not in st.session_state:
    st.session_state.tasks = []

if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "All systems online, Boss. Ask me anything, give me a task, or command any house device."}
    ]

async def generate_female_voice(text, voice_choice):
    clean_text = re.sub(r"[*#`_]", "", text)[:380]
    communicate = edge_tts.Communicate(clean_text, voice_choice)
    audio_bytes = b""
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_bytes += chunk["data"]
    return audio_bytes

def search_live_web(query):
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=3))
            if results:
                return "\n".join([f"- {r['title']}: {r['body']}" for r in results])
    except Exception:
        pass
    return ""

def trigger_real_hardware(device_name, new_state):
    webhook_base = st.secrets.get("SMART_HOME_WEBHOOK", "")
    if webhook_base:
        try:
            slug = f"{device_name.lower().replace(' ', '_')}_{'on' if new_state else 'off'}"
            requests.post(f"{webhook_base}/{slug}", timeout=3)
        except Exception:
            pass

st.markdown("""
<div class="hud-header">
    <div class="hud-title">💠 F.R.I.D.A.Y. OS</div>
    <div class="hud-sub">UNIVERSAL AI ASSISTANT • LIVE WEB • SMART HOME • TASKS</div>
</div>
""", unsafe_allow_html=True)

col_panel1, col_panel2 = st.columns(2)

with col_panel1:
    with st.expander("🏠 House Devices", expanded=True):
        d_cols = st.columns(2)
        for idx, (dev, is_on) in enumerate(st.session_state.devices.items()):
            with d_cols[idx % 2]:
                c_cls = "device-card device-on" if is_on else "device-card"
                s_html = '<div class="dev-status-on">● ON</div>' if is_on else '<div class="dev-status-off">○ OFF</div>'
                st.markdown(f'<div class="{c_cls}"><div class="dev-name">{dev}</div>{s_html}</div>', unsafe_allow_html=True)

with col_panel2:
    with st.expander(f"📋 Active Tasks ({len(st.session_state.tasks)})", expanded=True):
        if st.session_state.tasks:
            for t in st.session_state.tasks:
                st.write(f"✅ {t}")
            if st.button("Clear Tasks", use_container_width=True):
                st.session_state.tasks = []
                st.rerun()
        else:
            st.caption("No tasks yet. Tell F.R.I.D.A.Y. to add a task or reminder!")

c1, c2, c3 = st.columns([1.2, 1.3, 0.8])
voice_enabled = c1.toggle("🔊 Female Voice", value=True)
voice_accent = c2.selectbox(
    "Voice",
    ["en-GB-SoniaNeural", "en-IN-NeerjaNeural", "en-US-AriaNeural"],
    format_func=lambda x: {"en-GB-SoniaNeural": "🇬🇧 British (Friday)", "en-IN-NeerjaNeural": "🇮🇳 Indian Female", "en-US-AriaNeural": "🇺🇸 US Female"}[x],
    label_visibility="collapsed"
)
if c3.button("🗑️ Reset", use_container_width=True):
    st.session_state.messages = [{"role": "assistant", "content": "Memory cleared. Ready for your next order, Boss."}]
    st.rerun()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

audio_clip = st.audio_input("🎙️ Speak Order")
text_cmd = st.chat_input("Ask anything, add a task, or control devices...")
user_order = None

if audio_clip is not None:
    raw_audio = audio_clip.getvalue()
    if st.session_state.get("last_clip") != raw_audio:
        st.session_state.last_clip = raw_audio
        with st.spinner("Decoding voice..."):
            try:
                transcript = groq_client.audio.transcriptions.create(
                    file=("order.wav", raw_audio),
                    model="whisper-large-v3-turbo"
                )
                user_order = transcript.text
            except Exception as e:
                st.error(f"Mic error: {e}")

if text_cmd:
    user_order = text_cmd

def execute_universal_order(order_text):
    web_context = ""
    live_keywords = ["weather", "news", "today", "price", "score", "latest", "current", "live", "who won", "search"]
    if any(k in order_text.lower() for k in live_keywords):
        web_results = search_live_web(order_text)
        if web_results:
            web_context = f"\nLive Web Search Results:\n{web_results}\n"

    devices_list = list(st.session_state.devices.keys())
    history_str = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in st.session_state.messages[-6:]])

    system_prompt = f"""
You are F.R.I.D.A.Y., an advanced, loyal, all-purpose female personal AI assistant (like Tony Stark's AI).
You can do ANYTHING the user asks: answer general knowledge/coding/math/life questions, write emails/messages, search live info, manage tasks, AND control smart home devices.
Address the user respectfully as Boss. Keep answers helpful, sharp, and concise (unless they ask for detailed code or writing).

Current House Devices: {json.dumps(st.session_state.devices)}
Current Task List: {json.dumps(st.session_state.tasks)}
{web_context}

SPECIAL COMMAND MARKERS (Include ONLY at the very end if triggered):
1. If user orders to turn ON/OFF/LOCK/UNLOCK any of {devices_list} (or "all devices"), append:
===ACTIONS==={{"Device Name": true}}===ENDACTIONS===
2. If user asks to add a task, reminder, or to-do item, append:
===TASK===Task description here===ENDTASK===

Recent Conversation:
{history_str}

User's New Order: {order_text}
"""

    try:
        all_models = [m.id for m in groq_client.models.list().data]
        chat_models = [m for m in all_models if not any(b in m.lower() for b in ["whisper", "guard", "tts", "embed", "vision"])]
        for gm in chat_models:
            try:
                res = groq_client.chat.completions.create(messages=[{"role": "user", "content": system_prompt}], model=gm)
                return res.choices[0].message.content
            except Exception:
                continue
    except Exception:
        pass

    for gem in ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-2.5-flash"]:
        try:
            res = gemini_client.models.generate_content(model=gem, contents=system_prompt)
            return res.text
        except Exception:
            continue

    return "My servers are briefly congested, Boss. Please repeat your order in a moment."

if user_order:
    st.session_state.messages.append({"role": "user", "content": user_order})
    with st.chat_message("user"):
        st.markdown(user_order)

    with st.chat_message("assistant"):
        with st.spinner("Processing order..."):
            raw_reply = execute_universal_order(user_order)
            needs_rerun = False

            action_match = re.search(r"===ACTIONS===(.*?)===ENDACTIONS===", raw_reply, re.DOTALL)
            if action_match:
                try:
                    updates = json.loads(action_match.group(1))
                    for dev_name, state in updates.items():
                        if dev_name in st.session_state.devices:
                            st.session_state.devices[dev_name] = bool(state)
                            trigger_real_hardware(dev_name, bool(state))
                            needs_rerun = True
                except Exception:
                    pass

            task_match = re.search(r"===TASK===(.*?)===ENDTASK===", raw_reply, re.DOTALL)
            if task_match:
                new_task = task_match.group(1).strip()
