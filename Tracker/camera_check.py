"""Step 7: camera check + colored LED detection test.

usage:
  Tracker/.venv/bin/python Tracker/camera_check.py [camera_index]

Prints the real resolution / fps, tries manual exposure, then shows a window:
  - bright blobs are circled and labeled with their color (red / green / blue / white)
  - diameter of each blob (px) and the red-green distance (px) are shown
keys:
  + / -   brightness threshold up / down
  [ / ]   try exposure down / up (may do nothing on macOS -> use CameraController app)
  s       save a screenshot (Tracker/shots/)
  q       quit
"""
import os, sys, time
import cv2
import numpy as np

idx = int(sys.argv[1]) if len(sys.argv) > 1 else 0
cap = cv2.VideoCapture(idx, cv2.CAP_AVFOUNDATION)
if not cap.isOpened():
    sys.exit(f"camera {idx} not found. Try another index (0, 1, 2) and allow camera access for the terminal.")

cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
cap.set(cv2.CAP_PROP_FPS, 60)

# ---- measure real fps ----
for _ in range(10):
    cap.read()
t0, n = time.time(), 0
while time.time() - t0 < 2.0:
    ok, frame = cap.read()
    if ok:
        n += 1
h, w = frame.shape[:2]
print(f"resolution: {w}x{h}   measured fps: {n / 2.0:.1f}   reported fps: {cap.get(cv2.CAP_PROP_FPS)}")

# ---- exposure test ----
exp0 = cap.get(cv2.CAP_PROP_EXPOSURE)
cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)   # "manual" on many backends
cap.set(cv2.CAP_PROP_EXPOSURE, exp0 - 2 if exp0 else -6)
print(f"exposure before: {exp0}   after set: {cap.get(cv2.CAP_PROP_EXPOSURE)}  "
      "(if the image did not get darker, exposure control does not work from OpenCV)")

thr = 220
exposure = cap.get(cv2.CAP_PROP_EXPOSURE)
os.makedirs(os.path.join(os.path.dirname(__file__), "shots"), exist_ok=True)


def classify(hsv, mask_ring):
    """Decide the LED color from the ring around the saturated center."""
    px = hsv[mask_ring > 0]
    px = px[px[:, 1] > 60]          # colored pixels only
    if len(px) < 5:
        return "white", (255, 255, 255)
    hue = np.median(px[:, 0])        # OpenCV hue: 0-180
    if hue < 12 or hue > 165:
        return "red", (0, 0, 255)
    if 35 <= hue <= 90:
        return "green", (0, 255, 0)
    if 95 <= hue <= 135:
        return "blue", (255, 0, 0)
    return f"h{int(hue)}", (0, 255, 255)


while True:
    ok, frame = cap.read()
    if not ok:
        break
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    _, bright = cv2.threshold(hsv[:, :, 2], thr, 255, cv2.THRESH_BINARY)
    cnts, _ = cv2.findContours(bright, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    blobs = []
    for c in cnts:
        area = cv2.contourArea(c)
        if area < 4 or area > 5000:
            continue
        (x, y), r = cv2.minEnclosingCircle(c)
        ring = np.zeros(bright.shape, np.uint8)
        cv2.circle(ring, (int(x), int(y)), int(r * 2.2) + 3, 255, -1)
        cv2.circle(ring, (int(x), int(y)), int(r) + 1, 0, -1)
        name, col = classify(hsv, ring)
        blobs.append((name, x, y, r))
        cv2.circle(frame, (int(x), int(y)), int(r) + 4, col, 2)
        cv2.putText(frame, f"{name} d={2 * r:.0f}px", (int(x) + 8, int(y) - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, col, 1)

    reds = [b for b in blobs if b[0] == "red"]
    greens = [b for b in blobs if b[0] == "green"]
    info = f"thr={thr} exp={exposure:.1f} blobs={len(blobs)}"
    if reds and greens:
        r, g = max(reds, key=lambda b: b[3]), max(greens, key=lambda b: b[3])
        d = np.hypot(r[1] - g[1], r[2] - g[2])
        cv2.line(frame, (int(r[1]), int(r[2])), (int(g[1]), int(g[2])), (255, 255, 0), 1)
        info += f"  red-green={d:.1f}px"
    cv2.putText(frame, info, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
    cv2.imshow("camera_check (q to quit)", frame)

    k = cv2.waitKey(1) & 0xFF
    if k == ord("q"):
        break
    elif k in (ord("+"), ord("=")):
        thr = min(254, thr + 5)
    elif k == ord("-"):
        thr = max(50, thr - 5)
    elif k in (ord("["), ord("]")):
        exposure += -1 if k == ord("[") else 1
        cap.set(cv2.CAP_PROP_EXPOSURE, exposure)
        exposure = cap.get(cv2.CAP_PROP_EXPOSURE)
    elif k == ord("s"):
        p = os.path.join(os.path.dirname(__file__), "shots", f"shot_{int(time.time())}.png")
        cv2.imwrite(p, frame)
        print("saved", p)

cap.release()
cv2.destroyAllWindows()
