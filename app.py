import streamlit as st
from groq import Groq
from google import genai
import edge_tts
import asyncio
import io
import json
import re
import requests

# 1. Page Configuration (Works on Mobile & Laptop)
st.set_page_config(
    page_title="F.R.I.D.A.Y. | Smart Home AI OS",
    page_icon="💠",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# 2. Futuristic Holographic HUD CSS Design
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
        background: linear-gradient(135deg, rgba(6, 182, 212, 0.14) 0%, rgba(15, 23, 42, 0.85) 100%);
        border: 1px solid rgba(34, 211, 238, 0.45);
        border-radius: 20px;
        padding: 22px 18px;
        text-align: center;
        margin-bottom: 18px;
        box-shadow: 0 0 28px rgba(6, 182, 212, 0.22);
    }
    .hud-title {
        font-family: 'Orbitron', sans-serif;
        font-size: 2rem;
        font-weight: 900;
        letter-spacing: 3px;
        color: #22d3ee;
        text-shadow: 0 0 14px rgba(34, 211, 238, 0.65);
        margin: 0;
    }
    .hud-sub {
        color: #94a3b8;
        font-size: 0.9rem;
        letter-spacing: 1px;
        margin-top: 6px;
    }

    .device-card {
        background: rgba(15, 23, 42, 0.8);
        border: 1px solid rgba(56, 189, 248, 0.25);
        border-radius: 14px;
        padding: 12px 10px;
        text-align: center;
        margin-bottom: 8px;
    }
    .device-on {
        border-color: #22d3ee;
        box-shadow: 0 0 15px rgba(34, 211, 238, 0.25);
    }
    .dev-name {
        font-size: 0.82rem;
        font-weight: 600;
        color: #cbd5e1;
    }
    .dev-status-on {
        font-size: 0.78rem;
        font-weight: 700;
        color: #22d3ee;
        margin-top: 3px;
    }
    .dev-status-off {
        font-size: 0.78rem;
        font-weight: 600;
        color: #64748b;
        margin-top: 3px;
    }
</style>
""", unsafe_allow_html=True)

# 3. Initialize AI Clients & Smart Home State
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

if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "All home systems online. How may I assist you today, Boss?"}
    ]

# 4. Natural Neural Female Voice Generator
async def generate_female_voice(text, voice_choice):
    clean_text = re.sub(r"[*#`_]", "", text)[:350]
    communicate = edge_tts.Communicate(clean_text, voice_choice)
    audio_bytes = b""
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_bytes += chunk["data"]
    return audio_bytes

# 5. Smart Home Webhook Trigger (Connects to IFTTT / Home Assistant)
def trigger_real_hardware(device_name, new_state):
    """Triggers a real smart plug/bulb webhook if configured in Streamlit Secrets."""
    webhook_base = st.secrets.get("SMART_HOME_WEBHOOK", "")
    if webhook_base:
        try:
            event_slug = f"{device_name.lower().replace(' ', '_')}_{'on' if new_state else 'off'}"
            requests.post(f"{webhook_base}/{event_slug}", timeout=3)
        except Exception:
            pass

# 6. HUD Header & Live Smart Home Device Grid
st.markdown("""
<div class="hud-header">
    <div class="hud-title">💠 F.R.I.D.A.Y. OS</div>
    <div class="hud-sub">NEURAL VOICE ASSISTANT & SMART HOME COMMAND CENTER</div>
