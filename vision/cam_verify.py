import os
import cv2
import time
import math
import base64
import requests
import urllib.request
import numpy as np
import mediapipe as mp
import firebase_admin

from datetime import datetime
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from firebase_admin import credentials, db

# ============================================================
# Kutsuriya - ESP32-CAM + MediaPipe + Firebase + LINE
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FIREBASE_KEY_PATH = os.path.join(BASE_DIR, "private_key.json")
DATABASE_URL = os.environ.get(
    "FIREBASE_DATABASE_URL",
    "https://your-project-default-rtdb.firebasedatabase.app/",
)
ESP32_URL = "http://YOUR_ESP32_CAM_IP"

# อ่าน LINE token จากไฟล์ .bat ที่ตั้ง environment variable ไว้
LINE_ACCESS_TOKEN = os.environ.get("LINE_ACCESS_TOKEN", "").strip()

HAND_MODEL = os.path.join(BASE_DIR, "hand_landmarker.task")
FACE_MODEL = os.path.join(BASE_DIR, "face_landmarker.task")

HAND_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)
FACE_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "face_landmarker/face_landmarker/float16/1/face_landmarker.task"
)

# Detection settings
PIXEL_THRESHOLD = 45
REARM_DISTANCE = PIXEL_THRESHOLD + 10

# AI input resolution (keep light for processing)
AI_WIDTH = 160
AI_HEIGHT = 120

# Display window size (smaller than previous 960x720)
DISPLAY_WIDTH = 640
DISPLAY_HEIGHT = 480

MAX_RETRIES = 10
RETRY_DELAY = 2

firebase_ready = False
if os.path.isfile(FIREBASE_KEY_PATH):
    try:
        cert = credentials.Certificate(FIREBASE_KEY_PATH)
        if not firebase_admin._apps:
            firebase_admin.initialize_app(
                cert, {"databaseURL": DATABASE_URL}
            )
        firebase_ready = True
        print("✅ Firebase พร้อมใช้งาน")
    except Exception as exc:
        print(f"❌ Firebase initialization failed: {exc}")
else:
    print(f"⚠️ ไม่พบไฟล์ Firebase: {FIREBASE_KEY_PATH}")
    print("ระบบตรวจจับจะทำงานโดยไม่มี Firebase")


def ensure_model(path, url):
    if os.path.isfile(path) and os.path.getsize(path) > 0:
        print(f"✅ พบโมเดล: {os.path.basename(path)}")
        return

    temp_path = path + ".download"
    print(f"⬇️ กำลังดาวน์โหลด {os.path.basename(path)}...")
    try:
        urllib.request.urlretrieve(url, temp_path)
        os.replace(temp_path, path)
        print(f"✅ ดาวน์โหลดสำเร็จ: {os.path.basename(path)}")
    except Exception:
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass
        raise


def send_line_notification(message_text):
    if not LINE_ACCESS_TOKEN:
        print("⚠️ ไม่พบ LINE_ACCESS_TOKEN — ตรวจบรรทัด set ในไฟล์ .bat")
        return False

    url = "https://api.line.me/v2/bot/message/broadcast"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {LINE_ACCESS_TOKEN}",
    }
    try:
        response = requests.post(
            url,
            headers=headers,
            json={"messages": [{"type": "text", "text": message_text}]},
            timeout=(5, 15),
        )
        if response.status_code == 200:
            print("🟢 [LINE] ส่งข้อความสำเร็จ")
            ok = True
        else:
            print(
                f"❌ [LINE] HTTP {response.status_code}: "
                f"{response.text[:400]}"
            )
            ok = False
        response.close()
        return ok
    except requests.RequestException as exc:
        print(f"❌ [LINE] Network error: {exc}")
        return False


def save_to_firebase(image, time_str):
    if not firebase_ready:
        print("⚠️ Firebase ไม่พร้อม จึงไม่ได้บันทึกข้อมูล")
        return False
    try:
        ok, buffer = cv2.imencode(
            ".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 65]
        )
        if not ok:
            raise RuntimeError("JPEG encoding failed")

        image_base64 = base64.b64encode(buffer).decode("ascii")
        db.reference("pills_tracker").set({
            "last_taken_status": "กินยาเรียบร้อยแล้ว",
            "last_taken_time": time_str,
            "evidence_base64": image_base64,
        })
        print("☁️ อัปเดต Firebase สำเร็จ")
        return True
    except Exception as exc:
        print(f"❌ Firebase ส่งไม่สำเร็จ: {exc}")
        return False


