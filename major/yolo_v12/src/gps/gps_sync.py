"""
GPS Synchronization Module: Synchronize detections with GPS coordinates.
"""

import gpxpy
import gpxpy.gpx
from datetime import datetime, timedelta
import json
from typing import Dict, List, Optional


class GPSSynchronizer:
    """
    Synchronize video detections with GPS track log.
    
    Matches detection timestamps with GPS coordinates from a GPX file.
    """
    
    def __init__(self, gpx_file: str):
        """
        Initialize GPS synchronizer.
        
        Args:
            gpx_file: Path to GPX file containing GPS track
        """
        self.gpx_file = gpx_file
        self.track_points = []
        self.duration = 0
        
        # Parse GPX file
        with open(gpx_file, 'r') as f:
            gpx = gpxpy.parse(f)
        
        # Extract track points
        for track in gpx.tracks:
            for segment in track.segments:
                for point in segment.points:
                    self.track_points.append({
                        'latitude': point.latitude,
                        'longitude': point.longitude,
                        'elevation': point.elevation,
                        'time': point.time
                    })
        
        # Calculate track duration
        if len(self.track_points) >= 2:
            start_time = self.track_points[0]['time']
            end_time = self.track_points[-1]['time']
            self.duration = (end_time - start_time).total_seconds()
        
        print(f"✅ Loaded {len(self.track_points)} GPS track points")
        print(f"   Track duration: {self.duration:.1f} seconds")
    
    def sync_detection(self, timestamp_sec: float, 
                      video_start_time: Optional[datetime] = None) -> Dict:
        """
        Get GPS coordinates for a detection based on timestamp.
        
        Args:
            timestamp_sec: Detection timestamp in video (seconds)
            video_start_time: Start time of video recording
                
        Returns:
            Dict with latitude, longitude, elevation
        """
        if not self.track_points or video_start_time is None:
            return {
                'latitude': None,
                'longitude': None,
                'elevation': None,
                'synchronized': False
            }
        
        # Calculate actual time
        detection_time = video_start_time + timedelta(seconds=timestamp_sec)
        
        # Find closest track point
        closest_point = min(
            self.track_points,
            key=lambda p: abs((p['time'] - detection_time).total_seconds())
        )
        
        # Check if match is within reasonable tolerance (5 seconds)
        time_diff = abs((closest_point['time'] - detection_time).total_seconds())
        synchronized = time_diff < 5.0
        
        return {
            'latitude': closest_point['latitude'],
            'longitude': closest_point['longitude'],
            'elevation': closest_point['elevation'],
            'time_diff_sec': time_diff,
            'synchronized': synchronized
        }
    
    def sync_all_detections(self, detections: List[Dict], 
                           video_start_time: Optional[datetime] = None) -> List[Dict]:
        """
        Synchronize all detections with GPS coordinates.
        
        Args:
            detections: List of detection dicts
            video_start_time: Start time of video recording
                
        Returns:
            List of detections with GPS coordinates added
        """
        synced = []
        
        for detection in detections:
            timestamp = detection.get('timestamp_sec', 0)
            gps_data = self.sync_detection(timestamp, video_start_time)
            
            synced_detection = detection.copy()
            synced_detection.update({
                'gps_latitude': gps_data['latitude'],
                'gps_longitude': gps_data['longitude'],
                'gps_elevation': gps_data['elevation'],
                'gps_synchronized': gps_data['synchronized']
            })
            synced.append(synced_detection)
        
        return synced


class SimulatedGPSSynchronizer:
    """
    Simulated GPS synchronizer for testing (when no GPX file available).
    Generates realistic but simulated coordinates.
    """
    
    def __init__(self, start_latitude: float = 30.7333, 
                 start_longitude: float = 76.7794):
        """
        Initialize simulated GPS.
        
        Args:
            start_latitude: Starting latitude (Chandigarh default)
            start_longitude: Starting longitude (Chandigarh default)
        """
        self.start_lat = start_latitude
        self.start_lon = start_longitude
    
    def sync_detection(self, timestamp_sec: float, 
                      speed_kmh: float = 30.0) -> Dict:
        """
        Generate simulated GPS coordinates.
        
        Args:
            timestamp_sec: Detection timestamp (seconds)
            speed_kmh: Assumed vehicle speed (km/h)
            
        Returns:
            Dict with simulated GPS coordinates
        """
        # Speed: 30 km/h = 8.33 m/s = 0.0000833 degrees/sec (approx)
        speed_deg_per_sec = speed_kmh / 111.32 / 3600  # Convert to deg/sec
        
        lat = self.start_lat + (timestamp_sec * speed_deg_per_sec / 1.5)
        lon = self.start_lon + (timestamp_sec * speed_deg_per_sec)
        
        return {
            'latitude': round(lat, 6),
            'longitude': round(lon, 6),
            'elevation': 100.0,
            'synchronized': True
        }
    
    def sync_all_detections(self, detections: List[Dict]) -> List[Dict]:
        """
        Synchronize all detections with simulated GPS.
        
        Args:
            detections: List of detection dicts
            
        Returns:
            List of detections with GPS coordinates added
        """
        synced = []
        
        for detection in detections:
            timestamp = detection.get('timestamp_sec', 0)
            gps_data = self.sync_detection(timestamp)
            
            synced_detection = detection.copy()
            synced_detection.update({
                'gps_latitude': gps_data['latitude'],
                'gps_longitude': gps_data['longitude'],
                'gps_elevation': gps_data['elevation'],
                'gps_synchronized': gps_data['synchronized'],
                'gps_simulated': True
            })
            synced.append(synced_detection)
        
        return synced
