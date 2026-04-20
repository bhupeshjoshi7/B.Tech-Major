"""
MetricConverter: Convert pixel-based bounding boxes to real-world metrics.

Uses perspective projection and camera calibration to transform image coordinates
to ground-plane measurements (meters, m²).
"""

import numpy as np
import math
from typing import Dict, Tuple, List


class MetricConverter:
    """
    Converts pixel-based object detections to real-world metrics.
    
    Assumes:
    - Camera is mounted on vehicle pointing downward/forward
    - Road surface is relatively flat
    - Camera intrinsics are known (FOV, resolution)
    """
    
    def __init__(self, 
                 camera_height: float,
                 tilt_angle: float,
                 fov_horizontal: float = 90.0,
                 fov_vertical: float = 60.0,
                 frame_width: int = 1920,
                 frame_height: int = 1080):
        """
        Initialize metric converter.
        
        Args:
            camera_height: Height of camera above road (meters)
            tilt_angle: Camera pitch angle from horizontal (degrees)
            fov_horizontal: Horizontal field of view (degrees)
            fov_vertical: Vertical field of view (degrees)
            frame_width: Image width (pixels)
            frame_height: Image height (pixels)
        """
        self.camera_height = camera_height
        self.tilt_angle = math.radians(tilt_angle)
        self.fov_h = math.radians(fov_horizontal)
        self.fov_v = math.radians(fov_vertical)
        self.frame_w = frame_width
        self.frame_h = frame_height
        
        # Pre-compute focal lengths (in pixels)
        self.focal_length_x = (frame_width / 2.0) / math.tan(self.fov_h / 2.0)
        self.focal_length_y = (frame_height / 2.0) / math.tan(self.fov_v / 2.0)
        
        # Principal point (image center)
        self.principal_x = frame_width / 2.0
        self.principal_y = frame_height / 2.0
    
    def pixel_to_ground_distance(self, pixel_y: float) -> float:
        """
        Convert pixel row-coordinate to distance along ground plane.
        
        Uses camera geometry to map image y-coordinate to ground distance.
        
        Args:
            pixel_y: Y-coordinate in image (0=top, height=bottom)
            
        Returns:
            Distance along ground plane from camera (meters)
        """
        # Convert pixel to angle from horizontal
        img_center_y = self.frame_h / 2.0
        pixel_offset_y = pixel_y - img_center_y
        angle_from_optical_axis = math.atan(pixel_offset_y / self.focal_length_y)
        
        # Angle from ground plane
        angle_from_ground = self.tilt_angle + angle_from_optical_axis
        
        # Project to ground plane
        # height = distance * sin(angle_from_ground)
        # => distance = height / sin(angle_from_ground)
        if math.sin(angle_from_ground) <= 0:
            return float('inf')
        
        distance_m = self.camera_height / math.sin(angle_from_ground)
        return max(0, distance_m)
    
    def pixel_bbox_to_metrics(self, bbox_pixels: Tuple[float, float, float, float],
                              ground_distance_m: float = None) -> Dict:
        """
        Convert bounding box from pixels to metric measurements.
        
        Args:
            bbox_pixels: [x1, y1, x2, y2] in pixel coordinates
            ground_distance_m: Distance to object center (meters). 
                             If None, computed from y-coordinate.
        
        Returns:
            Dict with width_m, height_m, area_sqm, ground_distance_m
        """
        x1, y1, x2, y2 = bbox_pixels
        
        # Compute ground distance if not provided
        if ground_distance_m is None:
            bbox_center_y = (y1 + y2) / 2.0
            ground_distance_m = self.pixel_to_ground_distance(bbox_center_y)
        
        if ground_distance_m == float('inf') or ground_distance_m <= 0:
            return {
                'width_m': 0.0,
                'height_m': 0.0,
                'area_sqm': 0.0,
                'ground_distance_m': ground_distance_m,
                'valid': False
            }
        
        # Bounding box dimensions in pixels
        bbox_width_px = x2 - x1
        bbox_height_px = y2 - y1
        
        # Project pixel coordinates to ground plane
        # Using perspective projection: 
        # width_m ≈ (bbox_width_px / focal_x) * distance_m
        width_m = (bbox_width_px / self.focal_length_x) * ground_distance_m
        
        # Height calculation is trickier due to perspective
        # Use average of top and bottom points
        top_distance = self.pixel_to_ground_distance(y1)
        bottom_distance = self.pixel_to_ground_distance(y2)
        avg_distance = (top_distance + bottom_distance) / 2.0
        
        height_m = (bbox_height_px / self.focal_length_y) * avg_distance
        
        # Compute area
        area_sqm = width_m * height_m
        
        return {
            'width_m': round(width_m, 3),
            'height_m': round(height_m, 3),
            'area_sqm': round(area_sqm, 3),
            'ground_distance_m': round(ground_distance_m, 2),
            'valid': area_sqm > 0 and area_sqm < 100  # Sanity check
        }
