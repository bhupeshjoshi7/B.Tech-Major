"""
RoadVision Master Execution Script
Runs all 5 phases with detailed output and reporting.
"""

import subprocess
import sys
import json
from pathlib import Path
from datetime import datetime


def print_header(text, width=70):
    """Print formatted header."""
    print("\n" + "="*width)
    print(text.center(width))
    print("="*width + "\n")


def print_step(step_num, step_name):
    """Print step indicator."""
    print(f"\n📌 STEP {step_num}: {step_name}")
    print("-" * 70)


def run_phase(script_name, phase_name, phase_num):
    """Run a phase script and return success status."""
    print_step(phase_num, phase_name)
    
    script_path = Path(__file__).parent / script_name
    if not script_path.exists():
        print(f"❌ Script not found: {script_path}")
        return False
    
    try:
        result = subprocess.run(
            [sys.executable, str(script_path)],
            check=True,
            capture_output=False
        )
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Phase failed with error code {e.returncode}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


def generate_summary_report():
    """Generate detailed summary report."""
    base_path = Path(__file__).parent
    
    print_header("ROADVISION EXECUTION SUMMARY", 70)
    
    report = {
        'timestamp': datetime.now().isoformat(),
        'phases_completed': [],
        'output_files': [],
        'statistics': {}
    }
    
    # Phase 1: Metrics
    metrics_file = base_path / "detections_with_metrics.json"
    if metrics_file.exists():
        with open(metrics_file, 'r') as f:
            metrics = json.load(f)
        
        valid_count = sum(1 for m in metrics if m.get('valid'))
        total_area = sum(m.get('area_sqm', 0) for m in metrics)
        
        report['phases_completed'].append('Phase 1: Metric Conversion ✅')
        report['output_files'].append('detections_with_metrics.json')
        report['statistics']['valid_detections'] = valid_count
        report['statistics']['total_area_sqm'] = round(total_area, 2)
        
        print("✅ PHASE 1: METRIC CONVERSION")
        print(f"   Output: detections_with_metrics.json")
        print(f"   ├─ Total detections: {len(metrics)}")
        print(f"   ├─ Valid detections: {valid_count}")
        print(f"   └─ Total area affected: {total_area:.2f} m²")
    
    # Phase 2: Costs
    costs_file = base_path / "detections_with_costs.json"
    if costs_file.exists():
        with open(costs_file, 'r') as f:
            costs = json.load(f)
        
        total_cost = sum(
            c['cost_estimate']['total_cost'] 
            for c in costs if c.get('success')
        )
        
        report['phases_completed'].append('Phase 2: Cost Estimation ✅')
        report['output_files'].append('detections_with_costs.json')
        report['statistics']['total_repair_cost'] = round(total_cost, 2)
        
        print("\n✅ PHASE 2: COST ESTIMATION")
        print(f"   Output: detections_with_costs.json")
        print(f"   ├─ Total repair cost: ₹{total_cost:,.2f}")
        print(f"   └─ Cost estimates: {len([c for c in costs if c.get('success')])}")
    
    # Phase 3: RQI
    rqi_file = base_path / "rqi_segments.json"
    if rqi_file.exists():
        with open(rqi_file, 'r') as f:
            rqi_data = json.load(f)
        
        avg_rqi = sum(s.get('rqi_score', 0) for s in rqi_data) / len(rqi_data) if rqi_data else 0
        
        report['phases_completed'].append('Phase 3: RQI Calculation ✅')
        report['output_files'].append('rqi_segments.json')
        report['output_files'].append('priority_segments.json')
        report['statistics']['avg_rqi'] = round(avg_rqi, 1)
        report['statistics']['total_segments'] = len(rqi_data)
        
        print("\n✅ PHASE 3: RQI CALCULATION")
        print(f"   Outputs:")
        print(f"   ├─ rqi_segments.json")
        print(f"   ├─ priority_segments.json")
        print(f"   ├─ Total segments: {len(rqi_data)}")
        print(f"   └─ Average RQI: {avg_rqi:.1f}")
    
    # Phase 5: GPS
    gps_file = base_path / "detections_with_gps.json"
    if gps_file.exists():
        with open(gps_file, 'r') as f:
            gps_data = json.load(f)
        
        report['phases_completed'].append('Phase 5: GPS Synchronization ✅')
        report['output_files'].append('detections_with_gps.json')
        
        print("\n✅ PHASE 5: GPS SYNCHRONIZATION")
        print(f"   Output: detections_with_gps.json")
        print(f"   └─ Detections with GPS: {len(gps_data)}")
    
    # Summary statistics
    print("\n" + "-" * 70)
    print("OVERALL STATISTICS")
    print("-" * 70)
    
    if report['statistics']:
        for key, value in report['statistics'].items():
            key_display = key.replace('_', ' ').title()
            print(f"  {key_display}: {value}")
    
    print("\n" + "-" * 70)
    print("OUTPUT FILES GENERATED")
    print("-" * 70)
    
    for file in report['output_files']:
        file_path = base_path / file
        if file_path.exists():
            size_kb = file_path.stat().st_size / 1024
            print(f"  ✓ {file:<35} ({size_kb:.1f} KB)")
    
    return report


