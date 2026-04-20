"""
CameraCalibrator: Validates and optionally refines camera parameters.

Uses known measurements (lane widths, lane gaps) to validate or calibrate
camera height and tilt angle.
"""

import json
import math
from typing import Dict, List, Tuple


class CameraCalibrator:
    """
    Calibrates camera parameters using known road markings.
    
    Approach:
    - Road lanes in India are typically 3.5m wide
    - Lane markings are 0.2m wide
    - Gaps between markings are 0.5m
    
    Using these known dimensions, we can back-calculate camera parameters.
    """
    
    # Standard road markings in India (meters)
    LANE_WIDTH = 3.5        # Width of one lane
    MARKING_WIDTH = 0.2     # White line width
    MARKING_GAP = 0.5       # Gap between dashed markings
    
    def __init__(self, metric_converter):
        """
        Initialize calibrator with existing metric converter.
        
        Args:
            metric_converter: MetricConverter instance
        """
        self.converter = metric_converter
        self.calibration_log = []
    
    def detect_lane_markings_in_frame(self, frame_image, 
                                     min_confidence: float = 0.3) -> List[Dict]:
        """
        Detect lane markings in image using simple image processing.
        
        This is a simplified detector. In production, use deep learning.
        
        Args:
            frame_image: numpy array of image
            min_confidence: Confidence threshold
            
        Returns:
            List of detected lane markings with pixel locations
        """
        import cv2
        import numpy as np
        
        # Convert to grayscale
        if len(frame_image.shape) == 3:
            gray = cv2.cvtColor(frame_image, cv2.COLOR_BGR2GRAY)
        else:
            gray = frame_image
        
        # Detect white pixels (lane markings)
        _, binary = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)
        
        # Dilate to connect nearby pixels
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        dilated = cv2.dilate(binary, kernel, iterations=2)
        
        # Find contours
        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, 
                                       cv2.CHAIN_APPROX_SIMPLE)
        
        markings = []
        for contour in contours:
            if cv2.contourArea(contour) < 100:  # Too small
                continue
            
            x, y, w, h = cv2.boundingRect(contour)
            
            # Filter for thin horizontal marks (lanes)
            if w > h * 3:  # Much wider than tall
                markings.append({
                    'x': x,
                    'y': y,
                    'width_px': w,
                    'height_px': h,
                    'confidence': min(1.0, cv2.contourArea(contour) / (w * h))
                })
        
        return markings
    
    def calibrate_from_lane_width(self, marking_width_px: float,
                                  marking_y_px: float,
                                  expected_width_m: float = LANE_WIDTH) -> Dict:
        """
        Calibrate camera height using detected lane width.
        
        If a lane that should be 3.5m wide appears as width_px pixels,
        we can estimate the distance.
        
        Args:
            marking_width_px: Width of lane in pixels
            marking_y_px: Y-coordinate of marking in image
            expected_width_m: Expected real-world width (default: lane width)
            
        Returns:
            Calibration result with estimated distance
        """
        # Get ground distance from y-coordinate
        ground_distance_m = self.converter.pixel_to_ground_distance(marking_y_px)
        
        # Compute actual distance from pixel size
        # width_m = (width_px / focal_x) * distance_m
        # => distance_m = width_m * focal_x / width_px
        focal_x = self.converter.focal_length_x
        
        actual_distance = (expected_width_m * focal_x) / marking_width_px
        
        error_m = abs(ground_distance_m - actual_distance)
        error_pct = (error_m / actual_distance * 100) if actual_distance > 0 else 0
        
        result = {
            'method': 'lane_width',
            'expected_width_m': expected_width_m,
            'detected_width_px': marking_width_px,
            'detected_distance_from_camera': ground_distance_m,
            'calculated_distance': actual_distance,
            'error_m': round(error_m, 3),
            'error_pct': round(error_pct, 2),
            'valid': error_pct < 15  # Valid if within 15%
        }
        
        self.calibration_log.append(result)
        return result
    
    def estimate_camera_parameters(self) -> Dict:
        """
        Estimate camera parameters from calibration log.
        
        Returns:
            Dict with current camera parameters
        """
        return {
            'camera_height': self.converter.camera_height,
            'tilt_angle': math.degrees(self.converter.tilt_angle),
            'fov_horizontal': math.degrees(self.converter.fov_h),
            'fov_vertical': math.degrees(self.converter.fov_v),
            'frame_width': self.converter.frame_w,
            'frame_height': self.converter.frame_h,
            'calibration_samples': len(self.calibration_log),
            'average_error_pct': (
                sum(c.get('error_pct', 0) for c in self.calibration_log) / 
                len(self.calibration_log)
                if self.calibration_log else None
            )
        }
    
    def save_calibration(self, filepath: str):
        """Save calibration results to JSON."""
        result = {
            'parameters': self.estimate_camera_parameters(),
            'calibration_log': self.calibration_log
        }
        with open(filepath, 'w') as f:
            json.dump(result, f, indent=2)
