from typing import Any
import json
from datetime import date, datetime, time, timedelta, timezone

# pyrefly: ignore[missing-import]
import streamlit as st



tzoff: int | None = st.context.timezone_offset   # offset in minutes
tz_obj = timezone(-timedelta(minutes=tzoff))

def nowLocal() -> datetime:
    # UTC now → shift by user offset
    return datetime.now(timezone.utc).astimezone(tz_obj)


default_periods: list[tuple[str, time, int]] = [
    ("Period 1", time(17, 10, 0), 1),
    ("Period 2", time(21, 43, 0), 1),
    ("Period 3", time(21, 45, 0), 1),
    ("Period 4", time(21, 47, 0), 1),
    ("Period 5", time(21, 49, 0), 1),
]

PRESETS: dict[str, list[tuple[str, time, int]]] = {
    # ───── DAILY BELL SCHEDULE ─────
    "A-Lunch • Daily": [
        ("1st/5th Period", time(8, 50), 94),
        ("2nd/6th Period", time(10, 33), 94),
        ("A Lunch",        time(12, 16), 30),
        ("3rd/7th Period", time(12, 51), 96),
        ("4th/8th Period", time(14, 36), 94),
    ],
    "B-Lunch • Daily": [
        ("1st/5th Period", time(8, 50), 94),
        ("2nd/6th Period", time(10, 33), 94),
        ("3rd/7th Period", time(12, 16), 47),
        ("B Lunch",        time(13, 7), 30), 
        ("3rd/7th Period", time(13, 41), 46),
        ("4th/8th Period", time(14, 36), 94),
    ],
    "C-Lunch • Daily": [
        ("1st/5th Period", time(8, 50), 94),
        ("2nd/6th Period", time(10, 33), 94),
        ("3rd/7th Period", time(12, 16), 96),
        ("C Lunch",        time(13, 57), 30),
        ("4th/8th Period", time(14, 36), 94),
    ],

    # ───── FLEX TIME BELL SCHEDULE ─────
    "A-Lunch • Flex Time": [
        ("1st/5th Period", time(8, 50), 80),
        ("2nd/6th Period", time(10, 19), 80),
        ("Flex Time",      time(11, 39), 53),
        ("A Lunch",        time(12, 41), 30),
        ("3rd/7th Period", time(13, 16), 85), 
        ("4th/8th Period", time(14, 50), 80), 
    ],
    "B-Lunch • Flex Time": [
        ("1st/5th Period", time(8, 50), 80),
        ("2nd/6th Period", time(10, 19), 80),
        ("Flex Time",      time(11, 39), 53),
        ("3rd/7th Period", time(12, 41), 40),
        ("B Lunch",        time(13, 26), 30),  
        ("3rd/7th Period", time(14, 1), 40),   
        ("4th/8th Period", time(14, 50), 80),  
    ],
    "C-Lunch • Flex Time": [
        ("1st/5th Period", time(8, 50), 80),
        ("2nd/6th Period", time(10, 19), 80),
        ("Flex Time",      time(11, 39), 53),
        ("3rd/7th Period", time(12, 41), 85),
        ("C Lunch",        time(14, 11), 30), 
        ("4th/8th Period", time(14, 50), 80), 
    ],
}

def PrdToJson(periods: list[tuple[str, time, int]]) -> str:
    return json.dumps(
        [[lbl, t.strftime("%H:%M"), dur] for lbl, t, dur in periods],
        separators=(",", ":"),
    )

def JsonToPrd(s: str) -> list[tuple[str, time, int]]:
    data = json.loads(s)
    return [(lbl, time.fromisoformat(t), int(dur)) for lbl, t, dur in data]

if "lastUsed" not in st.session_state:
    st.session_state.lastUsed = ""
if "screen" not in st.session_state:
    st.session_state.screen = "Countdown"
if "savedSchedules" not in st.session_state:
    st.session_state.savedSchedules = {}


    if "builderPeriods" not in st.session_state:
        st.session_state.builderPeriods = PRESETS["A-Lunch • Daily"][:]
        st.session_state.savedSchedules = {}
        st.session_state.lastUsed = ""

    st.session_state.periods = list(st.session_state.builderPeriods)