def main():
    """Main execution."""
    start_time = datetime.now()
    
    print_header("ROADVISION: COMPLETE PIPELINE EXECUTION", 70)
    print("Executing all phases in sequence...")
    print(f"Start time: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Define all phases
    phases = [
        ("phase1_metric_conversion.py", "Metric Conversion", 1),
        ("phase2_cost_estimation.py", "Cost Estimation", 2),
        ("phase3_rqi_calculation.py", "RQI Calculation", 3),
        ("phase5_gps_sync.py", "GPS Synchronization", 5),
    ]
    
    completed = []
    failed = []
    
    # Execute phases
    for script, name, num in phases:
        if run_phase(script, name, num):
            completed.append(name)
            print(f"\n✅ {name} completed successfully")
        else:
            failed.append(name)
            print(f"\n❌ {name} failed")
            # Don't continue if a required phase fails
            if num <= 3:  # Phases 1-3 are critical
                break
    
    # Generate summary
    if completed:
        summary = generate_summary_report()
    
    # Final report
    print_header("FINAL EXECUTION REPORT", 70)
    
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()
    
    print(f"Start time: {start_time.strftime('%H:%M:%S')}")
    print(f"End time:   {end_time.strftime('%H:%M:%S')}")
    print(f"Duration:   {duration:.1f} seconds ({duration/60:.1f} minutes)")
    
    print("\n" + "-" * 70)
    print("PHASES COMPLETED")
    print("-" * 70)
    
    for phase in completed:
        print(f"  ✅ {phase}")
    
    if failed:
        print("\n" + "-" * 70)
        print("PHASES FAILED")
        print("-" * 70)
        for phase in failed:
            print(f"  ❌ {phase}")
    
    # Next steps
    print("\n" + "="*70)
    
    if len(completed) >= 3:
        print("🎉 SYSTEM READY FOR VISUALIZATION")
        print("="*70)
        print("\nNext steps:")
        print("\n1. Launch the Dashboard:")
        print("   Option A (Batch file):")
        print("     launch_dashboard.bat")
        print("\n   Option B (Command line):")
        print("     streamlit run src/dashboard/app.py")
        print("\n2. Dashboard will open at: http://localhost:8501")
        print("\n3. Available Views:")
        print("   📊 Overview     - Key statistics")
        print("   📍 Map View     - Geospatial visualization")
        print("   📈 Analytics    - Detailed charts")
        print("   🎯 Priorities   - Top segments for repair")
        print("   📋 Details      - Full inspection report")
        
        return 0
    else:
        print("❌ EXECUTION INCOMPLETE")
        print("="*70)
        print("\nPlease fix the errors above and rerun.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
