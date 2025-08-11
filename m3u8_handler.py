"""
M3U8 Stream Handler
Enhanced handling for M3U8 streams with authentication and error recovery
"""

import re
import requests
from urllib.parse import urljoin, urlparse
from pathlib import Path

class M3U8Handler:
    """Enhanced M3U8 stream handler"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': '*/*',
            'Accept-Encoding': 'gzip, deflate, br',
            'Accept-Language': 'en-US,en;q=0.9',
            'Cache-Control': 'no-cache',
            'Pragma': 'no-cache',
        })
    
    def is_m3u8_url(self, url):
        """Check if URL is an M3U8/HLS stream"""
        url_lower = url.lower()
        return (url_lower.endswith('.m3u8') or 
                'm3u8' in url_lower or 
                url_lower.endswith('.m3u') or
                'hls' in url_lower or
                'application/vnd.apple.mpegurl' in url_lower or
                'application/x-mpegurl' in url_lower)
    
    def validate_m3u8_stream(self, url):
        """Validate M3U8 stream accessibility"""
        try:
            # Try to access the M3U8 playlist
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                content = response.text
                
                # Check if it's a valid M3U8 playlist
                if '#EXTM3U' in content:
                    return True, "Valid M3U8 stream"
                else:
                    return False, "Not a valid M3U8 playlist"
            
            elif response.status_code == 403:
                return False, "Access forbidden - may require authentication"
            elif response.status_code == 404:
                return False, "Stream not found"
            else:
                return False, f"HTTP {response.status_code}"
                
        except requests.exceptions.Timeout:
            return False, "Stream timeout - may be slow or unavailable"
        except requests.exceptions.ConnectionError:
            return False, "Connection failed"
        except Exception as e:
            return False, f"Validation error: {str(e)}"
    
    def get_stream_info(self, url):
        """Get information about M3U8 stream"""
        try:
            response = self.session.get(url, timeout=10)
            if response.status_code != 200:
                return None
            
            content = response.text
            info = {
                'type': 'M3U8 Stream',
                'variants': [],
                'is_live': '#EXT-X-PLAYLIST-TYPE' not in content,
                'duration': None
            }
            
            # Parse variants/quality levels
            lines = content.split('\n')
            current_bandwidth = None
            
            for i, line in enumerate(lines):
                line = line.strip()
                
                # Extract bandwidth/quality info
                if line.startswith('#EXT-X-STREAM-INF:'):
                    bandwidth_match = re.search(r'BANDWIDTH=(\d+)', line)
                    resolution_match = re.search(r'RESOLUTION=(\d+x\d+)', line)
                    
                    variant = {}
                    if bandwidth_match:
                        variant['bandwidth'] = int(bandwidth_match.group(1))
                    if resolution_match:
                        variant['resolution'] = resolution_match.group(1)
                    
                    # Next line should contain the variant URL
                    if i + 1 < len(lines):
                        variant_url = lines[i + 1].strip()
                        if variant_url and not variant_url.startswith('#'):
                            variant['url'] = urljoin(url, variant_url)
                            info['variants'].append(variant)
                
                # Check for duration
                elif line.startswith('#EXT-X-TARGETDURATION:'):
                    try:
                        info['duration'] = int(line.split(':')[1])
                    except:
                        pass
            
            return info
            
        except Exception as e:
            print(f"Error getting M3U8 info: {e}")
            return None
    
    def get_yt_dlp_options_for_m3u8(self, url):
        """Get optimized yt-dlp options for M3U8 streams"""
        stream_info = self.get_stream_info(url)
        
        options = {
            'hls_prefer_native': True,
            'hls_use_mpegts': False,
            'fragment_retries': 15,
            'skip_unavailable_fragments': True,
            'keep_fragments': False,
            'extractor_args': {
                'generic': {
                    'impersonate': 'chrome',
                },
            },
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Referer': self._get_referer_from_url(url),
            }
        }
        
        # If stream has variants, prefer higher quality
        if stream_info and stream_info.get('variants'):
            # Sort by bandwidth (quality)
            variants = sorted(stream_info['variants'], 
                            key=lambda x: x.get('bandwidth', 0), 
                            reverse=True)
            if variants:
                options['format'] = 'best[protocol^=m3u8]'
        
        return options
    
    def _get_referer_from_url(self, url):
        """Extract referer from URL"""
        try:
            parsed = urlparse(url)
            return f"{parsed.scheme}://{parsed.netloc}/"
        except:
            return "https://example.com/"
    
    def diagnose_m3u8_issues(self, url, error_message):
        """Diagnose common M3U8 issues and provide solutions"""
        diagnosis = []
        
        if "403" in error_message or "Forbidden" in error_message:
            diagnosis.append("🔒 Access forbidden - stream may require authentication")
            diagnosis.append("💡 Try: Add referer headers or authentication tokens")
        
        if "404" in error_message or "Not Found" in error_message:
            diagnosis.append("📡 Stream not found - may have expired")
            diagnosis.append("💡 Try: Check if the stream URL is still valid")
        
        if "timeout" in error_message.lower():
            diagnosis.append("⏰ Connection timeout - stream may be slow")
            diagnosis.append("💡 Try: Increase timeout or check internet connection")
        
        if "fragment" in error_message.lower():
            diagnosis.append("🧩 Fragment download issues")
            diagnosis.append("💡 Try: Enable skip_unavailable_fragments option")
        
        # Validate the stream
        is_valid, validation_msg = self.validate_m3u8_stream(url)
        if not is_valid:
            diagnosis.append(f"❌ Stream validation: {validation_msg}")
        
        return diagnosis