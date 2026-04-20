# Gesture Control System (Volume and Brightness)

This project uses computer vision to control system volume and screen brightness using hand gestures captured through a webcam. It leverages MediaPipe for hand tracking and maps finger movements to system controls.

---

## Overview

The system captures live video from a webcam, detects hand landmarks, and interprets specific gestures to perform actions such as adjusting volume, changing brightness, and muting audio.

---

## Code Walkthrough

### Imports and Dependencies

```python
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
```

This section imports all required libraries:

* cv2 handles webcam input and image processing
* mediapipe provides hand tracking functionality
* numpy is used for numerical operations and interpolation
* hypot calculates Euclidean distance between two points
* pycaw and comtypes are used to control system volume on Windows
* screen_brightness_control adjusts screen brightness
* time is used to calculate FPS
* keyboard is included for optional media control

---

### Initialize MediaPipe Hands

```python
mpHands = mp.solutions.hands
hands = mpHands.Hands(max_num_hands=1)
mpDraw = mp.solutions.drawing_utils
```

* mpHands initializes the hand detection model
* hands configures the model to track only one hand
* mpDraw provides utilities to draw landmarks and connections on the hand

---

### Initialize System Volume

```python
enumerator = CoCreateInstance(
    CLSID_MMDeviceEnumerator,
    interface=IMMDeviceEnumerator,
    clsctx=CLSCTX_ALL
)
device = enumerator.GetDefaultAudioEndpoint(0, 1)
volume = device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
volume = cast(volume, POINTER(IAudioEndpointVolume))
minVol, maxVol = volume.GetVolumeRange()[0], volume.GetVolumeRange()[1]
```

This block sets up access to the system’s audio endpoint:

* CoCreateInstance creates a COM object to interact with audio devices
* GetDefaultAudioEndpoint retrieves the default speaker
* Activate gets control over the volume interface
* cast converts it into a usable pointer
* GetVolumeRange returns the minimum and maximum volume levels supported by the system

---

### Webcam Setup

```python
cap = cv2.VideoCapture(0)
pTime = 0
```

* VideoCapture(0) opens the default webcam
* pTime stores the previous frame time for FPS calculation

---

### Distance Helper Function

```python
def calc_distance(p1, p2):
    return hypot(p2[0] - p1[0], p2[1] - p1[1])
```

* This function computes the distance between two points using the Euclidean formula
* It is used to measure finger spacing for gesture interpretation

---

### Main Loop

```python
while True:
```

The program runs continuously, processing frames from the webcam in real time.

---

### Capture Frame

```python
success, img = cap.read()
if not success:
    break
```

* Reads a frame from the webcam
* If unsuccessful, exits the loop

---

### Convert Image to RGB

```python
imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
results = hands.process(imgRGB)
```

* Converts image from BGR to RGB because MediaPipe expects RGB input
* processes the image to detect hand landmarks

---

### Gesture Initialization

```python
gesture = "None"
```

* Default gesture label before detection

---

### Hand Landmark Detection

```python
if results.multi_hand_landmarks:
```

* Checks if any hand is detected in the frame

---

### Extract Landmark Coordinates

```python
lmList = []
h, w, c = img.shape
for id, lm in enumerate(handLms.landmark):
    cx, cy = int(lm.x * w), int(lm.y * h)
    lmList.append((cx, cy))
```

* Converts normalized landmark coordinates into pixel values
* Stores them in a list for further processing

---

### Finger Tip Identification

```python
x1, y1 = lmList[4]
x2, y2 = lmList[8]
x3, y3 = lmList[12]
```

* Landmark 4 represents thumb tip
* Landmark 8 represents index finger tip
* Landmark 12 represents middle finger tip

---

### Draw Visual Feedback

```python
cv2.circle(img, (x1, y1), 10, (255, 0, 0), cv2.FILLED)
cv2.circle(img, (x2, y2), 10, (255, 0, 0), cv2.FILLED)
cv2.line(img, (x1, y1), (x2, y2), (0, 255, 0), 3)
```

* Draws circles on finger tips
* Draws a line between thumb and index finger
* Helps visualize gesture detection

---

### Volume Control Logic

```python
length = calc_distance((x1, y1), (x2, y2))
vol = np.interp(length, [30, 200], [minVol, maxVol])
volume.SetMasterVolumeLevel(vol, None)
gesture = "Volume"
```

* Calculates distance between thumb and index finger
* Maps that distance to the system volume range
* Sets the system volume accordingly

---

### Brightness Control Logic

```python
length_b = calc_distance((x1, y1), (x3, y3))
brightness = int(np.interp(length_b, [30, 200], [0, 100]))
sbc.set_brightness(brightness)
gesture += " + Brightness"
```

* Calculates distance between thumb and middle finger
* Maps it to a brightness percentage
* Updates screen brightness

---

### Fist Detection (Mute/Unmute)

```python
fingers_up = [
    lmList[8][1] < lmList[6][1],
    lmList[12][1] < lmList[10][1],
    lmList[16][1] < lmList[14][1],
    lmList[20][1] < lmList[18][1]
]
```

* Checks if each finger is raised by comparing tip and joint positions
* If all values are False, all fingers are down

```python
if sum(fingers_up) == 0:
    gesture = "Mute/Unmute"
    volume.SetMute(1 if volume.GetMute() == 0 else 0, None)
```

* Detects a fist gesture
* Toggles mute state

---

### Draw Hand Landmarks

```python
mpDraw.draw_landmarks(img, handLms, mpHands.HAND_CONNECTIONS)
```

* Draws the full hand skeleton on the screen

---

### FPS Calculation

```python
cTime = time.time()
fps = 1 / (cTime - pTime) if (cTime - pTime) > 0 else 0
pTime = cTime
```

* Calculates frames per second for performance monitoring

---

### Display Text

```python
cv2.putText(img, f'Gesture: {gesture}', (10, 50),
            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
cv2.putText(img, f'FPS: {int(fps)}', (10, 90),
            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
```

* Displays current gesture and FPS on the screen

---

### Show Window and Exit Condition

```python
cv2.imshow("Multi-Gesture Control", img)
if cv2.waitKey(1) & 0xFF == ord('q'):
    break
```

* Shows the processed video feed
* Pressing 'q' exits the program

---

### Release Resources

```python
cap.release()
cv2.destroyAllWindows()
```

* Releases webcam resources
* Closes all OpenCV windows

---

## Summary

This system integrates computer vision with system-level controls to create a real-time gesture-based interface. It demonstrates practical use of hand tracking, numerical mapping, and OS interaction in a single application.

---

## Possible Enhancements

* Add gesture classification using machine learning
* Implement swipe detection for media control
* Add GUI interface using PyQt or Tkinter
* Optimize performance for lower-end devices

---
