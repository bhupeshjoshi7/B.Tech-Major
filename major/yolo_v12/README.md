# 🛣️ RoadVision: Road Defect Detection & Maintenance Planning

End-to-end system for automated pavement inspection and maintenance planning.

## 📁 Project Structure

```
yolo_v12/
├── config/                           # Configuration files
│   ├── camera_params.json           # Camera specifications
│   └── project_metadata.json        # Project metadata
├── src/                             # Source modules
│   ├── metric_conversion/           # Phase 1: Pixel → Metrics
│   │   ├── metric_converter.py
│   │   └── camera_calibrator.py
│   ├── cost_estimation/             # Phase 2: Cost Estimation
│   ├── rqi/                         # Phase 3: RQI Calculation
│   ├── gps/                         # Phase 5: GPS Sync (optional)
│   └── dashboard/                   # Phase 4: Dashboard
├── data/
│   ├── irc_standards/              # IRC repair standards
│   └── rate_schedules/             # Chandigarh DSR rates
├── output/                          # Generated results
├── tests/                           # Unit tests
├── phase1_metric_conversion.py     # Phase 1 script
├── phase2_cost_estimation.py       # Phase 2 script
├── requirements.txt                # Python dependencies
└── README.md                        # This file
```

## ✅ Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run Phase 1: Metric Conversion

```bash
python phase1_metric_conversion.py
```

**Output:** `detections_with_metrics.json`
- Converts pixel bounding boxes → real-world metrics
- Validates camera parameters
- Shows sample conversions

### 3. Run Phase 2: Cost Estimation

```bash
python phase2_cost_estimation.py
```

**Output:** `detections_with_costs.json`
- Calculates repair costs per defect
- Uses fallback rule-based estimation (no API key needed)
- Provides cost summary by defect type

### 4. Run Phase 3: RQI Calculation (Coming soon)

```bash
python phase3_rqi_calculation.py
```

### 5. Launch Dashboard (Coming soon)

```bash
streamlit run dashboard/app.py
```

---

## 📋 Implementation Phases

### Phase 1: Metric Conversion ✅
Convert pixel-based YOLO detections to real-world measurements.

**Components:**
- `MetricConverter` - Perspective projection
- `CameraCalibrator` - Validation & calibration
- Camera parameters: height=1.5m, tilt=15°, FOV=90°

**Output:** 
```json
{
  "class": "pothole",
  "bbox_pixels": [983, 691, 1069, 763],
  "width_m": 0.50,
  "height_m": 0.44,
  "area_sqm": 0.22,
  "ground_distance_m": 2.66,
  "valid": true
}
```

### Phase 2: Cost Estimation ✅
Estimate repair costs with Bill of Quantities.

**Features:**
- Rule-based fallback estimator (no API key needed)
- Severity-based pricing (low/medium/high)
- Cost summary by defect type
- Optional LLM integration (Claude API)

**Output:**
```json
{
  "defect_type": "pothole",
  "area_sqm": 0.22,
  "severity": "low",
  "total_cost": 330.0,
  "method": "fallback_rule_based"
}
```

### Phase 3: RQI Calculation (Ready)
Calculate Road Quality Index for segments.

**Features:**
- Per-segment RQI scoring (0-100)
- Severity-weighted deductions
- Priority ranking
- Categories: Excellent/Good/Fair/Poor/Failed

**Output:** `rqi_segments.json`, `priority_segments.json`

### Phase 4: Interactive Dashboard (Ready)
Streamlit-based visualization and decision support.

**Features:**
- Geospatial map with color-coded segments
- Analytics charts (defect distribution, costs)
- Priority ranking table
- Detailed inspection reports

### Phase 5: GPS Synchronization (Optional)
Geotag defects with GPS coordinates.

**Features:**
- GPX file synchronization
- Defect coordinates
- Geospatial export

---

## 🎯 Camera Calibration

**Current Settings:**
- Camera Height: 1.5 meters
- Tilt Angle: 15 degrees
- Horizontal FOV: 90 degrees
- Frame Size: 1920×1080 (HD)

**To Update:**
Edit `config/camera_params.json` with your camera specifications.

**Validation:**
Run the calibrator on frames containing known dimensions (e.g., lane markings).

---

## 🔧 Configuration

### Camera Parameters (`config/camera_params.json`)

```json
{
  "camera_height": 1.5,        // meters above road
  "tilt_angle": 15.0,          // degrees from horizontal
  "fov_horizontal": 90.0,      // degrees
  "fov_vertical": 60.0,        // degrees
  "frame_width": 1920,         // pixels
  "frame_height": 1080         // pixels
}
```

### Cost Rates (`phase2_cost_estimation.py`)

Adjust fallback rates in the `FALLBACK_RATES` dict:

```python
FALLBACK_RATES = {
    'pothole': {
        'low': 1500,      # ₹/m² for <0.5 m²
        'medium': 2500,   # ₹/m² for 0.5-2.0 m²
        'high': 4000      # ₹/m² for >2.0 m²
    }
}
```

---

## 📊 Sample Output Format

### detections_with_metrics.json
```json
[
  {
    "class": "pothole",
    "confidence": 0.92,
    "bbox_pixels": [983, 691, 1069, 763],
    "width_m": 0.50,
    "height_m": 0.44,
    "area_sqm": 0.22,
    "ground_distance_m": 2.66,
    "frame_number": 245,
    "timestamp_sec": 8.17,
    "valid": true
  }
]
```

### detections_with_costs.json
```json
[
  {
    "defect": { ... },
    "cost_estimate": {
      "defect_type": "pothole",
      "severity": "low",
      "total_cost": 330.0,
      "method": "fallback_rule_based",
      "boq": { ... }
    },
    "success": true
  }
]
```

---

## 🔌 API Integration

### Anthropic Claude (Optional for Phase 2)

To use LLM-based cost estimation instead of fallback:

1. Get API key from https://console.anthropic.com
2. Set environment variable:
   ```bash
   set ANTHROPIC_API_KEY=sk-ant-...
   ```
3. Modify `phase2_cost_estimation.py` to use LLM:
   ```python
   estimator = CostEstimator(use_llm=True, api_key=os.getenv('ANTHROPIC_API_KEY'))
   ```

---

## 🧪 Testing

Run unit tests:

```bash
python -m pytest tests/
```

Or individual phase tests:

```bash
python phase1_metric_conversion.py
python phase2_cost_estimation.py
```

---

## 📝 Standard References

- **IRC:81** - Pavement surface distress severity
- **IRC:82** - Code of practice for road design
- **IRC:SP:16** - Surface evenness criteria
- **Chandigarh DSR 2024-25** - Detailed Schedule of Rates

---

## 🚀 Future Enhancements

- [ ] Real-time dashboard with Streamlit
- [ ] GPS integration with folium maps
- [ ] Deep learning-based lane detection
- [ ] Multi-model ensemble (YOLO + TR-DeT)
- [ ] Web API for integration
- [ ] Mobile app deployment

---

## 📧 Support

For issues or questions:
1. Check `config/` files are correctly set
2. Verify detections JSON exists before running next phase
3. Ensure Python version ≥3.8

---

**Version:** 1.0  
**Last Updated:** 2026-04-20  
**Status:** Phase 1-2 Complete, Phase 3-4 Ready
