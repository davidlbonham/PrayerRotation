import streamlit as st
import pandas as pd
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import date

st.title("Stake Prayer Rotation")

# --- Google Sheets setup ---
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name("service_account.json", scope)
client = gspread.authorize(creds)

# Load participants
sheet_participants = client.open("PrayerRotation").worksheet("Participants")
participants_data = sheet_participants.get_all_records()
df_participants = pd.DataFrame(participants_data)

# Load rotation history
sheet_history = client.open("PrayerRotation").worksheet("RotationHistory")
history_data = sheet_history.get_all_records()
df_history = pd.DataFrame(history_data)

# --- Meeting selection ---
meeting_type = st.selectbox("Select Meeting", ["High Council Only", "High Council + Auxiliary"])

# Determine candidates
if meeting_type == "High Council Only":
    candidates = df_participants[df_participants['Group'] == 'HC']['Name'].tolist()
else:
    candidates = df_participants['Name'].tolist()
    # Exclude HC members who prayed in HC-only this week
    today_week = date.today().isocalendar()[1]
    previous_hc = df_history[(df_history['Meeting'] == "High Council Only") & 
                              (pd.to_datetime(df_history['Date']).dt.isocalendar().week == today_week)]
    excluded = previous_hc['Opening'].tolist() + previous_hc['Closing'].tolist()
    candidates = [c for c in candidates if c not in excluded]

# --- Rotation function ---
def get_next_assignments(candidates, history, meeting_type):
    last_entries = history[history['Meeting'] == meeting_type]
    if last_entries.empty:
        open_idx = 0
        close_idx = 1
    else:
        last_open = last_entries.iloc[-1]['Opening']
        last_close = last_entries.iloc[-1]['Closing']
        open_idx = (candidates.index(last_open) + 1) % len(candidates)
        close_idx = (candidates.index(last_close) + 1) % len(candidates)
    return candidates[open_idx], candidates[close_idx]

# --- Buttons ---
if st.button("Next Assignments"):
    opening, closing = get_next_assignments(candidates, df_history, meeting_type)
    st.write(f"**Opening Prayer:** {opening}")
    st.write(f"**Closing Prayer:** {closing}")
    sheet_history.append_row([str(date.today()), meeting_type, opening, closing])

if st.button("Next if Absent"):
    opening, closing = get_next_assignments(candidates[1:] + candidates[:1], df_history, meeting_type)
    st.write(f"**Next Opening Prayer (if someone is absent):** {opening}")
    st.write(f"**Next Closing Prayer (if someone is absent):** {closing}")
