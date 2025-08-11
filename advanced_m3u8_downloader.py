"""
Advanced M3U8 Downloader
Based on N_m3u8DL-CLI functionality for robust M3U8 stream downloading
"""

import os
import re
import json
import threading
import time
import hashlib
from pathlib import Path
from urllib.parse import urljoin, urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from Crypto.Cipher import AES
from Crypto.Util import Counter
import subprocess
from utils import sanitize_filename, format_file_size

class SegmentInfo:
    """Information about a single M3U8 segment"""
    
    def __init__(self, index, uri, duration=0.0, key=None, iv=None, byterange=None):
        self.index = index
        self.uri = uri
        self.duration = duration
        self.key = key
        self.iv = iv
        self.byterange = byterange
        self.downloaded = False
        self.file_path = None
        self.retry_count = 0

class M3U8Parser:
    """Advanced M3U8 playlist parser"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
    
    def parse_m3u8(self, url):
        """Parse M3U8 playlist and extract segment information"""
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            content = response.text
            
            # Check if it's a master playlist (contains EXT-X-STREAM-INF)
            if '#EXT-X-STREAM-INF' in content:
                return self._parse_master_playlist(content, url)
            else:
                return self._parse_media_playlist(content, url)
                
        except Exception as e:
            raise Exception(f"Failed to parse M3U8: {e}")
    
    def _parse_master_playlist(self, content, base_url):
        """Parse master playlist and return the best quality stream"""
        lines = content.strip().split('\n')
        streams = []
        
        for i, line in enumerate(lines):
            if line.startswith('#EXT-X-STREAM-INF:'):
                # Parse stream info
                bandwidth = 0
                resolution = ""
                
                bandwidth_match = re.search(r'BANDWIDTH=(\d+)', line)
                if bandwidth_match:
                    bandwidth = int(bandwidth_match.group(1))
                
                resolution_match = re.search(r'RESOLUTION=(\d+x\d+)', line)
                if resolution_match:
                    resolution = resolution_match.group(1)
                
                # Next line should contain the stream URL
                if i + 1 < len(lines):
                    stream_url = lines[i + 1].strip()
                    if not stream_url.startswith('#'):
                        full_url = urljoin(base_url, stream_url)
                        streams.append({
                            'url': full_url,
                            'bandwidth': bandwidth,
                            'resolution': resolution
                        })
        
        if not streams:
            raise Exception("No streams found in master playlist")
        
        # Select the best quality stream
        best_stream = max(streams, key=lambda x: x['bandwidth'])
        print(f"Selected stream: {best_stream['resolution']} ({best_stream['bandwidth']} bps)")
        
        # Parse the selected stream
        return self.parse_m3u8(best_stream['url'])
    
    def _parse_media_playlist(self, content, base_url):
        """Parse media playlist and extract segments"""
        lines = content.strip().split('\n')
        segments = []
        
        current_key = None
        current_iv = None
        segment_index = 0
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            # Parse encryption key
            if line.startswith('#EXT-X-KEY:'):
                key_info = self._parse_key_line(line, base_url)
                current_key = key_info.get('key')
                current_iv = key_info.get('iv')
            
            # Parse segment info
            elif line.startswith('#EXTINF:'):
                duration = 0.0
                duration_match = re.search(r'#EXTINF:([\d.]+)', line)
                if duration_match:
                    duration = float(duration_match.group(1))
                
                # Next line should be the segment URL
                if i + 1 < len(lines):
                    segment_url = lines[i + 1].strip()
                    if not segment_url.startswith('#'):
                        full_url = urljoin(base_url, segment_url)
                        
                        segment = SegmentInfo(
                            index=segment_index,
                            uri=full_url,
                            duration=duration,
                            key=current_key,
                            iv=current_iv
                        )
                        segments.append(segment)
                        segment_index += 1
                        i += 1  # Skip the URL line
            
            i += 1
        
        return {
            'segments': segments,
            'total_duration': sum(seg.duration for seg in segments),
            'is_live': '#EXT-X-ENDLIST' not in content
        }
    
    def _parse_key_line(self, line, base_url):
        """Parse EXT-X-KEY line and fetch encryption key"""
        key_info = {}
        
        # Extract method
        method_match = re.search(r'METHOD=([^,]+)', line)
        if method_match:
            method = method_match.group(1)
            if method == 'NONE':
                return key_info
        
        # Extract key URI
        uri_match = re.search(r'URI="([^"]+)"', line)
        if uri_match:
            key_uri = urljoin(base_url, uri_match.group(1))
            try:
                response = self.session.get(key_uri, timeout=10)
                response.raise_for_status()
                key_info['key'] = response.content
            except Exception as e:
                print(f"Failed to fetch encryption key: {e}")
        
        # Extract IV
        iv_match = re.search(r'IV=0x([0-9A-Fa-f]+)', line)
        if iv_match:
            key_info['iv'] = bytes.fromhex(iv_match.group(1))
        
        return key_info

class AdvancedM3U8Downloader:
    """Advanced M3U8 downloader with segment-based downloading"""
    
    def __init__(self, output_dir, max_workers=8, max_retries=3):
        self.output_dir = Path(output_dir)
        self.max_workers = max_workers
        self.max_retries = max_retries
        self.parser = M3U8Parser()
        self.session = requests.Session()
        self.downloaded_segments = 0
        self.total_segments = 0
        self.download_lock = threading.Lock()
        
        # Setup session with retry and timeout
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
    
    def download_m3u8(self, url, output_filename=None):
        """Download M3U8 stream"""
        try:
            print(f"Parsing M3U8 playlist: {url}")
            playlist_info = self.parser.parse_m3u8(url)
            
            segments = playlist_info['segments']
            self.total_segments = len(segments)
            
            if not segments:
                raise Exception("No segments found in playlist")
            
            print(f"Found {self.total_segments} segments")
            print(f"Total duration: {playlist_info['total_duration']:.2f} seconds")
            
            # Create output directory
            self.output_dir.mkdir(parents=True, exist_ok=True)
            
            # Create segments directory
            segments_dir = self.output_dir / "segments"
            segments_dir.mkdir(exist_ok=True)
            
            # Download segments
            print("Downloading segments...")
            self._download_segments(segments, segments_dir)
            
            # Merge segments
            if output_filename is None:
                output_filename = f"video_{int(time.time())}.mp4"
            
            output_path = self.output_dir / output_filename
            print(f"Merging segments to: {output_path}")
            self._merge_segments(segments, segments_dir, output_path)
            
            # Cleanup segments if merge was successful
            if output_path.exists():
                print("Cleaning up temporary files...")
                self._cleanup_segments(segments_dir)
                print(f"Download completed: {output_path}")
                return str(output_path)
            else:
                raise Exception("Failed to merge segments")
                
        except Exception as e:
            print(f"M3U8 download failed: {e}")
            raise
    
    def _download_segments(self, segments, segments_dir):
        """Download all segments using thread pool"""
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all download tasks
            future_to_segment = {
                executor.submit(self._download_segment, segment, segments_dir): segment
                for segment in segments
            }
            
            # Process completed downloads
            for future in as_completed(future_to_segment):
                segment = future_to_segment[future]
                try:
                    result = future.result()
                    if result:
                        with self.download_lock:
                            self.downloaded_segments += 1
                            progress = (self.downloaded_segments / self.total_segments) * 100
                            print(f"\rProgress: {self.downloaded_segments}/{self.total_segments} ({progress:.1f}%)", end='', flush=True)
                except Exception as e:
                    print(f"\nFailed to download segment {segment.index}: {e}")
        
        print()  # New line after progress
    
    def _download_segment(self, segment, segments_dir):
        """Download a single segment with retry logic"""
        filename = f"segment_{segment.index:06d}.ts"
        file_path = segments_dir / filename
        
        # Skip if already downloaded
        if file_path.exists():
            segment.file_path = file_path
            segment.downloaded = True
            return True
        
        for attempt in range(self.max_retries):
            try:
                # Download segment
                response = self.session.get(segment.uri, timeout=30, stream=True)
                response.raise_for_status()
                
                # Write to temporary file first
                temp_path = file_path.with_suffix('.tmp')
                with open(temp_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                
                # Decrypt if necessary
                if segment.key:
                    self._decrypt_segment(temp_path, segment)
                
                # Move to final location
                temp_path.rename(file_path)
                
                segment.file_path = file_path
                segment.downloaded = True
                return True
                
            except Exception as e:
                segment.retry_count += 1
                if attempt == self.max_retries - 1:
                    print(f"\nFailed to download segment {segment.index} after {self.max_retries} attempts: {e}")
                    return False
                else:
                    time.sleep(1)  # Wait before retry
        
        return False
    
    def _decrypt_segment(self, file_path, segment):
        """Decrypt AES-encrypted segment"""
        if not segment.key:
            return
        
        try:
            with open(file_path, 'rb') as f:
                encrypted_data = f.read()
            
            # Prepare IV (use segment index if not provided)
            iv = segment.iv
            if not iv:
                iv = segment.index.to_bytes(16, byteorder='big')
            
            # Decrypt using AES-128-CBC
            cipher = AES.new(segment.key, AES.MODE_CBC, iv)
            decrypted_data = cipher.decrypt(encrypted_data)
            
            # Remove PKCS7 padding
            padding_length = decrypted_data[-1]
            if padding_length <= 16:
                decrypted_data = decrypted_data[:-padding_length]
            
            # Write decrypted data back
            with open(file_path, 'wb') as f:
                f.write(decrypted_data)
                
        except Exception as e:
            print(f"Failed to decrypt segment {segment.index}: {e}")
    
    def _merge_segments(self, segments, segments_dir, output_path):
        """Merge segments using ffmpeg"""
        # Create file list for ffmpeg
        file_list_path = segments_dir / "file_list.txt"
        
        with open(file_list_path, 'w') as f:
            for segment in segments:
                if segment.downloaded and segment.file_path and segment.file_path.exists():
                    # Use relative path for ffmpeg
                    rel_path = segment.file_path.relative_to(segments_dir)
                    f.write(f"file '{rel_path}'\n")
        
        # Run ffmpeg to concatenate
        ffmpeg_cmd = [
            'ffmpeg',
            '-f', 'concat',
            '-safe', '0',
            '-i', str(file_list_path),
            '-c', 'copy',
            '-y',  # Overwrite output file
            str(output_path)
        ]
        
        try:
            result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True, cwd=segments_dir)
            if result.returncode != 0:
                # Try alternative method if ffmpeg concat fails
                print("ffmpeg concat failed, trying binary merge...")
                self._binary_merge_segments(segments, output_path)
        except FileNotFoundError:
            print("ffmpeg not found, using binary merge...")
            self._binary_merge_segments(segments, output_path)
    
    def _binary_merge_segments(self, segments, output_path):
        """Fallback: merge segments by binary concatenation"""
        with open(output_path, 'wb') as output_file:
            for segment in segments:
                if segment.downloaded and segment.file_path and segment.file_path.exists():
                    with open(segment.file_path, 'rb') as segment_file:
                        output_file.write(segment_file.read())
    
    def _cleanup_segments(self, segments_dir):
        """Remove temporary segment files"""
        try:
            import shutil
            shutil.rmtree(segments_dir)
        except Exception as e:
            print(f"Warning: Failed to cleanup segments directory: {e}")