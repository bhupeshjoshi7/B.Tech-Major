"""
RoadVision Dashboard: Interactive Streamlit web application
for visualization and decision support.
"""

import streamlit as st
import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Page configuration
st.set_page_config(
    page_title="RoadVision Dashboard",
    page_icon="🛣️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom styling
st.markdown("""
<style>
    .metric-box {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0;
    }
    .priority-high {
        background-color: #ffcccc;
    }
    .priority-medium {
        background-color: #fff3cd;
    }
    .priority-low {
        background-color: #d4edda;
    }
</style>
""", unsafe_allow_html=True)

# Title and header
st.title("🛣️ RoadVision: Intelligent Road Maintenance Dashboard")
st.markdown("**AI-Powered Pavement Inspection & Maintenance Planning**")

# Load data
base_path = Path(__file__).parent

@st.cache_data
def load_data():
    """Load all data files."""
    data = {
        'metrics': None,
        'costs': None,
        'rqi': None,
        'priorities': None
    }
    
    # Load metrics
    metrics_file = base_path / "detections_with_metrics.json"
    if metrics_file.exists():
        with open(metrics_file, 'r') as f:
            data['metrics'] = json.load(f)
    
    # Load costs
    costs_file = base_path / "detections_with_costs.json"
    if costs_file.exists():
        with open(costs_file, 'r') as f:
            data['costs'] = json.load(f)
    
    # Load RQI
    rqi_file = base_path / "rqi_segments.json"
    if rqi_file.exists():
        with open(rqi_file, 'r') as f:
            data['rqi'] = json.load(f)
    
    # Load priorities
    priority_file = base_path / "priority_segments.json"
    if priority_file.exists():
        with open(priority_file, 'r') as f:
            data['priorities'] = json.load(f)
    
    return data

# Load all data
data = load_data()

# Check if data is available
if not any(data.values()):
    st.error("❌ No data files found. Please run phases 1-3 first:")
    st.code("""
python phase1_metric_conversion.py
python phase2_cost_estimation.py
python phase3_rqi_calculation.py
    """)
    st.stop()

# Sidebar for navigation
st.sidebar.title("📋 Navigation")
selected_tab = st.sidebar.radio(
    "Select View:",
    ["📊 Overview", "📍 Map View", "📈 Analytics", "🎯 Priorities", "📋 Details"]
)

st.sidebar.markdown("---")
st.sidebar.markdown("**Data Status:**")

if data['metrics']:
    valid_count = sum(1 for m in data['metrics'] if m.get('valid'))
    st.sidebar.metric("Valid Detections", valid_count)

if data['costs']:
    total_cost = sum(c['cost_estimate']['total_cost'] for c in data['costs'] if c.get('success'))
    st.sidebar.metric("Total Cost", f"₹{total_cost:,.0f}")

if data['rqi']:
    avg_rqi = sum(s['rqi_score'] for s in data['rqi']) / len(data['rqi'])
    st.sidebar.metric("Avg RQI", f"{avg_rqi:.1f}")

# ============================================================================
# TAB 1: Overview
# ============================================================================
if selected_tab == "📊 Overview":
    st.header("📊 System Overview")
    
    col1, col2, col3, col4 = st.columns(4)
    
    if data['metrics']:
        metrics_df = pd.DataFrame(data['metrics'])
        valid_count = len(metrics_df[metrics_df['valid'] == True])
        col1.metric("✓ Valid Detections", valid_count)
    
    if data['costs']:
        costs = [c['cost_estimate']['total_cost'] for c in data['costs'] if c.get('success')]
        total_cost = sum(costs)
        col2.metric("💰 Total Cost", f"₹{total_cost:,.0f}")
    
    if data['rqi']:
        rqi_scores = [s['rqi_score'] for s in data['rqi']]
        avg_rqi = sum(rqi_scores) / len(rqi_scores)
        col3.metric("📏 Avg RQI", f"{avg_rqi:.1f}")
    
    if data['priorities']:
        critical = sum(1 for p in data['priorities'] if p['rqi_score'] < 40)
        col4.metric("🚨 Critical Segments", critical)
    
    st.markdown("---")
    
    # Quick stats
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Defect Distribution")
        if data['metrics']:
            metrics_df = pd.DataFrame(data['metrics'])
            defect_counts = metrics_df['class'].value_counts()
            fig = px.pie(
                values=defect_counts.values,
                names=defect_counts.index,
                title="Detection Count by Type"
            )
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("RQI Distribution")
        if data['rqi']:
            rqi_df = pd.DataFrame(data['rqi'])
            fig = px.histogram(
                rqi_df,
                x='rqi_score',
                nbins=20,
                title="RQI Score Distribution",
                labels={'rqi_score': 'RQI Score'}
            )
            fig.update_layout(yaxis_title="Segment Count")
            st.plotly_chart(fig, use_container_width=True)

# ============================================================================
# TAB 2: Map View
# ============================================================================
elif selected_tab == "📍 Map View":
    st.header("📍 Geospatial Defect Map")
    
    if data['rqi']:
        # Create map data
        rqi_df = pd.DataFrame(data['rqi'])
        
        # Simulate GPS coordinates
        rqi_df['latitude'] = 30.7333 + (rqi_df['segment_id'] * 0.002)
        rqi_df['longitude'] = 76.7794 + (rqi_df['segment_id'] * 0.001)
        
        # Color code by category
        def get_color(category):
            color_map = {
                'Excellent': '#2ecc71',  # Green
                'Good': '#27ae60',       # Dark green
                'Fair': '#f39c12',       # Orange
                'Poor': '#e74c3c',       # Red
                'Failed': '#c0392b'      # Dark red
            }
            return color_map.get(category, '#95a5a6')
        
        rqi_df['color'] = rqi_df['rqi_category'].apply(get_color)
        
        # Create scatter map
        fig = px.scatter_mapbox(
            rqi_df,
            lat='latitude',
            lon='longitude',
            color='rqi_category',
            size='defect_count',
            hover_data=['rqi_score', 'defect_count'],
            title="Road Segments by RQI Score",
            color_discrete_map={
                'Excellent': '#2ecc71',
                'Good': '#27ae60',
                'Fair': '#f39c12',
                'Poor': '#e74c3c',
                'Failed': '#c0392b'
            }
        )
        fig.update_layout(
            mapbox_style="open-street-map",
            mapbox=dict(
                center=dict(lat=30.7333, lon=76.7794),
                zoom=13
            ),
            height=600
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("ℹ️ Run phase3_rqi_calculation.py to generate map data")

# ============================================================================
# TAB 3: Analytics
# ============================================================================
elif selected_tab == "📈 Analytics":
    st.header("📈 Defect Analytics")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Cost by Defect Type")
        if data['costs']:
            costs_df = pd.DataFrame([c['cost_estimate'] for c in data['costs'] if c.get('success')])
            cost_by_type = costs_df.groupby('defect_type')['total_cost'].sum().sort_values(ascending=False)
            
            fig = px.bar(
                x=cost_by_type.index,
                y=cost_by_type.values,
                title="Repair Cost by Defect Type",
                labels={'x': 'Defect Type', 'y': 'Cost (₹)'}
            )
            fig.update_xaxes(tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Area Affected by Type")
        if data['metrics']:
            metrics_df = pd.DataFrame(data['metrics'])
            valid_df = metrics_df[metrics_df['valid'] == True]
            area_by_type = valid_df.groupby('class')['area_sqm'].sum().sort_values(ascending=False)
            
            fig = px.bar(
                x=area_by_type.index,
                y=area_by_type.values,
                title="Total Area Affected (m²)",
                labels={'x': 'Defect Type', 'y': 'Area (m²)'}
            )
            fig.update_xaxes(tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Temporal analysis
    st.subheader("Defects Over Time")
    if data['metrics']:
        metrics_df = pd.DataFrame(data['metrics'])
        valid_df = metrics_df[metrics_df['valid'] == True]
        
        # Bin by time windows
        valid_df['time_bin'] = pd.cut(valid_df['timestamp_sec'], bins=10)
        defects_by_time = valid_df.groupby('time_bin').size()
        
        fig = px.line(
            x=range(len(defects_by_time)),
            y=defects_by_time.values,
            title="Detection Count Over Time",
            labels={'x': 'Time Window', 'y': 'Detection Count'}
        )
        st.plotly_chart(fig, use_container_width=True)

# ============================================================================
# TAB 4: Priorities
# ============================================================================
elif selected_tab == "🎯 Priorities":
    st.header("🎯 Maintenance Priorities")
    
    if data['priorities']:
        priorities_df = pd.DataFrame(data['priorities'])
        
        # Priority level selector
        priority_filter = st.radio(
            "Filter by Priority Level:",
            ["All", "Critical (RQI < 40)", "Poor (40-59)", "Fair (60-74)"]
        )
        
        if priority_filter == "Critical (RQI < 40)":
            filtered = priorities_df[priorities_df['rqi_score'] < 40]
        elif priority_filter == "Poor (40-59)":
            filtered = priorities_df[(priorities_df['rqi_score'] >= 40) & (priorities_df['rqi_score'] < 60)]
        elif priority_filter == "Fair (60-74)":
            filtered = priorities_df[(priorities_df['rqi_score'] >= 60) & (priorities_df['rqi_score'] < 75)]
        else:
            filtered = priorities_df
        
        # Display table
        st.markdown("### Top Priority Segments")
        
        for idx, row in filtered.head(10).iterrows():
            # Color code by category
            if row['rqi_category'] == 'Failed':
                color = '#c0392b'
            elif row['rqi_category'] == 'Poor':
                color = '#e74c3c'
            elif row['rqi_category'] == 'Fair':
                color = '#f39c12'
            elif row['rqi_category'] == 'Good':
                color = '#27ae60'
            else:
                color = '#2ecc71'
            
            col1, col2, col3, col4 = st.columns([2, 2, 2, 2])
            
            with col1:
                st.markdown(f"**Segment {row['segment_id']}**")
            with col2:
                st.markdown(f"⏱️ {row['start_time_sec']:.0f}-{row['end_time_sec']:.0f}s")
            with col3:
                st.metric("RQI", f"{row['rqi_score']:.1f}")
            with col4:
                st.metric("Defects", int(row['defect_count']))
        
        # Summary statistics
        st.markdown("---")
        st.subheader("Priority Summary")
        
        col1, col2, col3, col4 = st.columns(4)
        
        col1.metric("Total Segments", len(filtered))
        col2.metric("Avg RQI", f"{filtered['rqi_score'].mean():.1f}")
        col3.metric("Total Defects", int(filtered['defect_count'].sum()))
        col4.metric("Urgent Action", len(filtered[filtered['rqi_score'] < 40]))
    else:
        st.info("ℹ️ Run phase3_rqi_calculation.py to generate priority data")

# ============================================================================
# TAB 5: Detailed Report
# ============================================================================
elif selected_tab == "📋 Details":
    st.header("📋 Detailed Inspection Report")
    
    # Tabs for different views
    tab1, tab2, tab3 = st.tabs(["Detections", "Cost Breakdown", "Segment Details"])
    
    with tab1:
        st.subheader("All Detections")
        if data['metrics']:
            metrics_df = pd.DataFrame(data['metrics'])
            
            # Filters
            col1, col2 = st.columns(2)
            with col1:
                filter_valid = st.checkbox("Show only valid detections", value=True)
            with col2:
                filter_class = st.selectbox(
                    "Filter by defect type:",
                    ["All"] + list(metrics_df['class'].unique())
                )
            
            # Apply filters
            filtered_df = metrics_df
            if filter_valid:
                filtered_df = filtered_df[filtered_df['valid'] == True]
            if filter_class != "All":
                filtered_df = filtered_df[filtered_df['class'] == filter_class]
            
            # Display table
            display_cols = ['class', 'confidence', 'area_sqm', 'width_m', 'height_m', 'ground_distance_m']
            st.dataframe(
                filtered_df[display_cols],
                use_container_width=True,
                hide_index=True
            )
            
            # Export option
            csv = filtered_df.to_csv(index=False)
            st.download_button(
                label="📥 Download as CSV",
                data=csv,
                file_name="detections.csv",
                mime="text/csv"
            )
    
    with tab2:
        st.subheader("Cost Analysis")
        if data['costs']:
            costs_list = []
            for c in data['costs']:
                if c.get('success'):
                    cost_item = {
                        'Defect Type': c['defect']['class'],
                        'Area (m²)': c['defect']['area_sqm'],
                        'Severity': c['cost_estimate'].get('severity', 'N/A'),
                        'Cost (₹)': c['cost_estimate']['total_cost']
                    }
                    costs_list.append(cost_item)
            
            costs_df = pd.DataFrame(costs_list)
            st.dataframe(costs_df, use_container_width=True, hide_index=True)
            
            # Summary stats
            print("\n### Cost Summary")
            print(f"Total: ₹{costs_df['Cost (₹)'].sum():,.0f}")
            print(f"Average: ₹{costs_df['Cost (₹)'].mean():,.0f}")
            print(f"Range: ₹{costs_df['Cost (₹)'].min():,.0f} - ₹{costs_df['Cost (₹)'].max():,.0f}")
    
    with tab3:
        st.subheader("Segment RQI Details")
        if data['rqi']:
            st.dataframe(
                pd.DataFrame(data['rqi']),
                use_container_width=True,
                hide_index=True
            )

# ============================================================================
# Footer
# ============================================================================
st.markdown("---")
st.markdown("""
**RoadVision** - Intelligent Road Maintenance Planning
- Data: Automated YOLO defect detection
- Metrics: Perspective-corrected measurements
- Costs: IRC:81 compliant repair estimates
- RQI: Road Quality Index scoring system

*Generated on: 2026-04-20*
""")
