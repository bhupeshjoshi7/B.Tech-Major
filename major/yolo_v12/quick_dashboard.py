"""
Quick Dashboard Generator - Creates HTML visualization from JSON data (no pandas needed!)
"""

import json
from pathlib import Path
from collections import defaultdict
import plotly.graph_objects as go
from plotly.subplots import make_subplots

def load_json(filename):
    """Load JSON file safely."""
    path = Path(__file__).parent / filename
    if not path.exists():
        print(f"⚠️  File not found: {filename}")
        return []
    
    with open(path, 'r') as f:
        return json.load(f)

def generate_html_dashboard():
    """Generate interactive HTML dashboard from JSON data."""
    
    print("[1/4] Loading data files...")
    
    # Load all data
    metrics = load_json("detections_with_metrics.json")
    costs = load_json("detections_with_costs.json")
    gps = load_json("detections_with_gps.json")
    
    print(f"✅ Loaded {len(metrics)} detections with metrics")
    print(f"✅ Loaded {len(costs)} detections with costs")
    print(f"✅ Loaded {len(gps)} detections with GPS")
    
    # ========================
    # ANALYSIS 1: Defect Types
    # ========================
    print("\n[2/4] Analyzing data...")
    
    defect_counts = defaultdict(int)
    defect_areas = defaultdict(float)
    defect_costs = defaultdict(float)
    
    for cost_det in costs:
        defect_type = cost_det.get('class', 'Unknown')
        defect_counts[defect_type] += 1
        
        # Find matching metric
        for metric_det in metrics:
            if (metric_det.get('class') == defect_type and 
                abs(metric_det.get('timestamp_sec', 0) - cost_det.get('timestamp_sec', 0)) < 0.1):
                defect_areas[defect_type] += metric_det.get('area_sqm', 0)
                break
        
        defect_costs[defect_type] += cost_det.get('repair_cost', 0)
    
    # ========================
    # ANALYSIS 2: RQI Simulation (by segments)
    # ========================
    rqi_by_segment = {}
    segment_duration = 10  # 10-second segments
    
    for gps_det in gps:
        timestamp = gps_det.get('timestamp_sec', 0)
        segment = int(timestamp // segment_duration)
        
        if segment not in rqi_by_segment:
            rqi_by_segment[segment] = {'defects': 0, 'area': 0, 'cost': 0}
        
        # Find matching cost/metric data
        for cost_det in costs:
            if abs(cost_det.get('timestamp_sec', 0) - timestamp) < 0.1:
                rqi_by_segment[segment]['defects'] += 1
                rqi_by_segment[segment]['cost'] += cost_det.get('repair_cost', 0)
                
                for metric_det in metrics:
                    if abs(metric_det.get('timestamp_sec', 0) - timestamp) < 0.1:
                        rqi_by_segment[segment]['area'] += metric_det.get('area_sqm', 0)
                break
    
    # Calculate RQI (0-100 scale, lower = worse)
    rqi_scores = {}
    for segment, data in rqi_by_segment.items():
        # Simple RQI: penalize for defects and area
        defect_penalty = data['defects'] * 2
        area_penalty = data['area'] * 5
        rqi = max(0, 100 - defect_penalty - area_penalty)
        rqi_scores[segment] = rqi
    
    print(f"✅ Analyzed {len(defect_counts)} defect types")
    print(f"✅ Calculated RQI for {len(rqi_scores)} segments")
    
    # ========================
    # CREATE VISUALIZATIONS
    # ========================
    print("\n[3/4] Creating visualizations...")
    
    # Figure 1: Defect Distribution (Pie Chart)
    fig1 = go.Figure(data=[go.Pie(
        labels=list(defect_counts.keys()),
        values=list(defect_counts.values()),
        marker=dict(colors=['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8'])
    )])
    fig1.update_layout(
        title="<b>Defect Distribution</b> (Count)",
        height=500,
        font=dict(size=12)
    )
    
    # Figure 2: Total Area by Defect Type (Bar Chart)
    fig2 = go.Figure(data=[go.Bar(
        x=list(defect_areas.keys()),
        y=list(defect_areas.values()),
        marker=dict(color='#45B7D1')
    )])
    fig2.update_layout(
        title="<b>Total Area Affected</b> (m²)",
        xaxis_title="Defect Type",
        yaxis_title="Area (m²)",
        height=400,
        font=dict(size=12)
    )
    
    # Figure 3: Total Cost by Defect Type (Bar Chart)
    fig3 = go.Figure(data=[go.Bar(
        x=list(defect_costs.keys()),
        y=list(defect_costs.values()),
        marker=dict(color='#FF6B6B')
    )])
    fig3.update_layout(
        title="<b>Total Repair Cost</b> (₹)",
        xaxis_title="Defect Type",
        yaxis_title="Cost (₹)",
        height=400,
        font=dict(size=12)
    )
    
    # Figure 4: RQI Over Segments (Line Chart)
    segments = sorted(rqi_scores.keys())
    rqi_values = [rqi_scores[s] for s in segments]
    
    fig4 = go.Figure(data=[go.Scatter(
        x=segments,
        y=rqi_values,
        mode='lines+markers',
        line=dict(color='#4ECDC4', width=3),
        marker=dict(size=8),
        fill='tozeroy'
    )])
    fig4.update_layout(
        title="<b>Road Quality Index</b> (by 10-second segments)",
        xaxis_title="Segment",
        yaxis_title="RQI Score (0-100)",
        height=400,
        font=dict(size=12),
        hovermode='x unified'
    )
    
    # Figure 5: GPS Map (Scatter on pseudo-map)
    lats = [d.get('latitude', 0) for d in gps[:50]]  # First 50 for clarity
    lons = [d.get('longitude', 0) for d in gps[:50]]
    classes = [d.get('class', 'Unknown') for d in gps[:50]]
    
    fig5 = go.Figure(data=[go.Scattergeo(
        lon=lons,
        lat=lats,
        mode='markers',
        marker=dict(
            size=8,
            color=['#FF6B6B' if c == 'Pothole' else '#4ECDC4' if c == 'Alligator Crack' else '#FFA07A' for c in classes],
            opacity=0.8
        ),
        text=classes,
        hoverinfo='text'
    )])
    fig5.update_geos(
        projection_type="mercator",
        lataxis_range=[min(lats)-0.001, max(lats)+0.001],
        lonaxis_range=[min(lons)-0.001, max(lons)+0.001],
    )
    fig5.update_layout(
        title="<b>GPS Locations of Defects</b>",
        height=500,
        font=dict(size=12)
    )
    
    # ========================
    # BUILD HTML DASHBOARD
    # ========================
    print("\n[4/4] Building HTML dashboard...")
    
    html_content = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>RoadVision Dashboard</title>
        <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
        <style>
            * {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }}
            
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                padding: 20px;
                min-height: 100vh;
            }}
            
            .container {{
                max-width: 1400px;
                margin: 0 auto;
            }}
            
            .header {{
                background: white;
                padding: 30px;
                border-radius: 10px;
                margin-bottom: 30px;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            }}
            
            .header h1 {{
                color: #333;
                font-size: 32px;
                margin-bottom: 10px;
            }}
            
            .header p {{
                color: #666;
                font-size: 14px;
            }}
            
            .summary {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 20px;
                margin-bottom: 30px;
            }}
            
            .summary-card {{
                background: white;
                padding: 20px;
                border-radius: 10px;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                text-align: center;
            }}
            
            .summary-card .value {{
                font-size: 32px;
                font-weight: bold;
                color: #667eea;
                margin: 10px 0;
            }}
            
            .summary-card .label {{
                color: #666;
                font-size: 14px;
            }}
            
            .dashboard {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(500px, 1fr));
                gap: 20px;
                margin-bottom: 30px;
            }}
            
            .chart-container {{
                background: white;
                padding: 20px;
                border-radius: 10px;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            }}
            
            .chart-container h3 {{
                color: #333;
                margin-bottom: 15px;
                font-size: 16px;
            }}
            
            .full-width {{
                grid-column: 1 / -1;
            }}
            
            .footer {{
                background: white;
                padding: 20px;
                border-radius: 10px;
                text-align: center;
                color: #666;
                font-size: 12px;
                margin-top: 30px;
            }}
            
            .tab-buttons {{
                display: flex;
                gap: 10px;
                margin-bottom: 20px;
                flex-wrap: wrap;
            }}
            
            .tab-btn {{
                padding: 10px 20px;
                border: none;
                background: white;
                color: #333;
                border-radius: 5px;
                cursor: pointer;
                font-weight: 500;
                transition: all 0.3s;
            }}
            
            .tab-btn:hover {{
                background: #667eea;
                color: white;
            }}
            
            .tab-content {{
                display: none;
            }}
            
            .tab-content.active {{
                display: block;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <!-- HEADER -->
            <div class="header">
                <h1>🛣️ RoadVision Dashboard</h1>
                <p>End-to-End Road Defect Detection & Maintenance Planning</p>
            </div>
            
            <!-- SUMMARY CARDS -->
            <div class="summary">
                <div class="summary-card">
                    <div class="label">Total Detections</div>
                    <div class="value">{len(metrics)}</div>
                </div>
                <div class="summary-card">
                    <div class="label">Defect Types</div>
                    <div class="value">{len(defect_counts)}</div>
                </div>
                <div class="summary-card">
                    <div class="label">Total Area</div>
                    <div class="value">{sum(defect_areas.values()):.1f} m²</div>
                </div>
                <div class="summary-card">
                    <div class="label">Total Cost</div>
                    <div class="value">₹{sum(defect_costs.values()):.0f}</div>
                </div>
                <div class="summary-card">
                    <div class="label">Avg RQI</div>
                    <div class="value">{sum(rqi_scores.values())/len(rqi_scores) if rqi_scores else 0:.1f}</div>
                </div>
                <div class="summary-card">
                    <div class="label">Segments</div>
                    <div class="value">{len(rqi_scores)}</div>
                </div>
            </div>
            
            <!-- DASHBOARD TABS -->
            <div class="tab-buttons">
                <button class="tab-btn active" onclick="switchTab('overview')">📊 Overview</button>
                <button class="tab-btn" onclick="switchTab('details')">📋 Details</button>
                <button class="tab-btn" onclick="switchTab('rqi')">🎯 RQI Analysis</button>
                <button class="tab-btn" onclick="switchTab('map')">📍 Map</button>
            </div>
            
            <!-- TAB 1: OVERVIEW -->
            <div id="overview" class="tab-content active">
                <div class="dashboard">
                    <div class="chart-container">
                        <h3>Defect Distribution</h3>
                        <div id="chart1"></div>
                    </div>
                    <div class="chart-container">
                        <h3>Cost by Type</h3>
                        <div id="chart3"></div>
                    </div>
                    <div class="chart-container full-width">
                        <h3>Area Affected</h3>
                        <div id="chart2"></div>
                    </div>
                </div>
            </div>
            
            <!-- TAB 2: DETAILS TABLE -->
            <div id="details" class="tab-content">
                <div class="chart-container">
                    <h3>Defect Summary</h3>
                    <table style="width:100%; border-collapse: collapse; margin-top: 15px;">
                        <thead>
                            <tr style="background: #f5f5f5;">
                                <th style="padding: 10px; text-align: left; border: 1px solid #ddd;">Defect Type</th>
                                <th style="padding: 10px; text-align: right; border: 1px solid #ddd;">Count</th>
                                <th style="padding: 10px; text-align: right; border: 1px solid #ddd;">Area (m²)</th>
                                <th style="padding: 10px; text-align: right; border: 1px solid #ddd;">Cost (₹)</th>
                            </tr>
                        </thead>
                        <tbody>
    """
    
    for defect_type in sorted(defect_counts.keys()):
        html_content += f"""
                            <tr>
                                <td style="padding: 10px; border: 1px solid #ddd;">{defect_type}</td>
                                <td style="padding: 10px; text-align: right; border: 1px solid #ddd;">{defect_counts[defect_type]}</td>
                                <td style="padding: 10px; text-align: right; border: 1px solid #ddd;">{defect_areas[defect_type]:.2f}</td>
                                <td style="padding: 10px; text-align: right; border: 1px solid #ddd;">₹{defect_costs[defect_type]:.0f}</td>
                            </tr>
        """
    
    html_content += """
                        </tbody>
                    </table>
                </div>
            </div>
            
            <!-- TAB 3: RQI -->
            <div id="rqi" class="tab-content">
                <div class="chart-container full-width">
                    <h3>Road Quality Index by Segment</h3>
                    <div id="chart4"></div>
                </div>
            </div>
            
            <!-- TAB 4: MAP -->
            <div id="map" class="tab-content">
                <div class="chart-container full-width">
                    <h3>GPS Locations (First 50 Detections)</h3>
                    <div id="chart5"></div>
                </div>
            </div>
            
            <!-- FOOTER -->
            <div class="footer">
                <p>RoadVision © 2026 | Data processed on {Path.ctime(Path(__file__).parent / 'detections_with_metrics.json')}</p>
            </div>
        </div>
        
        <script>
            function switchTab(tabName) {{
                // Hide all tabs
                document.querySelectorAll('.tab-content').forEach(el => {{
                    el.classList.remove('active');
                }});
                
                // Remove active from all buttons
                document.querySelectorAll('.tab-btn').forEach(el => {{
                    el.style.background = 'white';
                    el.style.color = '#333';
                }});
                
                // Show selected tab
                document.getElementById(tabName).classList.add('active');
                event.target.style.background = '#667eea';
                event.target.style.color = 'white';
            }}
            
            // Render charts
            {fig1.to_html(include_plotlyjs=False, div_id='chart1', config={'responsive': True})
                .replace('<div id="chart1">', '')
                .replace('</div>', '')}
            
            {fig2.to_html(include_plotlyjs=False, div_id='chart2', config={'responsive': True})
                .replace('<div id="chart2">', '')
                .replace('</div>', '')}
            
            {fig3.to_html(include_plotlyjs=False, div_id='chart3', config={'responsive': True})
                .replace('<div id="chart3">', '')
                .replace('</div>', '')}
            
            {fig4.to_html(include_plotlyjs=False, div_id='chart4', config={'responsive': True})
                .replace('<div id="chart4">', '')
                .replace('</div>', '')}
            
            {fig5.to_html(include_plotlyjs=False, div_id='chart5', config={'responsive': True})
                .replace('<div id="chart5">', '')
                .replace('</div>', '')}
        </script>
    </body>
    </html>
    """
    
    # Save HTML
    output_path = Path(__file__).parent / "dashboard.html"
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"\n✅ Dashboard created: {output_path}")
    print(f"\n🌐 Open in browser: {output_path.as_uri()}")
    
    return output_path

if __name__ == "__main__":
    try:
        dashboard_path = generate_html_dashboard()
        
        # Try to open in browser
        import webbrowser
        webbrowser.open(f"file://{dashboard_path}")
        print(f"\n🚀 Dashboard opening in your browser...")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