def handleUpload():
    f = st.session_state.get("schedule_file")
    if f is None:
        return
    try:
        loaded = JsonToPrd(f.read().decode())
        st.session_state.periods = loaded
        st.session_state.builderPeriods = loaded[:]

        st.session_state.upload_msg = ("success", f"Loaded {len(loaded)} periods")
    except Exception as e:
        st.session_state.upload_msg = ("error", f"Invalid .sst: {e}")

def buildSchedule(periods: list[tuple[str, time, int]]) -> list[tuple[str, datetime, datetime]]:
    schedule: list[tuple[str, datetime, datetime]] = []
    base_date = nowLocal().date()

    for i, (label, start, length) in enumerate(periods):
        start_dt = datetime.combine(base_date, start, tzinfo=tz_obj)
        end_dt = start_dt + timedelta(minutes=length)
        schedule.append((label, start_dt, end_dt))

        if i + 1 < len(periods):
            next_start_naive = periods[i + 1][1]
            next_start_dt = datetime.combine(base_date, next_start_naive, tzinfo=tz_obj)
            if end_dt < next_start_dt:
                schedule.append(("Break", end_dt, next_start_dt))

    return schedule

def saveToCountdown():
    st.session_state.periods = list(st.session_state.builderPeriods)

    st.session_state.screen = "Countdown"



if st.session_state.screen == "Countdown" or st.session_state.screen == "Schedule Maker":
    with st.sidebar:

        presetChoice = st.selectbox("Load Preset", ["—"] + list(PRESETS.keys()), key="preset_choice")
        if st.button("Load Preset", key="load_preset") and presetChoice != "—":
            try:
                st.session_state.builderPeriods = PRESETS[presetChoice][:]
                st.session_state.periods = list(st.session_state.builderPeriods)

                st.toast(f"Loaded {presetChoice}")
                st.rerun()
            except Exception as e:
                st.error(f"Error: {e}")

if st.session_state.screen == "Countdown":
    st.title("School Schedule Tracker")

    @st.fragment(run_every="1s")
    def showTime():
        nowDt = nowLocal().replace(microsecond=0)
        schedule = buildSchedule(st.session_state.periods)

        # ── COMPUTE ──
        active_block = None
        for label, start_dt, end_dt in schedule:
            if start_dt <= nowDt < end_dt:
                active_block = (label, start_dt, end_dt)
                break

        if active_block:
            label, start_dt, end_dt = active_block
            total_sec = (end_dt - start_dt).total_seconds()
            elapsed_sec = (nowDt - start_dt).total_seconds()
            progress = max(0.0, min(1.0, elapsed_sec / total_sec)) if total_sec > 0 else 1.0
            rem_sec = int((end_dt - nowDt).total_seconds())
            status = "in_progress"
            current_label = label
        elif schedule and nowDt < schedule[0][1]:
            first_label, first_start_dt, _ = schedule[0]
            progress = 0.0
            rem_sec = int((first_start_dt - nowDt).total_seconds())
            status = "waiting"
            current_label = first_label
        else:
            progress = 1.0
            rem_sec = 0
            status = "ended"
            current_label = None

        h, m, s = rem_sec // 3600, (rem_sec % 3600) // 60, rem_sec % 60

        # ── RENDER (in visual order) ──
        bar = st.progress(progress, text=f"{int(progress*100)}%")

        if status == "in_progress":
            st.header(f"{current_label} in progress ({progress:.0%})", text_alignment="center")
            st.header(f"Remaining: {h:02d}:{m:02d}:{s:02d}", text_alignment="center")
        elif status == "waiting":
            st.header(f"Waiting for {current_label} to start", text_alignment="center")
            st.header(f"Starts in: {h:02d}:{m:02d}:{s:02d}", text_alignment="center")
        else:
            st.header("School day ended", text_alignment="center")

        st.write(nowDt)

        # Table last
        tableData = [
            {"Period": label, "Start": s.strftime("%H:%M"), "End": e.strftime("%H:%M")}
            for label, s, e in schedule
        ]
        st.table(tableData)

    showTime()


