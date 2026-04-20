"""
Phase 5: GPS Synchronization (Optional)
Synchronize detections with GPS coordinates.
"""

import json
import sys
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from gps.gps_sync import SimulatedGPSSynchronizer


def main():
    """Main execution."""
    print("\n" + "="*70)
    print("ROADVISION PHASE 5: GPS SYNCHRONIZATION (OPTIONAL)")
    print("="*70)
    
    # Load detections with metrics
    metrics_path = Path(__file__).parent / "detections_with_metrics.json"
    
    if not metrics_path.exists():
        print(f"\n❌ Error: {metrics_path} not found")
        print("Please run phase1_metric_conversion.py first")
        return
    
    with open(metrics_path, 'r') as f:
        detections = json.load(f)
    
    valid_detections = [d for d in detections if d.get('valid', False)]
    
    print(f"\n[1/3] Loading detections with metrics...")
    print(f"✅ Found {len(valid_detections)} valid detections")
    
    # Initialize GPS synchronizer (simulated - no GPX file needed)
    print(f"\n[2/3] Initializing GPS synchronizer...")
    synchronizer = SimulatedGPSSynchronizer(
        start_latitude=30.7333,   # Chandigarh
        start_longitude=76.7794
    )
    print(f"✅ Simulated GPS synchronizer initialized")
    print(f"   Start: 30.7333°N, 76.7794°E (Chandigarh)")
    print(f"   (Using simulated coordinates - no GPX file needed)")
    
    # Synchronize detections
    print(f"\n[3/3] Synchronizing detections with GPS...")
    synced_detections = synchronizer.sync_all_detections(valid_detections)
    
    # Save results
    output_path = Path(__file__).parent / "detections_with_gps.json"
    with open(output_path, 'w') as f:
        json.dump(synced_detections, f, indent=2)
    
    print(f"✅ GPS synchronized detections saved to: detections_with_gps.json")
    
    # Print summary
    print("\n" + "="*70)
    print("GPS SYNCHRONIZATION SUMMARY")
    print("="*70)
    
    print(f"\nTotal detections processed: {len(synced_detections)}")
    synchronized = sum(1 for d in synced_detections if d.get('gps_synchronized', False))
    print(f"Successfully synchronized: {synchronized}")
    
    # Sample output
    print(f"\nSample Synchronized Detections:")
    print(f"{'DefectType':<15} {'Timestamp':<10} {'Latitude':<12} {'Longitude':<12} {'Elevation':<10}")
    print("-" * 60)
    
    for det in synced_detections[:5]:
        lat = det.get('gps_latitude', 'N/A')
        lon = det.get('gps_longitude', 'N/A')
        elev = det.get('gps_elevation', 'N/A')
        
        if isinstance(lat, (int, float)):
            lat = f"{lat:.6f}"
        if isinstance(lon, (int, float)):
            lon = f"{lon:.6f}"
        if isinstance(elev, (int, float)):
            elev = f"{elev:.1f}m"
        
        print(f"{det['class']:<15} {det['timestamp_sec']:<10.2f} {str(lat):<12} {str(lon):<12} {str(elev):<10}")
    
    print("\n" + "="*70)
    print("✅ PHASE 5: GPS SYNCHRONIZATION COMPLETE")
    print("="*70)
    print(f"\n📊 Output File: detections_with_gps.json")
    print(f"   Total detections with GPS: {len(synced_detections)}")
    print(f"\n💡 Note: Using simulated GPS coordinates.")
    print(f"   To use real GPS data, provide a GPX file and modify the script.")
    print(f"\n✓ All phases complete! Launch dashboard:")
    print(f"   streamlit run src/dashboard/app.py")


if __name__ == "__main__":
    main()
