import cv2
from ultralytics import RTDETR

# === Load the trained RT-DETR model ===
model = RTDETR("/home/ubuntu/usa_final/runs/train/weights/best.pt")

# === Run inference on a video or image ===
print("Running RT-DETR inference on the video...")

# You can specify 'source' as a video, image, or directory of images
results = model.predict(
    source="/home/ubuntu/usa_final/output.mp4",  # path to video or image
    classes=[1, 2, 3],  # filter specific class IDs
    save=True,           # save output with detections
    conf=0.25            # confidence threshold (adjust as needed)
)

print("Inference completed. Check 'runs/predict/' for results.")
