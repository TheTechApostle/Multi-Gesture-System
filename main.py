import cv2
import mediapipe as mp
import numpy as np
from math import hypot
from pycaw.pycaw import IAudioEndpointVolume
from comtypes import CLSCTX_ALL, CoCreateInstance, POINTER
from pycaw.utils import CLSID_MMDeviceEnumerator, IMMDeviceEnumerator
from ctypes import cast
import screen_brightness_control as sbc
import time
import keyboard

# ----------------------------
# Initialize MediaPipe Hands
# ----------------------------
mpHands = mp.solutions.hands
hands = mpHands.Hands(max_num_hands=1)
mpDraw = mp.solutions.drawing_utils

# ----------------------------
# Initialize System Volume (Windows)
# ----------------------------
# Correct Pycaw initialization
enumerator = CoCreateInstance(
    CLSID_MMDeviceEnumerator,
    interface=IMMDeviceEnumerator,
    clsctx=CLSCTX_ALL
)
device = enumerator.GetDefaultAudioEndpoint(0, 1)  # eRender=0, eMultimedia=1
volume = device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
volume = cast(volume, POINTER(IAudioEndpointVolume))
minVol, maxVol = volume.GetVolumeRange()[0], volume.GetVolumeRange()[1]

# ----------------------------
# Webcam Setup
# ----------------------------
cap = cv2.VideoCapture(0)
pTime = 0

# Helper function to calculate distance between two points
def calc_distance(p1, p2):
    return hypot(p2[0] - p1[0], p2[1] - p1[1])

# ----------------------------
# Main Loop
# ----------------------------
while True:
    success, img = cap.read()
    if not success:
        break

    imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(imgRGB)

    gesture = "None"

    if results.multi_hand_landmarks:
        for handLms in results.multi_hand_landmarks:
            lmList = []
            h, w, c = img.shape
            for id, lm in enumerate(handLms.landmark):
                cx, cy = int(lm.x * w), int(lm.y * h)
                lmList.append((cx, cy))

            if lmList:
                # Thumb tip = 4, Index tip = 8, Middle tip = 12
                x1, y1 = lmList[4]   # Thumb
                x2, y2 = lmList[8]   # Index
                x3, y3 = lmList[12]  # Middle

                # Draw landmarks & connecting line
                cv2.circle(img, (x1, y1), 10, (255, 0, 0), cv2.FILLED)
                cv2.circle(img, (x2, y2), 10, (255, 0, 0), cv2.FILLED)
                cv2.line(img, (x1, y1), (x2, y2), (0, 255, 0), 3)

                # ----------------------------
                # Volume Control (thumb-index)
                # ----------------------------
                length = calc_distance((x1, y1), (x2, y2))
                vol = np.interp(length, [30, 200], [minVol, maxVol])
                volume.SetMasterVolumeLevel(vol, None)
                gesture = "Volume"

                # ----------------------------
                # Brightness Control (thumb-middle)
                # ----------------------------
                length_b = calc_distance((x1, y1), (x3, y3))
                brightness = int(np.interp(length_b, [30, 200], [0, 100]))
                sbc.set_brightness(brightness)
                gesture += " + Brightness"

                # ----------------------------
                # Fist detection → Mute/Unmute
                # ----------------------------
                fingers_up = [
                    lmList[8][1] < lmList[6][1],  # Index
                    lmList[12][1] < lmList[10][1],  # Middle
                    lmList[16][1] < lmList[14][1],  # Ring
                    lmList[20][1] < lmList[18][1]   # Pinky
                ]

                if sum(fingers_up) == 0:  # All fingers down = Fist
                    gesture = "Mute/Unmute"
                    volume.SetMute(1 if volume.GetMute() == 0 else 0, None)

                # ----------------------------
                # Optional: Swipe media control
                # ----------------------------
                # Track x-coordinate movement for left/right swipe
                # Example: keyboard.send('media_next') or keyboard.send('media_previous')

            mpDraw.draw_landmarks(img, handLms, mpHands.HAND_CONNECTIONS)

    # ----------------------------
    # Display Gesture & FPS
    # ----------------------------
    cTime = time.time()
    fps = 1 / (cTime - pTime) if (cTime - pTime) > 0 else 0
    pTime = cTime

    cv2.putText(img, f'Gesture: {gesture}', (10, 50),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
    cv2.putText(img, f'FPS: {int(fps)}', (10, 90),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

    cv2.imshow("Multi-Gesture Control", img)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()