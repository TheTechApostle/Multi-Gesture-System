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
import pyautogui

# ----------------------------
# Initialize MediaPipe Hands
# ----------------------------
mpHands = mp.solutions.hands
hands = mpHands.Hands(max_num_hands=1)
mpDraw = mp.solutions.drawing_utils

# ----------------------------
# Screen Setup
# ----------------------------
screen_w, screen_h = pyautogui.size()

# ----------------------------
# Volume Setup
# ----------------------------
enumerator = CoCreateInstance(
    CLSID_MMDeviceEnumerator,
    interface=IMMDeviceEnumerator,
    clsctx=CLSCTX_ALL
)
device = enumerator.GetDefaultAudioEndpoint(0, 1)
volume = device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
volume = cast(volume, POINTER(IAudioEndpointVolume))
minVol, maxVol = volume.GetVolumeRange()[0], volume.GetVolumeRange()[1]

# ----------------------------
# Webcam
# ----------------------------
cap = cv2.VideoCapture(0)

# ----------------------------
# Control Variables
# ----------------------------
gesture = "None"
last_action_time = 0
cooldown = 0.8

pTime = 0

# ----------------------------
# Helper Functions
# ----------------------------
def calc_distance(p1, p2):
    return hypot(p2[0] - p1[0], p2[1] - p1[1])

def get_gesture(lmList):
    fingers = []

    # Fingers (except thumb)
    fingers.append(lmList[8][1] < lmList[6][1])
    fingers.append(lmList[12][1] < lmList[10][1])
    fingers.append(lmList[16][1] < lmList[14][1])
    fingers.append(lmList[20][1] < lmList[18][1])

    # Thumb (horizontal check)
    thumb = lmList[4][0] > lmList[3][0]
    fingers.insert(0, thumb)

    if fingers == [1, 0, 0, 0, 0]:
        return "THUMB"
    elif fingers == [0, 1, 1, 0, 0]:
        return "PEACE"
    elif fingers == [0, 1, 0, 0, 0]:
        return "POINT"
    elif fingers == [0, 0, 0, 0, 0]:
        return "FIST"
    elif fingers == [1, 1, 1, 1, 1]:
        return "PALM"
    else:
        return "UNKNOWN"

# ----------------------------
# Main Loop
# ----------------------------
while True:
    success, img = cap.read()
    if not success:
        break

    h, w, c = img.shape
    imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(imgRGB)

    if results.multi_hand_landmarks:
        for handLms in results.multi_hand_landmarks:
            lmList = []

            for id, lm in enumerate(handLms.landmark):
                cx, cy = int(lm.x * w), int(lm.y * h)
                lmList.append((cx, cy))

            if lmList:
                gesture_name = get_gesture(lmList)
                current_time = time.time()

                # Draw points
                cv2.circle(img, lmList[4], 8, (255, 0, 0), cv2.FILLED)
                cv2.circle(img, lmList[8], 8, (255, 0, 0), cv2.FILLED)

                # ----------------------------
                # Gesture Actions
                # ----------------------------
                if current_time - last_action_time > cooldown:

                    # 👍 Volume
                    if gesture_name == "THUMB":
                        gesture = "Volume"
                        length = calc_distance(lmList[4], lmList[8])
                        vol = np.interp(length, [30, 200], [minVol, maxVol])
                        volume.SetMasterVolumeLevel(vol, None)

                    # ✌️ Brightness
                    elif gesture_name == "PEACE":
                        gesture = "Brightness"
                        length = calc_distance(lmList[4], lmList[12])
                        brightness = int(np.interp(length, [30, 200], [0, 100]))
                        sbc.set_brightness(brightness)

                    # ☝️ Mouse Move
                    elif gesture_name == "POINT":
                        gesture = "Mouse Move"
                        x, y = lmList[8]

                        screen_x = np.interp(x, [0, w], [0, screen_w])
                        screen_y = np.interp(y, [0, h], [0, screen_h])

                        # Smooth movement
                        curr_x, curr_y = pyautogui.position()
                        smooth_x = curr_x + (screen_x - curr_x) / 5
                        smooth_y = curr_y + (screen_y - curr_y) / 5

                        pyautogui.moveTo(smooth_x, smooth_y)

                    # ✊ Play/Pause
                    elif gesture_name == "FIST":
                        gesture = "Play / Pause"
                        pyautogui.press("playpause")
                        last_action_time = current_time

                    # 🖐 Screenshot
                    elif gesture_name == "PALM":
                        gesture = "Screenshot"
                        pyautogui.screenshot(f"shot_{int(time.time())}.png")
                        last_action_time = current_time

                # 🤏 Click (Pinch)
                if calc_distance(lmList[4], lmList[8]) < 30:
                    gesture = "Click"
                    pyautogui.click()
                    last_action_time = current_time

                mpDraw.draw_landmarks(img, handLms, mpHands.HAND_CONNECTIONS)

    # ----------------------------
    # FPS + Display
    # ----------------------------
    cTime = time.time()
    fps = 1 / (cTime - pTime) if (cTime - pTime) > 0 else 0
    pTime = cTime

    cv2.putText(img, f'Gesture: {gesture}', (10, 50),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

    cv2.putText(img, f'FPS: {int(fps)}', (10, 90),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

    cv2.imshow("Gesture Control System", img)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()