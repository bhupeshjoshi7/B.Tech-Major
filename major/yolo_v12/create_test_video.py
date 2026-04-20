"""
Generate a 20-frame test video from the main video
"""

import cv2
from pathlib import Path

def create_test_video(source_video, output_video, num_frames=20):
    """Extract first N frames and save as new video."""
    
    print(f"[1/3] Opening source video...")
    cap = cv2.VideoCapture(source_video)
    
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {source_video}")
    
    # Get video properties
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    print(f"  FPS: {fps}")
    print(f"  Resolution: {width}x{height}")
    
    # Create video writer
    print(f"\n[2/3] Writing {num_frames} frames...")
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_video, fourcc, fps, (width, height))
    
    frame_count = 0
    while frame_count < num_frames:
        ret, frame = cap.read()
        if not ret:
            break
        
        out.write(frame)
        frame_count += 1
        
        if frame_count % 5 == 0:
            print(f"  Written {frame_count}/{num_frames} frames")
    
    cap.release()
    out.release()
    
    print(f"\n[3/3] Test video created!")
    print(f"  ✅ {output_video}")
    print(f"  Frames: {frame_count}")
    print(f"  Duration: {frame_count/fps:.2f} seconds")

if __name__ == "__main__":
    source = r"e:\Downloads\NORM0027.mp4"
    output = Path(__file__).parent / "test_video_20frames.mp4"
    
    print("="*70)
    print("CREATE TEST VIDEO (20 frames)")
    print("="*70)
    
    create_test_video(source, str(output), num_frames=20)
    
    print("\n" + "="*70)
    print("✅ Test video ready!")
    print(f"   Upload this file: {output}")
    print("="*70)
