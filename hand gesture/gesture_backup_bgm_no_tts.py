import cv2
import mediapipe as mp
from gtts import gTTS
import pygame
import threading
import time
import os
import warnings
import numpy as np

warnings.filterwarnings("ignore")

mp_drawing = mp.solutions.drawing_utils
mp_hands = mp.solutions.hands


BGM_FILE = "stucklany.mp3"
BGM_START_SEC = 65.0
BGM_DURATION_SEC = 38.0
bgm_sound = None
bgm_channel = None
bgm_last_play = 0.0


BGM_FILE = "stucklany.mp3"
BGM_START_SEC = 65.0
BGM_END_SEC = 103.0
bgm_active = False


def init_bgm():
    global bgm_active
    if not pygame.mixer.get_init():
        pygame.mixer.init()
    if os.path.exists(BGM_FILE):
        pygame.mixer.music.load(BGM_FILE)
        pygame.mixer.music.set_volume(0.25)
        pygame.mixer.music.play(loops=-1, start=BGM_START_SEC)
        bgm_active = True
    else:
        print("BGM tidak ketemu:", os.path.abspath(BGM_FILE))


def update_bgm():
    if not bgm_active or not pygame.mixer.get_init():
        return
    if pygame.mixer.music.get_busy():
        played_sec = pygame.mixer.music.get_pos() / 1000.0
        if played_sec >= (BGM_END_SEC - BGM_START_SEC):
            pygame.mixer.music.play(loops=-1, start=BGM_START_SEC)


def play_audio(text):
    pass


# --- Fungsi deteksi gesture sederhana ---
def detect_gesture(landmarks):
    thumb_tip = landmarks.landmark[4].y
    index_tip = landmarks.landmark[8].y
    middle_tip = landmarks.landmark[12].y
    ring_tip = landmarks.landmark[16].y
    pinky_tip = landmarks.landmark[20].y

    thumb_base = landmarks.landmark[2].y
    index_base = landmarks.landmark[5].y

    # Gesture "Hai bina" → tangan terbuka
    if (thumb_tip < thumb_base and index_tip < index_base and 
        middle_tip < index_base and ring_tip < index_base and pinky_tip < index_base):
        return "Hai bina"

    # Gesture "I hope you happy!" → jari telunjuk tegak
    if (index_tip < index_base and middle_tip > index_base and 
        ring_tip > index_base and pinky_tip > index_base):
        return "I hope you happy!"

    # Gesture "I made this hand gesture coding for you!" → tangan mengepal
    if (index_tip > index_base and middle_tip > index_base and 
        ring_tip > index_base and pinky_tip > index_base):
        return "I made this hand gesture coding for you!"

    # Gesture "are youuu happyyyy? i hope you happiest!" → tanda love (telunjuk + kelingking)
    if (index_tip < index_base and pinky_tip < index_base and 
        middle_tip > index_base and ring_tip > index_base):
        return "LAVYAWWW"

    return None


def draw_heart(frame, cx, cy, scale, color, thickness=2):
    t = np.linspace(0, 2 * np.pi, 100)
    hx = 16 * (np.sin(t) ** 3)
    hy = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
    pts = np.column_stack([cx + hx * scale, cy + hy * scale]).astype(np.int32)
    cv2.polylines(frame, [pts], isClosed=True, color=color, thickness=thickness, lineType=cv2.LINE_AA)


def draw_planet_anim(frame, t):
    h, w, _ = frame.shape
    cx, cy = w - 140, 145
    radius = 34

    # Bintang-bintang berkelip pelan
    for i in range(14):
        sx = int(((i * 97 + t * 25) % (w - 40)) + 20)
        sy = int(((i * 61 + np.sin(t * 2 + i) * 18) % (h - 40)) + 20)
        r_star = 1 + int(abs(np.sin(t * 4 + i)) * 2)
        cv2.circle(frame, (sx, sy), r_star, (255, 240, 180), -1, cv2.LINE_AA)

    # Cincin belakang planet
    cv2.ellipse(frame, (cx, cy), (66, 18), -18, 180, 360, (255, 190, 110), 2, cv2.LINE_AA)

    # Bola planet dengan garis lintang bergerak
    cv2.circle(frame, (cx, cy), radius, (255, 110, 180), -1, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), radius, (255, 210, 240), 2, cv2.LINE_AA)
    shift = int(np.sin(t * 2.5) * 12)
    cv2.ellipse(frame, (cx + shift, cy), (14, radius), 0, 0, 360, (255, 175, 220), 1, cv2.LINE_AA)

    # Cincin depan planet
    cv2.ellipse(frame, (cx, cy), (66, 18), -18, 0, 180, (120, 220, 255), 3, cv2.LINE_AA)


