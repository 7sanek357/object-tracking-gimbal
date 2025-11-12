
import argparse
import time
import sys
import serial
import cv2
import numpy as np

try:
    from ultralytics import YOLO
except Exception as e:
    print("Ultralytics is required. Install with: pip install ultralytics")
    raise

def parse_args():
    p = argparse.ArgumentParser(description="YOLOv8 realtime tracker -> serial PI gimbal")
    p.add_argument("--model", type=str, default="yolov8n.pt", help="Path to YOLOv8 model (.pt)")
    p.add_argument("--device", type=str, default="0", help="Camera index or RTSP/URL")
    p.add_argument("--serial", type=str, default=None, help="Serial port (e.g., COM3 or /dev/ttyUSB0)")
    p.add_argument("--baud", type=int, default=115200, help="Serial baudrate")
    p.add_argument("--conf", type=float, default=0.5, help="Confidence threshold")
    p.add_argument("--cls", type=int, nargs="*", default=None, help="Filter by class ids (optional)")
    return p.parse_args()

def open_camera(device):
    try:
        cam_index = int(device)
        cap = cv2.VideoCapture(cam_index)
    except ValueError:
        cap = cv2.VideoCapture(device)

    if not cap.isOpened():
        raise RuntimeError(f"Cannot open camera/device: {device}")
    # Try to get width/height
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 640)
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
    return cap, w, h

def connect_serial(port, baud):
    if not port:
        return None
    ser = serial.Serial(port=port, baudrate=baud, timeout=0.01)
    time.sleep(2.0)  # allow Arduino to reset
    return ser

def main():
    args = parse_args()
    model = YOLO(args.model)

    cap, width, height = open_camera(args.device)
    ser = connect_serial(args.serial, args.baud)

    print(f"[INFO] Video {width}x{height} | Serial: {args.serial if ser else 'disabled'}")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("[WARN] No frame")
                break

            # Inference
            results = model(frame, verbose=False, conf=args.conf)
            x_norm = y_norm = None

            for r in results:
                if len(r.boxes) == 0:
                    continue
                # choose highest confidence
                confs = r.boxes.conf.cpu().numpy()
                idx = int(np.argmax(confs))
                box = r.boxes.xyxy[idx].cpu().numpy()  # [x1, y1, x2, y2]
                cls_id = int(r.boxes.cls[idx].item()) if r.boxes.cls is not None else -1
                if args.cls is not None and cls_id not in args.cls:
                    continue

                x1, y1, x2, y2 = box
                cx = 0.5 * (x1 + x2)
                cy = 0.5 * (y1 + y2)
                x_norm = float(cx / width)
                y_norm = float(cy / height)

                # draw
                cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0,255,0), 2)
                cv2.circle(frame, (int(cx), int(cy)), 3, (0,255,0), -1)
                cv2.putText(frame, f"{cls_id} {confs[idx]:.2f}", (int(x1), int(y1)-6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)
                break  # one target is enough

            # send over serial
            if ser and x_norm is not None and y_norm is not None:
                msg = f"TX:{x_norm:.4f};{y_norm:.4f}\n"
                ser.write(msg.encode("ascii"))

            # HUD
            cv2.circle(frame, (int(0.5*width), int(0.5*height)), 4, (255,0,0), -1)
            cv2.imshow("Vision Tracker Gimbal", frame)
            if cv2.waitKey(1) & 0xFF == 27:
                break

    finally:
        cap.release()
        cv2.destroyAllWindows()
        if ser:
            ser.close()

if __name__ == "__main__":
    main()
