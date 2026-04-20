"""
RoadVision Master Control Script
Executes all phases in sequence with progress tracking.
"""

import subprocess
import sys
from pathlib import Path
import json


def print_header(phase_name, phase_num=None):
    """Print phase header."""
    print("\n" + "="*70)
    if phase_num:
        print(f"PHASE {phase_num}: {phase_name}")
    else:
        print(phase_name)
    print("="*70 + "\n")


def run_phase(script_name, phase_name, phase_num):
    """Run a phase script."""
    print_header(phase_name, phase_num)
    
    script_path = Path(__file__).parent / script_name
    if not script_path.exists():
        print(f"❌ Script not found: {script_path}")
        return False
    
    try:
        result = subprocess.run([sys.executable, str(script_path)], check=True)
        print(f"\n✅ {phase_name} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"\n❌ {phase_name} failed with error: {e}")
        return False
    except Exception as e:
        print(f"\n❌ Unexpected error in {phase_name}: {e}")
        return False


def generate_summary_report():
    """Generate a summary report of all outputs."""
    print_header("ROADVISION EXECUTION SUMMARY", None)
    
    base_path = Path(__file__).parent
    
    # Check Phase 1 output
    metrics_file = base_path / "detections_with_metrics.json"
    if metrics_file.exists():
        with open(metrics_file, 'r') as f:
            metrics = json.load(f)
        valid_count = sum(1 for m in metrics if m.get('valid'))
        total_area = sum(m.get('area_sqm', 0) for m in metrics)
        
        print("✅ PHASE 1: METRIC CONVERSION")
        print(f"   Output: detections_with_metrics.json")
        print(f"   Total detections: {len(metrics)}")
        print(f"   Valid detections: {valid_count}")
        print(f"   Total affected area: {total_area:.2f} m²")
    
    # Check Phase 2 output
    costs_file = base_path / "detections_with_costs.json"
    if costs_file.exists():
        with open(costs_file, 'r') as f:
            costs = json.load(f)
        total_cost = sum(c['cost_estimate']['total_cost'] for c in costs if c.get('success'))
        
        print("\n✅ PHASE 2: COST ESTIMATION")
        print(f"   Output: detections_with_costs.json")
        print(f"   Total repair cost: ₹{total_cost:,.0f}")
        print(f"   Estimates generated: {len([c for c in costs if c.get('success')])}")
    
    # Check Phase 3 output
    rqi_file = base_path / "rqi_segments.json"
    if rqi_file.exists():
        with open(rqi_file, 'r') as f:
            rqi_data = json.load(f)
        avg_rqi = sum(s.get('rqi_score', 0) for s in rqi_data) / len(rqi_data)
        
        print("\n✅ PHASE 3: RQI CALCULATION")
        print(f"   Output: rqi_segments.json, priority_segments.json")
        print(f"   Total segments: {len(rqi_data)}")
        print(f"   Average RQI: {avg_rqi:.1f}")
    
    print("\n" + "="*70)
    print("EXECUTION SUMMARY COMPLETE")
    print("="*70)


def main():
    """Main execution."""
    print_header("ROADVISION MASTER CONTROL", None)
    print("Executing all phases in sequence...\n")
    
    phases = [
        ("phase1_metric_conversion.py", "Metric Conversion", 1),
        ("phase2_cost_estimation.py", "Cost Estimation", 2),
        ("phase3_rqi_calculation.py", "RQI Calculation", 3),
        ("phase5_gps_sync.py", "GPS Synchronization", 5),
    ]
    
    completed = []
    failed = []
    
    for script, name, num in phases:
        if run_phase(script, name, num):
            completed.append(name)
        else:
            failed.append(name)
            # Don't continue if a phase fails
            break
    
    # Generate summary
    if completed:
        generate_summary_report()
    
    # Final status
    print("\n" + "="*70)
    print("FINAL STATUS")
    print("="*70)
    print(f"\n✅ Completed phases: {len(completed)}")
    for phase in completed:
        print(f"   ✓ {phase}")
    
    if failed:
        print(f"\n❌ Failed phases: {len(failed)}")
        for phase in failed:
            print(f"   ✗ {phase}")
        return 1
    else:
        print(f"\n🎉 All phases completed successfully!")
        print("\nNext steps:")
        print("  1. Review output files in current directory")
        print("  2. (Coming soon) Launch dashboard: streamlit run dashboard/app.py")
        return 0


if __name__ == "__main__":
    sys.exit(main())
