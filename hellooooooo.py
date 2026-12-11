"""
Pune Bus Timetable + Reminder (Hackathon starter)
Run:  pip install streamlit
      streamlit run app.py

NOTE: Bus timings below are SAMPLE data, not real PMPML data.
"""

import io
import math
import struct
import time
import wave
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import streamlit as st

IST = ZoneInfo("Asia/Kolkata")

st.set_page_config(page_title="Pune Bus Reminder", page_icon="🚌")

# ---------------------------------------------------------------
# 1. SAMPLE DATA  (route -> stop -> list of arrival times)
# ---------------------------------------------------------------
DEFAULT_ROUTES = {
    "Route 1: Swargate to Hinjewadi": {
        "Swargate": ["06:00", "06:30", "07:00", "07:30", "08:00", "08:30", "09:00", "12:00", "17:00", "18:00", "21:00"],
        "Shivajinagar": ["06:20", "06:50", "07:20", "07:50", "08:20", "08:50", "09:20", "12:20", "17:20", "18:20", "21:20"],
        "Aundh": ["06:40", "07:10", "07:40", "08:10", "08:40", "09:10", "09:40", "12:40", "17:40", "18:40", "21:40"],
        "Hinjewadi": ["07:05", "07:35", "08:05", "08:35", "09:05", "09:35", "10:05", "13:05", "18:05", "19:05", "22:05"],
    },
    "Route 2: Katraj to Pune Station": {
        "Katraj": ["06:15", "07:00", "07:45", "08:30", "09:15", "13:00", "17:30", "19:00"],
        "Swargate": ["06:35", "07:20", "08:05", "08:50", "09:35", "13:20", "17:50", "19:20"],
        "Pune Station": ["07:00", "07:45", "08:30", "09:15", "10:00", "13:45", "18:15", "19:45"],
    },
    "Route 3: Kothrud to Viman Nagar": {
        "Kothrud": ["07:00", "07:40", "08:20", "09:00", "12:30", "17:00", "18:30"],
        "Deccan": ["07:15", "07:55", "08:35", "09:15", "12:45", "17:15", "18:45"],
        "Viman Nagar": ["07:50", "08:30", "09:10", "09:50", "13:20", "17:50", "19:20"],
    },
}

# Keep data in session so edits survive reruns
if "routes" not in st.session_state:
    st.session_state.routes = {r: {s: list(t) for s, t in stops.items()} for r, stops in DEFAULT_ROUTES.items()}
routes = st.session_state.routes


# ---------------------------------------------------------------
# 2. HELPERS
# ---------------------------------------------------------------
def now_ist():
    return datetime.now(IST)


def to_datetime(hhmm: str) -> datetime:
    """Turn '08:30' into today's datetime in IST."""
    h, m = map(int, hhmm.split(":"))
    return now_ist().replace(hour=h, minute=m, second=0, microsecond=0)


def upcoming_buses(times, count=3):
    """Return the next `count` buses (as datetimes) that are still ahead."""
    now = now_ist()
    future = sorted(to_datetime(t) for t in times if to_datetime(t) > now)
    return future[:count]


