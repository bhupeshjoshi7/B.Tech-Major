import os
from ultralytics import RTDETR
import yaml
import matplotlib.pyplot as plt

DATASET_PATH = "E://Downloads//major/dataset"

def load_dataset_yaml(yaml_path):
    with open(yaml_path, 'r') as file:
        data = yaml.safe_load(file)
    return data

dataset_yaml_path = os.path.join(DATASET_PATH, "dataset.yaml")
dataset_config = load_dataset_yaml(dataset_yaml_path)

print("Dataset Configuration:")
for key, value in dataset_config.items():
    print(f"{key}: {value}")

def verify_dataset(dataset_path):
    train_images_path = os.path.join(dataset_path, "images/train")
    val_images_path = os.path.join(dataset_path, "images/val")
    train_labels_path = os.path.join(dataset_path, "labels/train")
    val_labels_path = os.path.join(dataset_path, "labels/val")

    print(f"Checking path: {train_images_path}")
    print(f"Checking path: {val_images_path}")
    print(f"Checking path: {train_labels_path}")
    print(f"Checking path: {val_labels_path}")

    train_images_count = len([f for f in os.listdir(train_images_path) if f.endswith(('.jpg', '.jpeg', '.png'))])
    train_labels_count = len([f for f in os.listdir(train_labels_path) if f.endswith('.txt')])
    val_images_count = len([f for f in os.listdir(val_images_path) if f.endswith(('.jpg', '.jpeg', '.png'))])
    val_labels_count = len([f for f in os.listdir(val_labels_path) if f.endswith('.txt')])

    print(f"Training images: {train_images_count}")
    print(f"Training labels: {train_labels_count}")
    print(f"Validation images: {val_images_count}")
    print(f"Validation labels: {val_labels_count}")

    return {
        'train_images': train_images_count,
        'train_labels': train_labels_count,
        'val_images': val_images_count,
        'val_labels': val_labels_count,
    }

try:
    dataset_stats = verify_dataset(DATASET_PATH)
    print("\nDataset verification completed successfully!")
except Exception as e:
    print(f"Error verifying dataset: {e}")
    print("Please check your dataset path and structure.")

model = RTDETR("rtdetr-x.pt")

results = model.train(
    data=dataset_yaml_path,
    epochs=100,
    batch=16,
    imgsz=640,
    patience=50,
    save=True,
    device=0
)
