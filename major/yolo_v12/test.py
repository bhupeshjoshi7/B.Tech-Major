import cv2
from ultralytics import YOLO

# Load the trained YOLO model
model = YOLO("../runs/detect/train/weights/best.pt")

# Run inference on the resized video
print("Running YOLO inference on the resized video...")
results = model.predict(source="../output.mp4",classes=[1,2,3], save=True)
print("Inference completed. Check 'runs/detect/predict/' for results.")
