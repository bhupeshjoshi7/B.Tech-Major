"""
RQI Calculator: Road Quality Index calculation module.

Based on:
- IRC:82-2015 (Pavement distress severity)
- IRC:SP:16-2019 (Surface evenness)
- Adapted PCI methodology
"""

import numpy as np
import pandas as pd
from typing import List, Dict
from collections import Counter


class RQICalculator:
    """
    Road Quality Index calculator for Indian roads.
    
    RQI Scale:
    - 90-100: Excellent
    - 75-89: Good
    - 60-74: Fair
    - 40-59: Poor
    - 0-39: Failed
    """
    
    # Severity weights (derived from IRC:82 distress ratings)
    SEVERITY_WEIGHTS = {
        'pothole': 10.0,              # Critical - safety hazard
        'alligator_crack': 10.0,      # Critical - structural failure
        'longitudinal_crack': 5.0,    # Medium - load-related
        'lateral_crack': 5.0,         # Medium - thermal stress
        'raveling': 4.0,              # Medium - surface deterioration
        'bleeding': 2.0,              # Low - surface issue
        'patch': 3.0,                 # Low-medium - previous repair
        'drainage_issue': 6.0,        # Medium-high - accelerates damage
        'manhole': 0.0,               # Not a defect
        'mud': 1.0,                   # Low - cleaning needed
        'garbage': 0.5                # Very low - maintenance issue
    }
    
    def __init__(self, segment_length=100):
        """Initialize calculator.
        
        Args:
            segment_length: Road segment length in meters (default 100m)
        """
        self.segment_length = segment_length
    
    def calculate_rqi(self, defects: List[Dict], segment_info: Dict = None) -> Dict:
        """Calculate Road Quality Index for a segment.
        
        Args:
            defects: List of defect dicts (from Module 1)
            segment_info: Optional segment metadata
                
        Returns:
            Dict with RQI score and breakdown
        """
        if not defects:
            return {
                'rqi_score': 100.0,
                'rqi_category': 'Excellent',
                'defect_count': 0,
                'total_deduction': 0.0,
                'defects_by_type': {}
            }
        
        # Segment parameters
        length = segment_info.get('length', self.segment_length) if segment_info else self.segment_length
        width = segment_info.get('width', 7.0) if segment_info else 7.0
        total_area = length * width  # m²
        
        # Calculate deductions
        total_deduction = 0.0
        deductions_by_type = {}
        
        # Group defects by type
        defects_df = pd.DataFrame(defects)
        
        for defect_type in defects_df['class'].unique():
            type_defects = defects_df[defects_df['class'] == defect_type]
            
            # Get severity weight
            severity_weight = self.SEVERITY_WEIGHTS.get(defect_type, 5.0)
            
            # Calculate total area affected by this type
            type_area = type_defects['area_sqm'].sum()
            
            # Area factor (percentage of segment)
            area_factor = min(100.0, (type_area / total_area) * 100.0)
            
            # Density penalty (multiple defects = worse)
            count = len(type_defects)
            density_penalty = min(1.5, 1.0 + (count * 0.05))
            
            # Calculate deduction
            deduction = (severity_weight * area_factor / 100.0) * density_penalty
            total_deduction += deduction
            
            deductions_by_type[defect_type] = {
                'count': int(count),
                'total_area_sqm': round(type_area, 3),
                'deduction': round(deduction, 2)
            }
        
        # Calculate RQI
        rqi_score = max(0.0, min(100.0, 100.0 - total_deduction))
        
        # Categorize
        if rqi_score >= 90:
            category = 'Excellent'
        elif rqi_score >= 75:
            category = 'Good'
        elif rqi_score >= 60:
            category = 'Fair'
        elif rqi_score >= 40:
            category = 'Poor'
        else:
            category = 'Failed'
        
        return {
            'rqi_score': round(rqi_score, 2),
            'rqi_category': category,
            'defect_count': len(defects),
            'total_deduction': round(total_deduction, 2),
            'defects_by_type': deductions_by_type
        }
    
    def calculate_for_video(self, 
                           detections: List[Dict],
                           video_duration_sec: float = None,
                           segment_duration_sec: float = 10.0) -> List[Dict]:
        """Divide video into segments and calculate RQI for each.
        
        Args:
            detections: List of detections with timestamp_sec
            video_duration_sec: Total video duration (auto-detected if None)
            segment_duration_sec: Segment length in seconds (default 10s)
            
        Returns:
            List of segments with RQI scores
        """
        if not detections:
            return []
        
        # Auto-detect video duration
        if video_duration_sec is None:
            video_duration_sec = max(d.get('timestamp_sec', 0) for d in detections) + 10
        
        # Create segments
        num_segments = int(np.ceil(video_duration_sec / segment_duration_sec))
        segments = []
        
        for seg_id in range(num_segments):
            start_time = seg_id * segment_duration_sec
            end_time = start_time + segment_duration_sec
            
            # Get detections in this segment
            segment_detections = [
                d for d in detections 
                if start_time <= d.get('timestamp_sec', 0) < end_time
            ]
            
            # Calculate RQI
            rqi_result = self.calculate_rqi(segment_detections)
            
            # Create segment result
            segment = {
                'segment_id': seg_id,
                'start_time_sec': start_time,
                'end_time_sec': end_time,
                'rqi_score': rqi_result['rqi_score'],
                'rqi_category': rqi_result['rqi_category'],
                'defect_count': rqi_result['defect_count'],
                'total_deduction': rqi_result['total_deduction'],
                'defects_by_type': rqi_result['defects_by_type']
            }
            segments.append(segment)
        
        return segments
    
    def get_priority_segments(self, segments: List[Dict], top_n: int = 10) -> List[Dict]:
        """Get priority segments needing repair.
        
        Args:
            segments: List of segment dicts
            top_n: Number of top priority segments to return
            
        Returns:
            Sorted list of highest-priority segments (worst RQI first)
        """
        sorted_segments = sorted(
            segments,
            key=lambda s: s['rqi_score']
        )
        
        return sorted_segments[:top_n]
