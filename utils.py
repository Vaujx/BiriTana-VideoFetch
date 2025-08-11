"""
Utility functions for the video downloader
"""

import re
import string
import os
from urllib.parse import urlparse
from pathlib import Path

def validate_url(url):
    """Validate if the given string is a valid URL"""
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False

def sanitize_filename(filename):
    """Sanitize filename for safe file system storage"""
    # Remove or replace invalid characters
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    
    # Remove control characters
    filename = ''.join(char for char in filename if ord(char) >= 32)
    
    # Truncate if too long
    if len(filename) > 200:
        filename = filename[:200]
    
    # Remove leading/trailing periods and spaces
    filename = filename.strip('. ')
    
    # Ensure it's not empty
    if not filename:
        filename = "video"
    
    return filename

def format_file_size(size_bytes):
    """Format file size in human readable format"""
    if size_bytes is None or size_bytes < 0:
        return "0 B"
    
    size_bytes = int(size_bytes)
    
    if size_bytes == 0:
        return "0 B"
    
    units = ['B', 'KB', 'MB', 'GB', 'TB']
    unit_index = 0
    size = float(size_bytes)
    
    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024
        unit_index += 1
    
    if unit_index == 0:
        return f"{int(size)} {units[unit_index]}"
    else:
        return f"{size:.1f} {units[unit_index]}"

def format_duration(seconds):
    """Format duration in HH:MM:SS format"""
    if seconds is None or seconds < 0:
        return "00:00:00"
    
    seconds = int(seconds)
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    seconds = seconds % 60
    
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

def extract_video_id(url):
    """Extract video ID from common video platform URLs"""
    # YouTube
    youtube_patterns = [
        r'(?:https?://)?(?:www\.)?youtube\.com/watch\?v=([a-zA-Z0-9_-]+)',
        r'(?:https?://)?(?:www\.)?youtu\.be/([a-zA-Z0-9_-]+)',
        r'(?:https?://)?(?:www\.)?youtube\.com/embed/([a-zA-Z0-9_-]+)',
    ]
    
    for pattern in youtube_patterns:
        match = re.search(pattern, url)
        if match:
            return f"youtube_{match.group(1)}"
    
    # Vimeo
    vimeo_pattern = r'(?:https?://)?(?:www\.)?vimeo\.com/(\d+)'
    match = re.search(vimeo_pattern, url)
    if match:
        return f"vimeo_{match.group(1)}"
    
    # For other URLs, create a hash-based ID
    import hashlib
    return hashlib.md5(url.encode()).hexdigest()[:12]

def get_video_info_summary(info_dict):
    """Extract and format key information from yt-dlp info dict"""
    if not info_dict:
        return "No information available"
    
    title = info_dict.get('title', 'Unknown')
    duration = info_dict.get('duration')
    view_count = info_dict.get('view_count')
    uploader = info_dict.get('uploader', 'Unknown')
    
    summary = f"Title: {title}\n"
    summary += f"Uploader: {uploader}\n"
    
    if duration:
        summary += f"Duration: {format_duration(duration)}\n"
    
    if view_count:
        summary += f"Views: {view_count:,}\n"
    
    return summary

def create_progress_bar(current, total, width=50):
    """Create a simple text progress bar"""
    if total <= 0:
        return "[" + "?" * width + "] ???%"
    
    percentage = min(100, (current / total) * 100)
    filled_width = int((current / total) * width)
    
    bar = "█" * filled_width + "░" * (width - filled_width)
    return f"[{bar}] {percentage:.1f}%"

def is_playlist_url(url):
    """Check if URL appears to be a playlist"""
    playlist_indicators = [
        'playlist',
        'list=',
        'set=',
        'album',
        'channel',
        'user/'
    ]
    
    url_lower = url.lower()
    return any(indicator in url_lower for indicator in playlist_indicators)

def ensure_directory_exists(directory_path):
    """Ensure a directory exists, create if it doesn't"""
    try:
        Path(directory_path).mkdir(parents=True, exist_ok=True)
        return True
    except Exception as e:
        print(f"Error creating directory {directory_path}: {e}")
        return False

def get_available_formats(url):
    """Get available formats for a video URL using yt-dlp"""
    try:
        import yt_dlp
        
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'listformats': True,
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            if info and 'formats' in info and info['formats']:
                formats = []
                for fmt in info['formats']:
                    format_info = {
                        'format_id': fmt.get('format_id'),
                        'ext': fmt.get('ext'),
                        'quality': fmt.get('quality'),
                        'filesize': fmt.get('filesize'),
                        'width': fmt.get('width'),
                        'height': fmt.get('height'),
                    }
                    formats.append(format_info)
                return formats
    except Exception:
        pass
    
    return []

def clean_old_files(directory, max_age_days=30):
    """Clean old downloaded files from directory"""
    try:
        import time
        
        directory_path = Path(directory)
        if not directory_path.exists():
            return 0
        
        current_time = time.time()
        max_age_seconds = max_age_days * 24 * 60 * 60
        removed_count = 0
        
        for file_path in directory_path.iterdir():
            if file_path.is_file():
                file_age = current_time - file_path.stat().st_mtime
                if file_age > max_age_seconds:
                    try:
                        file_path.unlink()
                        removed_count += 1
                    except Exception:
                        pass
        
        return removed_count
    except Exception:
        return 0
