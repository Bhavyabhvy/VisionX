import streamlit as st
import cv2
import face_recognition
import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
import pygame

# ---------------- PAGE CONFIG ----------------
st.set_page_config("VisionX", "🎓", layout="wide")
st.markdown("<h1 style='text-align: center; color: #4CAF50;'>🎓 VisionX AI Exam Hall Entry </h1>", unsafe_allow_html=True)

# ---------------- LOAD EXCEL ----------------
details = pd.read_excel("details.xlsx")
details.columns = details.columns.str.strip().str.lower().str.replace(" ", "_")

# ---------------- INIT PYGAME SOUND ----------------
pygame.mixer.init()
entry_sound = pygame.mixer.Sound("entry_sound.mp3")
alert_sound = pygame.mixer.Sound("entry_sound.mp3")

# ---------------- LOAD KNOWN FACES ----------------
known_face_encodings = []
known_face_names = []

for file in os.listdir("photos"):
    img = face_recognition.load_image_file(f"photos/{file}")
    encoding = face_recognition.face_encodings(img)[0]
    known_face_encodings.append(encoding)
    known_face_names.append(os.path.splitext(file)[0])

# ---------------- SESSION STATE ----------------
if "camera_on" not in st.session_state:
    st.session_state.camera_on = False
if "entered_people" not in st.session_state:
    st.session_state.entered_people = []
if "entry_log" not in st.session_state:
    st.session_state.entry_log = []
if "start_time" not in st.session_state:
    st.session_state.start_time = None
if "end_time" not in st.session_state:
    st.session_state.end_time = None
if "frame_window" not in st.session_state:
    st.session_state.frame_window = st.image([])

# ---------------- SIDEBAR: PAGE SELECTION ----------------
page = st.sidebar.selectbox("📌 Select Page", ["Face Detection", "Entered Examiners", "Absent Examiners"])

# ---------------- PAGE 1: FACE DETECTION ----------------
if page == "Face Detection":
    st.header("👤 Examiner Entry")
    col1, col2 = st.columns([2, 3])

    start_button = col1.button("▶️ Start Camera")
    stop_button = col1.button("⏹️ Stop Camera")

    if start_button:
        st.session_state.camera_on = True
        st.session_state.start_time = datetime.now()
        st.session_state.end_time = st.session_state.start_time + timedelta(hours=1)

    if stop_button:
        st.session_state.camera_on = False

    if st.session_state.camera_on:
        video = cv2.VideoCapture(0)
        ret, frame = video.read()
        if ret:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            st.session_state.frame_window.image(rgb_frame)

            # Auto-stop after 1 hour
            if datetime.now() > st.session_state.end_time:
                st.warning("⏰ Entry time over")
                st.session_state.camera_on = False
                video.release()
                cv2.destroyAllWindows()

            # ---------------- FACE DETECTION ----------------
            face_locations = face_recognition.face_locations(rgb_frame)
            face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

            for face_encoding in face_encodings:
                matches = face_recognition.compare_faces(known_face_encodings, face_encoding, tolerance=0.5)
                face_distances = face_recognition.face_distance(known_face_encodings, face_encoding)
                
                name = "Unknown"
                if True in matches:
                    best_match = np.argmin(face_distances)
                    name = known_face_names[best_match]

                    if name not in st.session_state.entered_people:
                        person = details[details["name"]==name].iloc[0]
                        entry_time = datetime.now().strftime("%H:%M:%S")
                        st.session_state.entered_people.append(name)
                        st.session_state.entry_log.append({
                            "name": person["name"],
                            "admission_no": person["admssn_no"],
                            "entry_time": entry_time
                        })
                        entry_sound.play()

                        # ---------------- HALL-TICKET CARD ----------------
                        col_img, col_info = st.columns([1, 2])
                        with col_img:
                            st.image(f"photos/{name}.jpg", width=200)
                        with col_info:
                            st.markdown(f"<h3 style='color: green;'>✅ Entry Allowed</h3>", unsafe_allow_html=True)
                            st.write(f"**Name:** {person['name']}")
                            st.write(f"**Admission No:** {person['admssn_no']}")
                            st.write(f"**Class:** {person['class']}")
                            st.write(f"**Subject:** {person['subject']}")
                            st.write(f"**Seat No:** {person['seat_no']}")
                            st.write(f"**Entry Time:** {entry_time}")

                        # Auto-close camera after detection
                        st.session_state.camera_on = False
                        break
                else:
                    st.markdown("<h3 style='color: red;'>❌ Unknown Person Detected</h3>", unsafe_allow_html=True)
                    alert_sound.play()
                    st.session_state.camera_on = False

        video.release()
        cv2.destroyAllWindows()

# ---------------- PAGE 2: ENTERED EXAMINERS ----------------
elif page == "Entered Examiners":
    st.header("✅ Entered Examiners")
    if st.session_state.entry_log:
        rows = st.session_state.entry_log
        for i in range(0, len(rows), 3):  # 3 cards per row
            cols = st.columns(3)
            for j, person in enumerate(rows[i:i+3]):
                with cols[j]:
                    st.image(f"photos/{person['name']}.jpg", width=150)
                    st.markdown(f"<h4 style='color: green;'>{person['name']}</h4>", unsafe_allow_html=True)
                    st.write(f"Admission No: {person['admission_no']}")
                    st.write(f"Entry Time: {person['entry_time']}")
                    st.write("---")
    else:
        st.info("No examiners entered yet.")

# ---------------- PAGE 3: ABSENT EXAMINERS ----------------
elif page == "Absent Examiners":
    st.header("❌ Absent Examiners")
    absent = details[~details["name"].isin(st.session_state.entered_people)]
    if not absent.empty:
        for i in range(0, len(absent), 3):
            cols = st.columns(3)
            for j, (_, person) in enumerate(absent.iloc[i:i+3].iterrows()):
                with cols[j]:
                    st.image(f"photos/{person['name']}.jpg", width=150)
                    st.markdown(f"<h4 style='color: red;'>{person['name']}</h4>", unsafe_allow_html=True)
                    st.write(f"Admission No: {person['admssn_no']}")
                    st.write(f"Class: {person['class']}")
                    st.write("---")
    else:
        st.success("All examiners have entered!")