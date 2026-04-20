"""
Phase 3: Road Quality Index (RQI) Calculation
Calculate RQI for all segments and identify priority areas.
"""

import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from rqi.rqi_calculator import RQICalculator


def main():
    """Main execution."""
    print("\n" + "="*70)
    print("ROADVISION PHASE 3: ROAD QUALITY INDEX (RQI)")
    print("="*70)
    
    # Load detections with metrics
    metrics_path = Path(__file__).parent / "detections_with_metrics.json"
    
    if not metrics_path.exists():
        print(f"\n❌ Error: {metrics_path} not found")
        print("Please run phase1_metric_conversion.py first")
        return
    
    with open(metrics_path, 'r') as f:
        detections = json.load(f)
    
    # Filter valid detections
    valid_detections = [d for d in detections if d.get('valid', False)]
    
    print(f"\n[1/3] Loading detections with metrics...")
    print(f"✅ Found {len(valid_detections)} valid detections")
    
    # Initialize RQI calculator
    calculator = RQICalculator(segment_length=100)
    
    print(f"\n[2/3] Calculating RQI for segments...")
    segments = calculator.calculate_for_video(
        valid_detections,
        segment_duration_sec=10.0
    )
    
    print(f"✅ RQI calculated for {len(segments)} segments")
    
    # Get priority segments
    priority_segments = calculator.get_priority_segments(segments, top_n=10)
    
    # Save results
    output_segments_path = Path(__file__).parent / "rqi_segments.json"
    output_priority_path = Path(__file__).parent / "priority_segments.json"
    
    with open(output_segments_path, 'w') as f:
        json.dump(segments, f, indent=2)
    
    with open(output_priority_path, 'w') as f:
        json.dump(priority_segments, f, indent=2)
    
    print(f"\n[3/3] Saving results...")
    print(f"✅ Segment RQI saved to: rqi_segments.json")
    print(f"✅ Priority segments saved to: priority_segments.json")
    
    # Print summary statistics
    rqi_scores = [s['rqi_score'] for s in segments]
    avg_rqi = sum(rqi_scores) / len(rqi_scores) if rqi_scores else 0
    
    categories = {}
    for seg in segments:
        cat = seg['rqi_category']
        categories[cat] = categories.get(cat, 0) + 1
    
    print("\n" + "="*70)
    print("RQI SUMMARY")
    print("="*70)
    
    print(f"\nOverall Statistics:")
    print(f"  Average RQI: {avg_rqi:.1f}")
    print(f"  Best segment: {max(rqi_scores):.1f}")
    print(f"  Worst segment: {min(rqi_scores):.1f}")
    
    print(f"\nDistribution by Category:")
    total_segments = len(segments)
    for cat in ['Excellent', 'Good', 'Fair', 'Poor', 'Failed']:
        count = categories.get(cat, 0)
        pct = (count / total_segments * 100) if total_segments > 0 else 0
        print(f"  {cat}: {count} segments ({pct:.1f}%)")
    
    print(f"\nTop Priority Segments (Urgent Repair Needed):")
    for seg in priority_segments[:5]:
        print(f"  Segment {seg['segment_id']} ({seg['start_time_sec']:.0f}-{seg['end_time_sec']:.0f}s): "
              f"RQI {seg['rqi_score']:.1f} ({seg['rqi_category']}) - {seg['defect_count']} defects")
    
    print("\n" + "="*70)
    print("✅ PHASE 3: RQI CALCULATION COMPLETE")
    print("="*70)
    print(f"\n✓ Ready for Phase 4: Interactive Dashboard")


if __name__ == "__main__":
    main()