</div>
""", unsafe_allow_html=True)

with st.expander("🏠 Live House Devices Status (Tap to View / Toggle)", expanded=True):
    d_cols = st.columns(3)
    device_names = list(st.session_state.devices.keys())
    for idx, dev in enumerate(device_names):
        is_on = st.session_state.devices[dev]
        with d_cols[idx % 3]:
            card_class = "device-card device-on" if is_on else "device-card"
            status_html = '<div class="dev-status-on">● ONLINE</div>' if is_on else '<div class="dev-status-off">○ STANDBY</div>'
            st.markdown(f'<div class="{card_class}"><div class="dev-name">{dev}</div>{status_html}</div>', unsafe_allow_html=True)

# 7. Mobile-Friendly Top Controls
c1, c2, c3 = st.columns([1.2, 1.3, 0.8])
voice_enabled = c1.toggle("🔊 Female Voice", value=True)
voice_accent = c2.selectbox(
    "Voice Style",
    ["en-GB-SoniaNeural", "en-IN-NeerjaNeural", "en-US-AriaNeural"],
    format_func=lambda x: {"en-GB-SoniaNeural": "🇬🇧 British (Friday)", "en-IN-NeerjaNeural": "🇮🇳 Indian Female", "en-US-AriaNeural": "🇺🇸 US Female"}[x],
    label_visibility="collapsed"
)
if c3.button("🗑️ Reset", use_container_width=True):
    st.session_state.messages = [{"role": "assistant", "content": "Memory cleared. Ready for your orders."}]
    st.rerun()

# 8. Display Chat History
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 9. Voice Microphone + Text Command Input
audio_clip = st.audio_input("🎙️ Give Voice Order")
text_cmd = st.chat_input("Order F.R.I.D.A.Y. (e.g., 'Turn on Bedroom AC and Desk Setup')...")
user_order = None

if audio_clip is not None:
    raw_audio = audio_clip.getvalue()
    if st.session_state.get("last_clip") != raw_audio:
        st.session_state.last_clip = raw_audio
        with st.spinner("Decoding voice command..."):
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

# 10. AI Brain + Smart Device Execution Engine
def process_order(order_text):
    devices_list = list(st.session_state.devices.keys())
    system_instruction = f"""
You are F.R.I.D.A.Y., an intelligent, loyal female AI home assistant (like Tony Stark's AI).
Current house devices: {json.dumps(st.session_state.devices)}

If the user orders you to turn ON/OFF/LOCK/UNLOCK any of these exact devices {devices_list} (or "all devices"), output a JSON block at the VERY END of your reply in this exact format:
<ACTIONS>{{"Device Name": true}}</ACTIONS>
(Use true for ON/LOCKED, false for OFF/UNLOCKED).

Keep your spoken reply crisp, polite, and futuristic (2–3 sentences max). Address the user as Boss.
"""
    prompt = f"{system_instruction}\n\nUser Order: {order_text}"

    # Try active Groq models first -> Gemini fallback
    try:
        all_models = [m.id for m in groq_client.models.list().data]
        chat_models = [m for m in all_models if not any(b in m.lower() for b in ["whisper", "guard", "tts", "embed", "vision"])]
        for gm in chat_models:
            try:
                res = groq_client.chat.completions.create(messages=[{"role": "user", "content": prompt}], model=gm)
                return res.choices[0].message.content
            except Exception:
                continue
    except Exception:
        pass

    for gem in ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-2.5-flash"]:
        try:
            res = gemini_client.models.generate_content(model=gem, contents=prompt)
            return res.text
        except Exception:
            continue

    return "I am experiencing a temporary network delay, Boss. Please repeat your order."

if user_order:
    st.session_state.messages.append({"role": "user", "content": user_order})
    with st.chat_message("user"):
        st.markdown(user_order)

    with st.chat_message("assistant"):
        with st.spinner("Executing order..."):
            raw_reply = process_order(user_order)

            # Parse & Execute Any Smart Home Device Actions
            action_match = re.search(r"<ACTIONS>(.*?)</ACTIONS>", raw_reply, re.DOTALL)
            clean_reply = re.sub(r"<ACTIONS>.*?</ACTIONS>", "", raw_reply, flags=re.DOTALL).strip()

            if action_match:
                try:
                    updates = json.loads(action_match.group(1))
                    for dev_name, state in updates.items():
                        if dev_name in st.session_state.devices:
                            st.session_state.devices[dev_name] = bool(state)
                            trigger_real_hardware(dev_name, bool(state))
                except Exception:
                    pass

            st.markdown(clean_reply)
            st.session_state.messages.append({"role": "assistant", "content": clean_reply})

            # Generate & Autoplay Neural Female Voice
            if voice_enabled:
                try:
                    mp3_bytes = asyncio.run(generate_female_voice(clean_reply, voice_accent))
                    if mp3_bytes:
                        st.audio(mp3_bytes, format="audio/mp3", autoplay=True)
                except Exception:
                    pass

            # Refresh HUD device cards if a device state changed
            if action_match:
                st.rerun()
