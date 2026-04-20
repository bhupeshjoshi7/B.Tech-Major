"""
ROADVISION: Complete End-to-End Video Processing Pipeline
Processes video → YOLO detections → Metric conversion → Cost estimation → RQI → GPS → Dashboard
"""

import json
import sys
import os
from pathlib import Path
import subprocess

# Set OpenRouter API key
os.environ['OPENROUTER_API_KEY'] = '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'

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from metric_conversion.metric_converter import MetricConverter
from metric_conversion.camera_calibrator import CameraCalibrator


def run_phase(script_name, phase_name, phase_num):
    """Run a phase script."""
    script_path = Path(__file__).parent / script_name
    
    print(f"\n{'='*70}")
    print(f"PHASE {phase_num}: {phase_name}")
    print(f"{'='*70}")
    
    try:
        result = subprocess.run(
            [sys.executable, str(script_path)],
            check=True,
            cwd=Path(__file__).parent
        )
        print(f"✅ {phase_name} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {phase_name} failed with error code {e.returncode}")
        return False
    except Exception as e:
        print(f"❌ {phase_name} failed: {e}")
        return False


def extract_video_detections(max_frames=100, frame_skip=1):
    """Extract YOLO detections from video for specified number of frames."""
    from video_processor import extract_detections_from_video
    
    video_path = r"e:\Downloads\NORM0027.mp4"
    model_path = r"E:\Downloads\Telegram Desktop\dl_assignment_5 (2)\major\yolo_v12\runs\detect\train\weights\best.pt"
    output_path = Path(__file__).parent / "video_detections.json"
    
    print(f"\n{'='*70}")
    print(f"VIDEO EXTRACTION: Extract detections from video ({max_frames} frames, frame_skip={frame_skip})")
    print(f"{'='*70}")
    
    try:
        detections = extract_detections_from_video(
            video_path=video_path,
            model_path=model_path,
            output_json=str(output_path),
            max_frames=max_frames,
            frame_skip=frame_skip
        )
        print(f"✅ Video extraction completed: {len(detections)} detections from {max_frames} frames")
        return True, detections
    except Exception as e:
        print(f"❌ Video extraction failed: {e}")
        return False, []


