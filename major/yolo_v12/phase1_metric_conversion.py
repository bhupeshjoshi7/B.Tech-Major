"""
Phase 1: Metric Conversion
Convert YOLO detections from pixel coordinates to real-world metrics.
"""

import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from metric_conversion.metric_converter import MetricConverter
from metric_conversion.camera_calibrator import CameraCalibrator


def load_camera_params(config_path):
    """Load camera parameters from config file."""
    with open(config_path, 'r') as f:
        return json.load(f)


def process_detections_with_metrics(detections, metric_converter, output_path):
    """
    Convert all detections from pixels to metrics.
    
    Args:
        detections: List of detection dicts with bbox_pixels
        metric_converter: MetricConverter instance
        output_path: Path to save results
    """
    results = []
    valid_count = 0
    invalid_count = 0
    
    for detection in detections:
        # Get bounding box and class
        bbox_pixels = detection.get('bbox_pixels', detection.get('bbox'))
        defect_class = detection.get('class')
        confidence = detection.get('confidence', 0)
        frame_id = detection.get('frame_id', 0)
        timestamp = detection.get('timestamp', 0)
        
        # Convert to metrics
        metrics = metric_converter.pixel_bbox_to_metrics(bbox_pixels)
        
        # Merge results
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
    
    # Save to JSON
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)
    
    return results, valid_count, invalid_count


def main():
    """Main execution."""
    print("\n" + "="*70)
    print("ROADVISION PHASE 1: METRIC CONVERSION")
    print("="*70)
    
    # Load camera configuration
    config_path = Path(__file__).parent / "config" / "camera_params.json"
    with open(config_path, 'r') as f:
        camera_params = json.load(f)
    
    print(f"\n[1/4] Loading camera configuration...")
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
    print(f"   Focal length (x): {metric_converter.focal_length_x:.2f} px")
    print(f"   Focal length (y): {metric_converter.focal_length_y:.2f} px")
    
    # Initialize calibrator
    calibrator = CameraCalibrator(metric_converter)
    print(f"\n[2/4] Loading calibrator...")
    print(f"✅ Calibrator ready (using manual parameters)")
    
    # Test metric conversion with sample detections
    print(f"\n[3/4] Testing metric conversion...")
    
    # Simulate sample detections from YOLO
    sample_detections = [
        {
            'class': 'pothole',
            'confidence': 0.92,
            'bbox_pixels': [983, 691, 1069, 763],
            'frame_id': 245,
            'timestamp': 8.17
        },
        {
            'class': 'alligator_crack',
            'confidence': 0.88,
            'bbox_pixels': [450, 620, 650, 750],
            'frame_id': 245,
            'timestamp': 8.17
        },
        {
            'class': 'pothole',
            'confidence': 0.85,
            'bbox_pixels': [1200, 700, 1280, 780],
            'frame_id': 245,
            'timestamp': 8.17
        }
    ]
    
    print(f"\nSample Conversions:")
    print(f"{'Class':<15} {'Bbox (px)':<25} {'Width (m)':<10} {'Height (m)':<10} {'Area (m²)':<10} {'Valid':<6}")
    print("-" * 75)
    
    results = []
    for detection in sample_detections:
        bbox = detection['bbox_pixels']
        metrics = metric_converter.pixel_bbox_to_metrics(bbox)
        
        # Create result entry
        result = {
            'class': detection['class'],
            'confidence': detection['confidence'],
            'bbox_pixels': bbox,
            'width_m': metrics['width_m'],
            'height_m': metrics['height_m'],
            'area_sqm': metrics['area_sqm'],
            'ground_distance_m': metrics['ground_distance_m'],
            'frame_number': detection['frame_id'],
            'timestamp_sec': detection['timestamp'],
            'valid': metrics['valid']
        }
        results.append(result)
        
        # Print summary
        bbox_str = f"[{bbox[0]:.0f},{bbox[1]:.0f},{bbox[2]:.0f},{bbox[3]:.0f}]"
        print(f"{detection['class']:<15} {bbox_str:<25} {metrics['width_m']:<10.3f} {metrics['height_m']:<10.3f} {metrics['area_sqm']:<10.3f} {str(metrics['valid']):<6}")
    
    # Save results
    output_path = Path(__file__).parent / "detections_with_metrics.json"
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n[4/4] Saving results...")
    print(f"✅ Results saved to: detections_with_metrics.json")
    print(f"   Total detections: {len(results)}")
    print(f"   Valid detections: {sum(1 for r in results if r['valid'])}")
    print(f"   Total area affected: {sum(r['area_sqm'] for r in results):.2f} m²")
    
    print("\n" + "="*70)
    print("✅ PHASE 1: METRIC CONVERSION COMPLETE")
    print("="*70)
    print(f"\n📊 Output File: detections_with_metrics.json")
    print(f"   Location: {output_path}")
    print(f"\n✓ Ready for Phase 2: Cost Estimation")


if __name__ == "__main__":
    main()