def draw_happy_anim(frame, t):
    h, w, _ = frame.shape
    bounce = int(np.sin(t * 7) * 10)
    cx, cy = w - 135, 140 + bounce

    # Lingkaran wajah ceria
    cv2.circle(frame, (cx, cy), 42, (0, 235, 255), -1, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), 42, (0, 180, 220), 2, cv2.LINE_AA)

    # Mata dan senyum lebar
    cv2.circle(frame, (cx - 14, cy - 8), 4, (30, 30, 30), -1, cv2.LINE_AA)
    cv2.circle(frame, (cx + 14, cy - 8), 4, (30, 30, 30), -1, cv2.LINE_AA)
    cv2.ellipse(frame, (cx, cy + 4), (20, 14), 0, 15, 165, (30, 30, 30), 3, cv2.LINE_AA)

    # Percikan konfeti/bintang di sekitar wajah
    colors = [(0, 255, 120), (255, 120, 255), (255, 220, 0), (120, 220, 255)]
    for i in range(10):
        ang = t * 2.2 + i * (2 * np.pi / 10)
        dist = 62 + np.sin(t * 5 + i) * 10
        px = int(cx + np.cos(ang) * dist)
        py = int(cy + np.sin(ang) * dist)
        cv2.circle(frame, (px, py), 4, colors[i % len(colors)], -1, cv2.LINE_AA)


def draw_heart_anim(frame, t):
    h, w, _ = frame.shape
    pulse = 1.0 + 0.18 * np.sin(t * 6)
    draw_heart(frame, w - 135, 145, 2.3 * pulse, (80, 90, 255), thickness=3)

    # Hati kecil melayang di sekitar
    for i in range(4):
        offset_y = int(((t * 45 + i * 35) % 90))
        hx = w - 210 + i * 45
        hy = 210 - offset_y
        draw_heart(frame, hx, hy, 0.75, (180, 130, 255), thickness=2)


def draw_lavyaw_anim(frame, t):
    h, w, _ = frame.shape
    pulse = 1.0 + 0.2 * np.sin(t * 7)
    draw_heart(frame, w - 135, 145, 2.5 * pulse, (255, 80, 255), thickness=3)

    # Tulisan tambahan "I LOVE YOU" di bawah teks utama
    font = cv2.FONT_HERSHEY_SIMPLEX
    love_text = "I LOVE YOU"
    x, y = 25, 102
    cv2.putText(frame, love_text, (x + 2, y + 2), font, 0.85, (0, 0, 0), 2, cv2.LINE_AA)
    cv2.putText(frame, love_text, (x, y), font, 0.85, (255, 120, 255), 2, cv2.LINE_AA)

    # Kilau kecil di sekitar tulisan & hati
    for i in range(6):
        ang = t * 3 + i * 1.05
        sx = int(w - 135 + np.cos(ang) * 65)
        sy = int(145 + np.sin(ang) * 65)
        cv2.circle(frame, (sx, sy), 3, (255, 230, 255), -1, cv2.LINE_AA)


# --- Program utama ---
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

last_gesture = None
last_time = 0

# Warna teks untuk tiap gesture
gesture_colors = {
    "Hai bina": (255, 0, 0),                                        # Biru
    "I hope you happy!": (0, 255, 0),                               # Hijau
    "I made this hand gesture coding for you!": (0, 165, 255),      # Oranye
    "LAVYAWWW": (255, 0, 255)                                       # Ungu
}

init_bgm()

try:
    with mp_hands.Hands(min_detection_confidence=0.7, min_tracking_confidence=0.7) as hands:
        while True:
            ret, frame = cap.read()
            update_bgm()

            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = hands.process(rgb_frame)

            gesture = None
            if result.multi_hand_landmarks:
                for hand_landmarks in result.multi_hand_landmarks:
                    mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
                    gesture = detect_gesture(hand_landmarks)

            if gesture:
                text = gesture
                color = gesture_colors.get(text, (255, 255, 255))
                font = cv2.FONT_HERSHEY_SIMPLEX

                x, y = 25, 65
                cv2.putText(frame, text, (x + 2, y + 2), font, 0.75, (0, 0, 0), 2, cv2.LINE_AA)
                cv2.putText(frame, text, (x, y), font, 0.75, color, 2, cv2.LINE_AA)

                now = time.time()
                if gesture == "Hai bina":
                    draw_planet_anim(frame, now)
                elif gesture == "I hope you happy!":
                    draw_happy_anim(frame, now)
                elif gesture == "I made this hand gesture coding for you!":
                    draw_heart_anim(frame, now)
                elif gesture == "LAVYAWWW":
                    draw_lavyaw_anim(frame, now)

                if gesture != last_gesture and time.time() - last_time > 2:
                    threading.Thread(target=play_audio, args=(text,)).start()
                    last_gesture = gesture
                    last_time = time.time()

            cv2.imshow("Hand Gesture Recognition", frame)

            if cv2.waitKey(1) & 0xFF == 27:
                break
finally:
    if pygame.mixer.get_init():
        pygame.mixer.music.stop()
        pygame.mixer.quit()
    cap.release()
    cv2.destroyAllWindows()