def process_video_detections_phase1(detections):
    """Convert video detections to metrics (Phase 1)."""
    print(f"\n{'='*70}")
    print(f"PHASE 1: Metric Conversion")
    print(f"{'='*70}")
    
    # Load camera configuration
    config_path = Path(__file__).parent / "config" / "camera_params.json"
    with open(config_path, 'r') as f:
        camera_params = json.load(f)
    
    print(f"\n[1/3] Loading camera configuration...")
    print(f"  Camera Height: {camera_params['camera_height']}m")
    print(f"  Tilt Angle: {camera_params['tilt_angle']}°")
    print(f"  Horizontal FOV: {camera_params['fov_horizontal']}°")
    
    # Initialize metric converter
    metric_converter = MetricConverter(
        camera_height=camera_params['camera_height'],
        tilt_angle=camera_params['tilt_angle'],
        fov_horizontal=camera_params['fov_horizontal'],
        fov_vertical=camera_params['fov_vertical'],
        frame_width=camera_params['frame_width'],
        frame_height=camera_params['frame_height']
    )
    
    print(f"✅ Metric converter initialized")
    
    print(f"\n[2/3] Converting YOLO detections to metrics...")
    
    results = []
    valid_count = 0
    invalid_count = 0
    
    # Group by frame for segment analysis
    frames_with_detections = {}
    
    for idx, detection in enumerate(detections):
        bbox_pixels = detection.get('bbox_pixels')
        defect_class = detection.get('class')
        confidence = detection.get('confidence', 0)
        frame_id = detection.get('frame_id', 0)
        timestamp = detection.get('timestamp', 0)
        
        # Convert to metrics
        metrics = metric_converter.pixel_bbox_to_metrics(bbox_pixels)
        
        # Track which frames have detections
        if frame_id not in frames_with_detections:
            frames_with_detections[frame_id] = 0
        frames_with_detections[frame_id] += 1
        
        # Create result entry
        result = {
            'class': defect_class,
            'confidence': float(confidence),
            'bbox_pixels': bbox_pixels,
            'width_m': metrics['width_m'],
            'height_m': metrics['height_m'],
            'area_sqm': metrics['area_sqm'],
            'ground_distance_m': metrics['ground_distance_m'],
            'frame_number': frame_id,
            'timestamp_sec': timestamp,
            'valid': metrics['valid']
        }
        results.append(result)
        
        if metrics['valid']:
            valid_count += 1
        else:
            invalid_count += 1
        
        if idx > 0 and idx % max(1, len(detections) // 5) == 0:
            print(f"  Processed: {idx}/{len(detections)} detections...")
    
    # Save results
    output_path = Path(__file__).parent / "detections_with_metrics.json"
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n[3/3] Saving results...")
    print(f"✅ Results saved to: detections_with_metrics.json")
    print(f"   Total detections: {len(results)}")
    print(f"   Valid detections: {valid_count}")
    print(f"   Invalid detections: {invalid_count}")
    print(f"   Total area affected: {sum(r['area_sqm'] for r in results):.2f} m²")
    print(f"   Frames with detections: {len(frames_with_detections)}")
    
    print(f"\n✅ PHASE 1: METRIC CONVERSION COMPLETE")
    
    return True, results


def main():
    """Main execution."""
    print("\n" + "="*80)
    print(" "*15 + "🚗 ROADVISION: END-TO-END VIDEO PROCESSING PIPELINE")
    print("="*80)
    print("\nProcessing: e:\\Downloads\\NORM0027.mp4")
    print("Model: best.pt (YOLO)")
    print("API: OpenRouter")
    
    # Step 1: Extract video detections (100 frames)
    print(f"\n{'-'*80}")
    print("STEP 1: VIDEO EXTRACTION (100 FRAMES)")
    print(f"{'-'*80}")
    
    success, video_detections = extract_video_detections(max_frames=100, frame_skip=1)
    
    if not success or len(video_detections) == 0:
        print("\n❌ No detections extracted from video. Aborting pipeline.")
        return
    
    # Step 2: Phase 1 - Metric Conversion
    print(f"\n{'-'*80}")
    print("STEP 2: PHASE 1 - METRIC CONVERSION")
    print(f"{'-'*80}")
    
    success, phase1_results = process_video_detections_phase1(video_detections)
    
    if not success:
        print("\n❌ Phase 1 failed. Aborting pipeline.")
        return
    
    # Step 3: Phase 2 - Cost Estimation
    print(f"\n{'-'*80}")
    print("STEP 3: PHASE 2 - COST ESTIMATION")
    print(f"{'-'*80}")
    
    if not run_phase("phase2_cost_estimation.py", "Cost Estimation", 2):
        print("⚠️  Phase 2 failed. Continuing with pipeline...")
    
    # Step 4: Phase 3 - RQI Calculation
    print(f"\n{'-'*80}")
    print("STEP 4: PHASE 3 - RQI CALCULATION")
    print(f"{'-'*80}")
    
    if not run_phase("phase3_rqi_calculation.py", "RQI Calculation", 3):
        print("⚠️  Phase 3 failed. Continuing with pipeline...")
    
    # Step 5: Phase 5 - GPS Synchronization
    print(f"\n{'-'*80}")
    print("STEP 5: PHASE 5 - GPS SYNCHRONIZATION")
    print(f"{'-'*80}")
    
    if not run_phase("phase5_gps_sync.py", "GPS Synchronization", 5):
        print("⚠️  Phase 5 failed. Continuing with pipeline...")
    
    # Step 6: Summary
    print(f"\n{'='*80}")
    print(" "*20 + "PIPELINE EXECUTION SUMMARY")
    print(f"{'='*80}")
    
    # Check which output files exist
    output_files = {
        'detections_with_metrics.json': 'Phase 1: Metric Conversion',
        'detections_with_costs.json': 'Phase 2: Cost Estimation',
        'rqi_segments.json': 'Phase 3: RQI Calculation',
        'detections_with_gps.json': 'Phase 5: GPS Synchronization'
    }
    
    print("\n📊 Generated Output Files:")
    for filename, description in output_files.items():
        filepath = Path(__file__).parent / filename
        if filepath.exists():
            size = filepath.stat().st_size
            print(f"  ✅ {filename:<35} ({size:,} bytes) - {description}")
        else:
            print(f"  ❌ {filename:<35} - NOT FOUND")
    
    print(f"\n{'='*80}")
    print("✅ PIPELINE COMPLETE!")
    print(f"{'='*80}")
    
    print("\nNext steps:")
    print("  1. Review the generated JSON files")
    print("  2. Launch the dashboard:")
    print("     streamlit run src/dashboard/app.py")
    print("  3. Or use: launch_dashboard.bat")
    
    # Ask if user wants to launch dashboard
    print(f"\n{'='*80}")
    print("Launching dashboard...")
    print(f"{'='*80}")
    
    try:
        # Try to launch streamlit dashboard
        dashboard_script = Path(__file__).parent / "src" / "dashboard" / "app.py"
        if dashboard_script.exists():
            print(f"\n🚀 Starting Streamlit dashboard...")
            print(f"   Navigate to: http://localhost:8501")
            subprocess.Popen(
                [sys.executable, "-m", "streamlit", "run", str(dashboard_script)],
                cwd=Path(__file__).parent
            )
            print(f"   Dashboard starting in background...")
        else:
            print(f"⚠️  Dashboard script not found: {dashboard_script}")
    except Exception as e:
        print(f"⚠️  Could not launch dashboard: {e}")
        print(f"   Manual launch: streamlit run src/dashboard/app.py")


if __name__ == "__main__":
    main()
