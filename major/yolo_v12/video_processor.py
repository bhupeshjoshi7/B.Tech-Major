"""
Video Processor: Extract YOLO detections from video
"""

import json
import sys
from pathlib import Path
from ultralytics import YOLO
import cv2

def extract_detections_from_video(video_path, model_path, output_json="video_detections.json", max_frames=None, frame_skip=1):
    """
    Extract YOLO detections from video and save as JSON.
    
    Args:
        video_path: Path to video file
        model_path: Path to YOLO model weights
        output_json: Output JSON file path
        max_frames: Maximum frames to process (None = all)
        frame_skip: Process every Nth frame (1 = all, 5 = every 5th frame, etc.)
    
    Returns:
        List of detections with video metadata
    """
    
    print("\n" + "="*70)
    print("VIDEO PROCESSOR: EXTRACTING YOLO DETECTIONS")
    print("="*70)
    
    video_path = Path(video_path)
    model_path = Path(model_path)
    
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")
    if not model_path.exists():
        raise FileNotFoundError(f"Model not found: {model_path}")
    
    print(f"\n[1/4] Loading YOLO model...")
    print(f"  Model: {model_path.name}")
    model = YOLO(str(model_path))
    print(f"  ✅ Model loaded")
    
    print(f"\n[2/4] Opening video file...")
    print(f"  Video: {video_path.name}")
    cap = cv2.VideoCapture(str(video_path))
    
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")
    
    # Get video properties
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    print(f"  Total Frames: {total_frames}")
    print(f"  FPS: {fps}")
    print(f"  Resolution: {width}x{height}")
    print(f"  Duration: {total_frames/fps:.2f} seconds")
    
    print(f"\n[3/4] Running YOLO inference (frame skip: {frame_skip})...")
    
    detections = []
    frame_count = 0
    detection_count = 0
    frames_processed = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Skip frames based on frame_skip parameter
        if frame_count % frame_skip != 0:
            frame_count += 1
            continue
        
        if max_frames and frames_processed >= max_frames:
            break
        
        # Run YOLO inference
        results = model(frame)
        
        # Extract detections from results
        if results and len(results) > 0:
            result = results[0]
            
            if result.boxes is not None and len(result.boxes) > 0:
                timestamp = frame_count / fps
                
                for box in result.boxes:
                    # Get bounding box coordinates
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    
                    detection = {
                        'class': model.names[int(box.cls[0])],
                        'confidence': float(box.conf[0]),
                        'bbox_pixels': [
                            float(x1),
                            float(y1),
                            float(x2),
                            float(y2)
                        ],
                        'frame_id': frame_count,
                        'timestamp': float(timestamp)
                    }
                    detections.append(detection)
                    detection_count += 1
        
        frame_count += 1
        frames_processed += 1
        
        # Progress indicator
        if frames_processed % max(1, max_frames // 5 if max_frames else total_frames // 10) == 0:
            progress = (frames_processed / max_frames) * 100 if max_frames else (frame_count / total_frames) * 100
            print(f"  Processing: {progress:.1f}% ({frames_processed} frames processed, {detection_count} detections)")
    
    cap.release()
    
    print(f"  ✅ Inference complete")
    print(f"     Total Frames in Video: {frame_count}")
    print(f"     Frames Processed: {frames_processed}")
    print(f"     Detections: {detection_count}")
    
    print(f"\n[4/4] Saving detections...")
    
    # Save to JSON
    output_path = Path(output_json)
    with open(output_path, 'w') as f:
        json.dump(detections, f, indent=2)
    
    print(f"  ✅ Saved to: {output_path}")
    
    print("\n" + "="*70)
    print("✅ DETECTIONS EXTRACTED")
    print("="*70)
    print(f"\n📹 Video: {video_path.name}")
    print(f"🎯 Total Detections: {detection_count}")
    print(f"📊 Output: {output_path.name}")
    
    return detections


if __name__ == "__main__":
    # Example usage
    video_path = r"e:\Downloads\NORM0027.mp4"
    model_path = r"E:\Downloads\Telegram Desktop\dl_assignment_5 (2)\major\yolo_v12\runs\detect\train\weights\best.pt"
    
    detections = extract_detections_from_video(video_path, model_path)
    print(f"\nExtracted {len(detections)} detections from video")
