import os
from ultralytics import YOLO
import yaml
import matplotlib.pyplot as plt

# === Paths ===
DATASET_PATH = "/home/ubuntu/usa_final/aayush_dataset"
dataset_yaml_path = os.path.join(DATASET_PATH, "dataset.yaml")

# === Load YAML and Class Weights ===
def load_dataset_yaml(yaml_path):
    with open(yaml_path, 'r') as file:
        data = yaml.safe_load(file)
    return data

dataset_config = load_dataset_yaml(dataset_yaml_path)

print("📄 Dataset Configuration:")
for key, value in dataset_config.items():
    print(f"{key}: {value}")

cls_weights = dataset_config.get("cls_weights", None)

# === Dataset Verification ===
def verify_dataset(dataset_path):
    def count_files(folder, exts):
        return len([f for f in os.listdir(folder) if f.lower().endswith(exts)])

    train_images_path = os.path.join(dataset_path, "train/images")
    val_images_path = os.path.join(dataset_path, "val/images")
    train_labels_path = os.path.join(dataset_path, "train/labels")
    val_labels_path = os.path.join(dataset_path, "val/labels")

    train_images_count = count_files(train_images_path, ('.jpg', '.jpeg', '.png'))
    train_labels_count = count_files(train_labels_path, ('.txt',))
    val_images_count = count_files(val_images_path, ('.jpg', '.jpeg', '.png'))
    val_labels_count = count_files(val_labels_path, ('.txt',))

    print(f"📦 Training images: {train_images_count}")
    print(f"🏷️  Training labels: {train_labels_count}")
    print(f"🧪 Validation images: {val_images_count}")
    print(f"🏷️  Validation labels: {val_labels_count}")

    return {
        'train_images': train_images_count,
        'train_labels': train_labels_count,
        'val_images': val_images_count,
        'val_labels': val_labels_count
    }

try:
    dataset_stats = verify_dataset(DATASET_PATH)
    print("\n✅ Dataset verification completed successfully!")
except Exception as e:
    print(f"❌ Error verifying dataset: {e}")
    print("Please check your dataset path and structure.")
    exit(1)

# === Load YOLOv12 Model ===
model = YOLO("yolo12l.pt")

results = model.train(
    data=dataset_yaml_path,
    scale=0.5,
    epochs=250,
    batch=8,
    imgsz=640,
    patience=40,
    device='0',
    save=True,
    mosaic= 1.0,
    mixup= 0.2,
    shear= 10,
    perspective= 0.0,
    lr0=0.0005,
    weight_decay=0.0001,
    momentum= 0.937,
    warmup_epochs= 3,
    degrees= 15,
    translate= 0.1,
    flipud= 0.5,
    fliplr= 0.5,
    val=True
)

print("Training complete!")
