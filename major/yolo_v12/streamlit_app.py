"""
RoadVision End-to-End Processing App with Streamlit
Upload video → Process 10 frames → Show results
"""

import streamlit as st
import json
import tempfile
import os
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from metric_conversion.metric_converter import MetricConverter
from metric_conversion.camera_calibrator import CameraCalibrator
from video_processor import extract_detections_from_video
import plotly.graph_objects as go
from collections import defaultdict

# ========================================
# PAGE CONFIG
# ========================================
st.set_page_config(
    page_title="RoadVision - Road Defect Detection",
    page_icon="🛣️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main {
        padding: 20px;
    }
    .stMetric {
        background-color: #f0f2f6;
        padding: 10px;
        border-radius: 5px;
    }
</style>
""", unsafe_allow_html=True)

# ========================================
# SIDEBAR
# ========================================
st.sidebar.title("🛣️ RoadVision")
st.sidebar.markdown("---")
st.sidebar.markdown("### Configuration")

# Model path
model_path = st.sidebar.text_input(
    "YOLO Model Path",
    r"E:\Downloads\Telegram Desktop\dl_assignment_5 (2)\major\yolo_v12\runs\detect\train\weights\best.pt"
)

# Camera parameters
st.sidebar.markdown("### Camera Parameters")
camera_height = st.sidebar.slider("Camera Height (m)", 0.5, 3.0, 1.5, 0.1)
tilt_angle = st.sidebar.slider("Tilt Angle (°)", 0.0, 45.0, 15.0, 1.0)
fov_horizontal = st.sidebar.slider("FOV Horizontal (°)", 30.0, 180.0, 90.0, 5.0)

# Frames to process
frames_to_process = st.sidebar.slider("Frames to Process", 5, 50, 10)

st.sidebar.markdown("---")
st.sidebar.markdown("Made with ❤️ | RoadVision 2026")

# ========================================
# MAIN CONTENT
# ========================================
st.title("🛣️ RoadVision: End-to-End Road Defect Detection")
st.markdown("Upload a video, process it through our AI pipeline, and get maintenance insights.")

# Create tabs
tab1, tab2, tab3, tab4 = st.tabs(["📹 Upload & Process", "📊 Results", "🎯 Analysis", "📍 Map"])

# ========================================
# TAB 1: UPLOAD & PROCESS
# ========================================
with tab1:
    st.header("Step 1: Upload Video")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        uploaded_file = st.file_uploader(
            "Choose a video file",
            type=["mp4", "avi", "mov", "mkv"],
            help="Upload a road video for processing"
        )
    
    with col2:
        st.info(f"📊 Will process {frames_to_process} frames")
    
    if uploaded_file is not None:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp_file:
            tmp_file.write(uploaded_file.read())
            temp_video_path = tmp_file.name
        
        st.success(f"✅ Video uploaded: {uploaded_file.name}")
        st.markdown(f"**File size:** {uploaded_file.size / 1024 / 1024:.2f} MB")
        
        # Process button
        if st.button("🚀 Start Processing", use_container_width=True):
            st.info("⏳ Processing video... This may take a few minutes...")
            
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            try:
                # ========================
                # VIDEO EXTRACTION
                # ========================
                status_text.text("📹 Step 1/5: Extracting detections from video...")
                progress_bar.progress(20)
                
                # Create temporary output file
                with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                    temp_json = f.name
                
                detections = extract_detections_from_video(
                    video_path=temp_video_path,
                    model_path=model_path,
                    output_json=temp_json,
                    max_frames=frames_to_process,
                    frame_skip=1
                )
                
                st.success(f"✅ Extracted {len(detections)} detections")
                
                if len(detections) == 0:
                    st.warning("⚠️ No defects detected in this video")
                else:
                    # ========================
                    # PHASE 1: METRIC CONVERSION
                    # ========================
                    status_text.text("📊 Step 2/5: Converting pixels to metrics...")
                    progress_bar.progress(40)
                    
                    metric_converter = MetricConverter(
                        camera_height=camera_height,
                        tilt_angle=tilt_angle,
                        fov_horizontal=fov_horizontal,
                        fov_vertical=60.0,
                        frame_width=1920,
                        frame_height=1080
                    )
                    
                    metrics_results = []
                    for detection in detections:
                        bbox = detection.get('bbox_pixels', [0, 0, 10, 10])
                        metrics = metric_converter.pixel_bbox_to_metrics(bbox)
                        
                        result = {
                            'class': detection.get('class', 'Unknown'),
                            'confidence': detection.get('confidence', 0),
                            'bbox_pixels': bbox,
                            'width_m': metrics['width_m'],
                            'height_m': metrics['height_m'],
                            'area_sqm': metrics['area_sqm'],
                            'ground_distance_m': metrics['ground_distance_m'],
                            'timestamp_sec': detection.get('timestamp_sec', 0),
                            'valid': metrics['valid']
                        }
                        metrics_results.append(result)
                    
                    st.success(f"✅ Converted {len(metrics_results)} detections to metrics")
                    
                    # ========================
                    # PHASE 2: COST ESTIMATION
                    # ========================
                    status_text.text("💰 Step 3/5: Estimating repair costs...")
                    progress_bar.progress(60)
                    
                    # Fallback cost rates (no API needed)
                    FALLBACK_RATES = {
                        'Alligator Crack': {'low': 800, 'medium': 1500, 'high': 2500},
                        'Pothole': {'low': 1500, 'medium': 2500, 'high': 4000},
                        'Crack/L-H': {'low': 600, 'medium': 1200, 'high': 2000},
                        'Road': {'low': 200, 'medium': 400, 'high': 800},
                        'Patch': {'low': 1000, 'medium': 1800, 'high': 3000},
                    }
                    
                    costs_results = []
                    for metric in metrics_results:
                        defect_type = metric['class']
                        area = metric['area_sqm']
                        
                        # Determine severity
                        if area < 0.2:
                            severity = 'low'
                            base_rate = FALLBACK_RATES.get(defect_type, {'low': 500})['low']
                        elif area < 0.5:
                            severity = 'medium'
                            base_rate = FALLBACK_RATES.get(defect_type, {'medium': 1000})['medium']
                        else:
                            severity = 'high'
                            base_rate = FALLBACK_RATES.get(defect_type, {'high': 2000})['high']
                        
                        repair_cost = base_rate * area
                        
                        cost_result = {
                            'class': defect_type,
                            'area_sqm': area,
                            'severity': severity,
                            'repair_cost': repair_cost,
                            'timestamp_sec': metric['timestamp_sec']
                        }
                        costs_results.append(cost_result)
                    
                    st.success(f"✅ Estimated costs for {len(costs_results)} defects")
                    
                    # ========================
                    # PHASE 3: RQI CALCULATION
                    # ========================
                    status_text.text("🎯 Step 4/5: Calculating Road Quality Index...")
                    progress_bar.progress(75)
                    
                    SEVERITY_WEIGHTS = {
                        'Alligator Crack': 10.0,
                        'Pothole': 10.0,
                        'Crack/L-H': 5.0,
                        'Road': 3.0,
                        'Patch': 2.0,
                    }
                    
                    # Calculate RQI by segment (10-second segments)
                    rqi_by_segment = defaultdict(lambda: {'count': 0, 'severity': 0, 'area': 0})
                    
                    for cost in costs_results:
                        timestamp = cost['timestamp_sec']
                        segment = int(timestamp // 10)
                        
                        severity_weight = SEVERITY_WEIGHTS.get(cost['class'], 1.0)
                        rqi_by_segment[segment]['count'] += 1
                        rqi_by_segment[segment]['severity'] += severity_weight
                        rqi_by_segment[segment]['area'] += cost['area_sqm']
                    
                    rqi_scores = {}
                    for segment, data in rqi_by_segment.items():
                        # RQI formula: 100 - (defect_count * 2) - (area * 10) - (severity * 0.5)
                        rqi = max(0, 100 - (data['count'] * 2) - (data['area'] * 10) - (data['severity'] * 0.5))
                        rqi_scores[segment] = rqi
                    
                    st.success(f"✅ Calculated RQI for {len(rqi_scores)} segments")
                    
                    # ========================
                    # PHASE 5: GPS SYNC
                    # ========================
                    status_text.text("📍 Step 5/5: Synchronizing GPS coordinates...")
                    progress_bar.progress(90)
                    
                    # Simulated GPS (Chandigarh, India)
                    base_lat = 30.7333
                    base_lon = 76.7794
                    
                    gps_results = []
                    for cost in costs_results:
                        timestamp = cost['timestamp_sec']
                        # Simple GPS movement simulation
                        lat = base_lat + (timestamp * 0.00001)  # Small change per second
                        lon = base_lon + (timestamp * 0.000015)
                        
                        gps_result = {
                            'class': cost['class'],
                            'latitude': lat,
                            'longitude': lon,
                            'elevation': 100.0 + (timestamp * 0.1),
                            'timestamp_sec': timestamp
                        }
                        gps_results.append(gps_result)
                    
                    st.success(f"✅ Synchronized {len(gps_results)} detections with GPS")
                    
                    # ========================
                    # SAVE RESULTS TO SESSION
                    # ========================
                    progress_bar.progress(100)
                    status_text.text("✅ Processing complete!")
                    
                    # Store in session state
                    st.session_state.metrics = metrics_results
                    st.session_state.costs = costs_results
                    st.session_state.rqi = rqi_scores
                    st.session_state.gps = gps_results
                    st.session_state.processed = True
                    
                    st.balloons()
                    st.success("✅ Video processed successfully!")
                    
            except Exception as e:
                st.error(f"❌ Error: {e}")
                import traceback
                st.error(traceback.format_exc())
            
            finally:
                # Clean up temporary files
                if os.path.exists(temp_video_path):
                    os.remove(temp_video_path)
                if 'temp_json' in locals() and os.path.exists(temp_json):
                    os.remove(temp_json)

# ========================================
# TAB 2: RESULTS
# ========================================
with tab2:
    st.header("📊 Processing Results")
    
    if not st.session_state.get('processed', False):
        st.info("👈 Upload and process a video first to see results")
    else:
        # Summary cards
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Detections", len(st.session_state.metrics))
        
        with col2:
            total_area = sum(m['area_sqm'] for m in st.session_state.metrics)
            st.metric("Area Affected", f"{total_area:.2f} m²")
        
        with col3:
            total_cost = sum(c['repair_cost'] for c in st.session_state.costs)
            st.metric("Est. Repair Cost", f"₹{total_cost:.0f}")
        
        with col4:
            avg_rqi = sum(st.session_state.rqi.values()) / len(st.session_state.rqi) if st.session_state.rqi else 0
            st.metric("Avg RQI", f"{avg_rqi:.1f}")
        
        st.markdown("---")
        
        # Defect table
        st.subheader("Detected Defects")
        
        # Create HTML table instead of dataframe
        html_table = "<table style='width:100%; border-collapse: collapse;'>"
        html_table += "<tr style='background: #f0f2f6;'>"
        html_table += "<th style='padding: 10px; text-align: left; border: 1px solid #ddd;'>#</th>"
        html_table += "<th style='padding: 10px; text-align: left; border: 1px solid #ddd;'>Type</th>"
        html_table += "<th style='padding: 10px; text-align: right; border: 1px solid #ddd;'>Area (m²)</th>"
        html_table += "<th style='padding: 10px; text-align: right; border: 1px solid #ddd;'>Width (m)</th>"
        html_table += "<th style='padding: 10px; text-align: right; border: 1px solid #ddd;'>Height (m)</th>"
        html_table += "<th style='padding: 10px; text-align: left; border: 1px solid #ddd;'>Severity</th>"
        html_table += "<th style='padding: 10px; text-align: right; border: 1px solid #ddd;'>Cost (₹)</th>"
        html_table += "<th style='padding: 10px; text-align: right; border: 1px solid #ddd;'>Confidence</th>"
        html_table += "</tr>"
        
        for i, (metric, cost) in enumerate(zip(st.session_state.metrics, st.session_state.costs)):
            html_table += f"<tr>"
            html_table += f"<td style='padding: 8px; border: 1px solid #ddd;'>{i+1}</td>"
            html_table += f"<td style='padding: 8px; border: 1px solid #ddd;'>{metric['class']}</td>"
            html_table += f"<td style='padding: 8px; text-align: right; border: 1px solid #ddd;'>{metric['area_sqm']:.3f}</td>"
            html_table += f"<td style='padding: 8px; text-align: right; border: 1px solid #ddd;'>{metric['width_m']:.2f}</td>"
            html_table += f"<td style='padding: 8px; text-align: right; border: 1px solid #ddd;'>{metric['height_m']:.2f}</td>"
            html_table += f"<td style='padding: 8px; border: 1px solid #ddd;'>{cost['severity'].upper()}</td>"
            html_table += f"<td style='padding: 8px; text-align: right; border: 1px solid #ddd;'>₹{cost['repair_cost']:.0f}</td>"
            html_table += f"<td style='padding: 8px; text-align: right; border: 1px solid #ddd;'>{metric['confidence']:.1%}</td>"
            html_table += f"</tr>"
        
        html_table += "</table>"
        st.markdown(html_table, unsafe_allow_html=True)
        
        # Download JSON results
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.download_button(
                "📥 Download Metrics JSON",
                json.dumps(st.session_state.metrics, indent=2),
                "metrics.json",
                "application/json"
            )
        
        with col2:
            st.download_button(
                "📥 Download Costs JSON",
                json.dumps(st.session_state.costs, indent=2),
                "costs.json",
                "application/json"
            )
        
        with col3:
            st.download_button(
                "📥 Download GPS JSON",
                json.dumps(st.session_state.gps, indent=2),
                "gps.json",
                "application/json"
            )

# ========================================
# TAB 3: ANALYSIS
# ========================================
with tab3:
    st.header("📈 Analysis & Charts")
    
    if not st.session_state.get('processed', False):
        st.info("👈 Upload and process a video first to see analysis")
    else:
        col1, col2 = st.columns(2)
        
        # Chart 1: Defect distribution
        with col1:
            defect_counts = defaultdict(int)
            for metric in st.session_state.metrics:
                defect_counts[metric['class']] += 1
            
            fig1 = go.Figure(data=[go.Pie(
                labels=list(defect_counts.keys()),
                values=list(defect_counts.values()),
                marker=dict(colors=['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8'])
            )])
            fig1.update_layout(title="Defect Distribution", height=400)
            st.plotly_chart(fig1, use_container_width=True)
        
        # Chart 2: Cost by defect type
        with col2:
            cost_by_type = defaultdict(float)
            for cost in st.session_state.costs:
                cost_by_type[cost['class']] += cost['repair_cost']
            
            fig2 = go.Figure(data=[go.Bar(
                x=list(cost_by_type.keys()),
                y=list(cost_by_type.values()),
                marker=dict(color='#FF6B6B')
            )])
            fig2.update_layout(
                title="Repair Cost by Type",
                xaxis_title="Defect Type",
                yaxis_title="Cost (₹)",
                height=400
            )
            st.plotly_chart(fig2, use_container_width=True)
        
        # Chart 3: RQI over segments
        if st.session_state.rqi:
            segments = sorted(st.session_state.rqi.keys())
            rqi_values = [st.session_state.rqi[s] for s in segments]
            
            fig3 = go.Figure(data=[go.Scatter(
                x=segments,
                y=rqi_values,
                mode='lines+markers',
                line=dict(color='#4ECDC4', width=3),
                marker=dict(size=10),
                fill='tozeroy'
            )])
            fig3.update_layout(
                title="Road Quality Index by Segment",
                xaxis_title="Segment",
                yaxis_title="RQI Score (0-100)",
                height=400
            )
            st.plotly_chart(fig3, use_container_width=True)

# ========================================
# TAB 4: MAP
# ========================================
with tab4:
    st.header("📍 GPS Map View")
    
    if not st.session_state.get('processed', False):
        st.info("👈 Upload and process a video first to see map")
    else:
        # GPS visualization (simple scatter on map)
        gps_data = st.session_state.gps[:50]  # First 50 for clarity
        
        lats = [g['latitude'] for g in gps_data]
        lons = [g['longitude'] for g in gps_data]
        classes = [g['class'] for g in gps_data]
        
        fig = go.Figure(data=[go.Scattergeo(
            lon=lons,
            lat=lats,
            mode='markers+lines',
            marker=dict(
                size=10,
                color=['#FF6B6B' if c == 'Pothole' else '#4ECDC4' if c == 'Alligator Crack' else '#FFA07A' for c in classes],
                opacity=0.8
            ),
            text=classes,
            hoverinfo='text'
        )])
        
        fig.update_geos(
            projection_type="mercator",
            lataxis_range=[min(lats)-0.001, max(lats)+0.001],
            lonaxis_range=[min(lons)-0.001, max(lons)+0.001],
        )
        
        fig.update_layout(
            title="Defect Locations (GPS Coordinates)",
            height=600
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # GPS summary table
        st.subheader("GPS Coordinates")
        
        html_gps_table = "<table style='width:100%; border-collapse: collapse;'>"
        html_gps_table += "<tr style='background: #f0f2f6;'>"
        html_gps_table += "<th style='padding: 10px; text-align: left; border: 1px solid #ddd;'>#</th>"
        html_gps_table += "<th style='padding: 10px; text-align: left; border: 1px solid #ddd;'>Type</th>"
        html_gps_table += "<th style='padding: 10px; text-align: left; border: 1px solid #ddd;'>Latitude</th>"
        html_gps_table += "<th style='padding: 10px; text-align: left; border: 1px solid #ddd;'>Longitude</th>"
        html_gps_table += "<th style='padding: 10px; text-align: left; border: 1px solid #ddd;'>Elevation</th>"
        html_gps_table += "</tr>"
        
        for i, gps in enumerate(gps_data[:20]):
            html_gps_table += f"<tr>"
            html_gps_table += f"<td style='padding: 8px; border: 1px solid #ddd;'>{i+1}</td>"
            html_gps_table += f"<td style='padding: 8px; border: 1px solid #ddd;'>{gps['class']}</td>"
            html_gps_table += f"<td style='padding: 8px; border: 1px solid #ddd;'>{gps['latitude']:.6f}°</td>"
            html_gps_table += f"<td style='padding: 8px; border: 1px solid #ddd;'>{gps['longitude']:.6f}°</td>"
            html_gps_table += f"<td style='padding: 8px; border: 1px solid #ddd;'>{gps['elevation']:.1f}m</td>"
            html_gps_table += f"</tr>"
        
        html_gps_table += "</table>"
        st.markdown(html_gps_table, unsafe_allow_html=True)