def mjpeg_jpeg_frames(response):
    buffer = bytearray()
    max_buffer = 1024 * 1024

    for chunk in response.iter_content(chunk_size=4096):
        if not chunk:
            continue
        buffer.extend(chunk)

        while True:
            start = buffer.find(b"\xff\xd8")
            if start < 0:
                if len(buffer) > 1:
                    del buffer[:-1]
                break
            if start:
                del buffer[:start]

            end = buffer.find(b"\xff\xd9", 2)
            if end < 0:
                break

            frame = bytes(buffer[:end + 2])
            del buffer[:end + 2]
            yield frame

        if len(buffer) > max_buffer:
            print("⚠️ MJPEG buffer overflow; resynchronizing")
            del buffer[:-2]


def connect_esp32():
    for attempt in range(1, MAX_RETRIES + 1):
        stream = None
        try:
            print(
                f"🔌 กำลังเชื่อมต่อ ESP32-CAM "
                f"(ครั้งที่ {attempt}/{MAX_RETRIES}): {ESP32_URL}"
            )
            stream = requests.get(
                ESP32_URL,
                stream=True,
                timeout=(10, 30),
                headers={
                    "Accept": "multipart/x-mixed-replace",
                    "Connection": "keep-alive",
                },
            )
            stream.raise_for_status()
            content_type = stream.headers.get("Content-Type", "")
            if "multipart/x-mixed-replace" not in content_type.lower():
                raise requests.RequestException(
                    f"เซิร์ฟเวอร์ไม่ได้ส่ง MJPEG: {content_type}"
                )
            print(f"✅ เชื่อมต่อกล้องสำเร็จ: HTTP {stream.status_code}")
            print(f"📷 Content-Type: {content_type}")
            return stream
        except requests.RequestException as exc:
            print(f"⚠️ เชื่อมต่อกล้องไม่สำเร็จ: {exc}")
            if stream is not None:
                stream.close()
            if attempt < MAX_RETRIES:
                print(f"🔄 ลองใหม่ใน {RETRY_DELAY} วินาที...")
                time.sleep(RETRY_DELAY)

    raise ConnectionError(
        f"เชื่อมต่อ ESP32-CAM ไม่สำเร็จหลังลอง {MAX_RETRIES} ครั้ง"
    )