def make_beep(seconds=3, freq=880, rate=22050) -> bytes:
    """Generate a beep-beep WAV in memory (no sound file needed)."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        frames = bytearray()
        for i in range(int(seconds * rate)):
            on = (i // (rate // 4)) % 2 == 0  # 0.25s on / 0.25s off
            v = int(14000 * math.sin(2 * math.pi * freq * i / rate)) if on else 0
            frames += struct.pack("<h", v)
        w.writeframes(bytes(frames))
    return buf.getvalue()


def fmt_delta(td: timedelta) -> str:
    total = max(int(td.total_seconds()), 0)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def run_countdown(target: datetime, label: str):
    """Show a live countdown, then ring the alarm."""
    box = st.empty()
    while True:
        left = target - now_ist()
        if left.total_seconds() <= 0:
            break
        box.metric(label, fmt_delta(left))
        time.sleep(1)
    box.success(f"⏰ Time's up! {label}")
    st.audio(make_beep(), format="audio/wav", autoplay=True)
    st.balloons()


# ---------------------------------------------------------------
# 3. UI
# ---------------------------------------------------------------
st.title("🚌 Pune Bus Timetable & Reminder")
st.caption("Sample timings for demo purposes. Not live PMPML data.")
st.write(f"Current time (IST): **{now_ist().strftime('%I:%M:%S %p')}**")

tab_find, tab_edit = st.tabs(["🔎 Find my bus", "✏️ Edit routes & stops"])

# ---------------- TAB 1: FIND BUS + REMINDER ------------------
with tab_find:
    route = st.selectbox("Choose route", list(routes))
    stop = st.selectbox("Choose your stop", list(routes[route]))

    buses = upcoming_buses(routes[route][stop])

    if not buses:
        st.warning("No more buses today for this stop.")
    else:
        st.subheader("Upcoming buses")
        for b in buses:
            st.write(f"🕒 **{b.strftime('%I:%M %p')}** (in {fmt_delta(b - now_ist())})")

        st.divider()
        st.subheader("⏰ Set a reminder")
        chosen = st.selectbox(
            "Which bus?",
            buses,
            format_func=lambda d: d.strftime("%I:%M %p"),
        )
        minutes_before = st.slider("Remind me this many minutes before", 1, 30, 5)
        alert_time = chosen - timedelta(minutes=minutes_before)

        if alert_time <= now_ist():
            st.info("That reminder time has already passed. Pick a later bus or fewer minutes.")
        elif st.button("Start reminder"):
            st.write(f"Alarm will ring at **{alert_time.strftime('%I:%M:%S %p')}**. Keep this tab open.")
            run_countdown(alert_time, f"Bus at {chosen.strftime('%I:%M %p')} arrives in {minutes_before} min")

    st.divider()
    if st.button("🔔 Test alarm sound (10 sec)"):
        run_countdown(now_ist() + timedelta(seconds=10), "Test alarm")

# ---------------- TAB 2: CHANGE ROUTES / STOPS ----------------
with tab_edit:
    st.subheader("Add a new route")
    new_route = st.text_input("Route name", placeholder="Route 4: Hadapsar to Pimpri")
    if st.button("Add route"):
        if new_route and new_route not in routes:
            routes[new_route] = {}
            st.success("Route added.")
            st.rerun()
        else:
            st.error("Enter a new, unique route name.")

    st.divider()
    st.subheader("Add or change a stop")
    edit_route = st.selectbox("Route to edit", list(routes), key="edit_route")
    stop_name = st.text_input("Stop name", placeholder="e.g. Aundh")
    times_text = st.text_input("Arrival times (comma separated, 24h)", placeholder="08:00, 08:30, 09:00")

    if st.button("Save stop"):
        try:
            times = [t.strip() for t in times_text.split(",") if t.strip()]
            for t in times:
                datetime.strptime(t, "%H:%M")  # validate format
            if not stop_name or not times:
                raise ValueError("Fill in both fields.")
            routes[edit_route][stop_name] = sorted(times)
            st.success(f"Saved '{stop_name}' on {edit_route}.")
            st.rerun()
        except ValueError:
            st.error("Use times like 08:30, 09:15 (24-hour HH:MM).")

    st.divider()
    st.subheader("Remove a stop")
    if routes[edit_route]:
        rm_stop = st.selectbox("Stop to remove", list(routes[edit_route]), key="rm_stop")
        if st.button("Remove stop"):
            routes[edit_route].pop(rm_stop)
            st.rerun()
    else:
        st.write("This route has no stops yet.")

    if st.button("↩️ Reset everything to sample data"):
        del st.session_state["routes"]
        st.rerun()