def main():
    hand_detector = None
    face_detector = None
    stream = None

    # Critical fix: initialize the one-notification-per-approach latch.
    triggered_this_approach = False
    success_display_time = None
    state = "IDLE"

    try:
        ensure_model(HAND_MODEL, HAND_URL)
        ensure_model(FACE_MODEL, FACE_URL)

        hand_options = vision.HandLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=HAND_MODEL),
            num_hands=1,
        )
        face_options = vision.FaceLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=FACE_MODEL),
            num_faces=1,
        )
        hand_detector = vision.HandLandmarker.create_from_options(hand_options)
        face_detector = vision.FaceLandmarker.create_from_options(face_options)

        stream = connect_esp32()

        window_name = "Kutsuriya - Medicine Detection"
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(window_name, DISPLAY_WIDTH, DISPLAY_HEIGHT)

        print(f"🖥️ ขนาดหน้าต่าง: {DISPLAY_WIDTH}x{DISPLAY_HEIGHT}")
        print("🎥 เริ่มระบบตรวจจับการกินยา... กด Q เพื่อออก")
        print("ℹ️ แจ้งเตือนทันทีเมื่อตำแหน่งมือเข้าใกล้ปาก ไม่รอ SWALLOWING")

        frame_count = 0
        fps_started = time.monotonic()
        last_slow_log = 0.0

        for jpg in mjpeg_jpeg_frames(stream):
            img = cv2.imdecode(np.frombuffer(jpg, dtype=np.uint8), cv2.IMREAD_COLOR)
            if img is None:
                continue

            # AI processing stays at 160x120 to reduce CPU load.
            ai_img = cv2.resize(
                img, (AI_WIDTH, AI_HEIGHT), interpolation=cv2.INTER_AREA
            )
            h, w = ai_img.shape[:2]
            rgb_img = cv2.cvtColor(ai_img, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(
                image_format=mp.ImageFormat.SRGB, data=rgb_img
            )

            t0 = time.perf_counter()
            hand_res = hand_detector.detect(mp_image)
            t1 = time.perf_counter()
            face_res = face_detector.detect(mp_image)
            t2 = time.perf_counter()

            now_perf = time.monotonic()
            if now_perf - last_slow_log >= 5:
                print(f"⏱️ Hand: {t1-t0:.3f}s | Face: {t2-t1:.3f}s")
                last_slow_log = now_perf

            mouth_pt = None
            hand_pt = None

            if face_res.face_landmarks:
                face_landmarks = face_res.face_landmarks[0]
                mouth_pt = (
                    int(face_landmarks[13].x * w),
                    int(face_landmarks[13].y * h),
                )
                cv2.circle(ai_img, mouth_pt, 3, (255, 0, 0), -1)

            if hand_res.hand_landmarks:
                hand_landmarks = hand_res.hand_landmarks[0]
                tx, ty = int(hand_landmarks[4].x * w), int(hand_landmarks[4].y * h)
                ix, iy = int(hand_landmarks[8].x * w), int(hand_landmarks[8].y * h)
                hand_pt = (int((tx + ix) / 2), int((ty + iy) / 2))
                cv2.circle(ai_img, hand_pt, 3, (0, 255, 255), -1)

            # Trigger as soon as hand point is near the mouth.
            # One notification per approach; re-arm after the hand moves away.
            if mouth_pt is not None and hand_pt is not None:
                dist = math.hypot(
                    hand_pt[0] - mouth_pt[0], hand_pt[1] - mouth_pt[1]
                )
                cv2.line(ai_img, hand_pt, mouth_pt, (255, 255, 255), 1)

                if dist < PIXEL_THRESHOLD and not triggered_this_approach:
                    triggered_this_approach = True
                    state = "SUCCESS"
                    success_display_time = time.time()
                    time_str = datetime.now().strftime("%H:%M:%S น. (%d/%m/%Y)")
                    print(
                        f"💊 ตำแหน่งมือใกล้ปาก ระยะ {dist:.1f}px "
                        "— ส่ง Firebase และ LINE ทันที"
                    )
                    save_to_firebase(ai_img, time_str)
                    send_line_notification(
                        "🔔 แจ้งเตือนจาก Kutsuriya Care\n"
                        "รับประทานยาเรียบร้อยแล้วครับ ดูรูปภาพที่ https://kutsuriya-project.web.app/ 💊\n"
                        f"เวลาตรวจพบ: {time_str}"
                    )
                elif dist >= REARM_DISTANCE:
                    triggered_this_approach = False

            # Show success briefly, then return to ready state.
            if state == "SUCCESS" and success_display_time is not None:
                if time.time() - success_display_time > 3.0:
                    state = "IDLE"
                    success_display_time = None

            if state == "SUCCESS":
                status_text, color = "DETECTED: LINE / Firebase sent", (0, 255, 0)
            else:
                status_text, color = "READY: Please take medicine", (255, 255, 0)

            cv2.rectangle(ai_img, (0, 0), (w, 24), (0, 0, 0), -1)
            cv2.putText(
                ai_img, status_text, (3, 17),
                cv2.FONT_HERSHEY_SIMPLEX, 0.38, color, 1
            )

            # Resize only for display; AI workload remains unchanged.
            display_img = cv2.resize(
                ai_img,
                (DISPLAY_WIDTH, DISPLAY_HEIGHT),
                interpolation=cv2.INTER_NEAREST,
            )
            cv2.imshow(window_name, display_img)

            frame_count += 1
            now_mono = time.monotonic()
            if now_mono - fps_started >= 5:
                fps = frame_count / (now_mono - fps_started)
                print(f"📊 Python processing FPS: {fps:.2f}")
                frame_count = 0
                fps_started = now_mono

            if cv2.waitKey(1) & 0xFF == ord("q"):
                print("🛑 ผู้ใช้หยุดระบบ")
                break

    except requests.RequestException as exc:
        print(f"❌ สตรีม/เครือข่ายผิดพลาด: {exc}")
    except ConnectionError as exc:
        print(f"❌ เชื่อมต่อกล้องไม่สำเร็จ: {exc}")
    except KeyboardInterrupt:
        print("\n🛑 หยุดระบบ")
    except Exception as exc:
        print(f"❌ เกิดข้อผิดพลาด: {exc}")
    finally:
        if stream is not None:
            stream.close()
        if hand_detector is not None:
            hand_detector.close()
        if face_detector is not None:
            face_detector.close()
        cv2.destroyAllWindows()
        print("🔚 ปิดระบบ Kutsuriya แล้ว")


if __name__ == "__main__":
    main()
