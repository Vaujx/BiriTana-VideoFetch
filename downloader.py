"""
Video Downloader Engine
Handles multi-threaded downloading with yt-dlp
"""

import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import yt_dlp
from tqdm import tqdm
from utils import sanitize_filename, format_file_size
from m3u8_handler import M3U8Handler
from advanced_m3u8_downloader import AdvancedM3U8Downloader

class VideoDownloader:
    """Multi-threaded video downloader using yt-dlp"""
    
    def __init__(self, settings_manager, queue_manager):
        self.settings_manager = settings_manager
        self.queue_manager = queue_manager
        self.executor = None
        self.active_downloads = {}
        self.download_lock = threading.Lock()
        self.running = False
        self.download_thread = None
        self.m3u8_handler = M3U8Handler()
        self.advanced_m3u8_downloader = None
        
        # yt-dlp configuration
        self.ydl_opts_base = {
            'quiet': True,
            'no_warnings': True,
            'extractaudio': False,
            'ignoreerrors': True,
            'retries': 3,
            'extractor_args': {
                'generic': {'impersonate': 'chrome'},
                'youtube': {'player_client': ['android', 'web']},
            },
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            },
        }
    
    def start(self):
        """Start the download engine"""
        if not self.running:
            self.running = True
            self.download_thread = threading.Thread(target=self._download_worker, daemon=True)
            self.download_thread.start()
    
    def shutdown(self):
        """Shutdown the download engine gracefully"""
        self.running = False
        if self.executor:
            self.executor.shutdown(wait=True)
        
        # Save queue state
        self.queue_manager.save_queue()
    
    def update_worker_count(self, count):
        """Update the number of worker threads"""
        if self.executor:
            self.executor.shutdown(wait=False)
        self.executor = ThreadPoolExecutor(max_workers=count)
    
    def is_running(self):
        """Check if downloader is currently running"""
        return self.running and len(self.active_downloads) > 0
    
    def get_active_downloads(self):
        """Get list of currently active downloads"""
        with self.download_lock:
            return list(self.active_downloads.values())
    
    def _download_worker(self):
        """Main download worker thread"""
        worker_count = self.settings_manager.get_worker_count()
        self.executor = ThreadPoolExecutor(max_workers=worker_count)
        
        while self.running:
            try:
                # Get next URL from queue
                url = self.queue_manager.get_next_url()
                if not url:
                    time.sleep(1)
                    continue
                
                # Submit download task
                future = self.executor.submit(self._download_video, url)
                
                # Don't overwhelm the queue
                time.sleep(0.1)
                
            except Exception as e:
                print(f"❌ Error in download worker: {e}")
                time.sleep(1)
    
    def _download_video(self, url):
        """Download a single video"""
        download_id = id(threading.current_thread())
        
        try:
            # Add to active downloads
            with self.download_lock:
                self.active_downloads[download_id] = {
                    'url': url,
                    'progress': 0,
                    'speed': '0 B/s',
                    'status': 'Starting...'
                }
            
            # Mark as downloading in queue
            self.queue_manager.mark_downloading(url)
            
            # Check if this is a direct M3U8 stream for advanced handling
            if self.m3u8_handler.is_m3u8_url(url):
                print(f"\n🔗 Detected M3U8 stream, using advanced downloader")
                self._download_m3u8_advanced(url, download_id)
            else:
                # Use yt-dlp for regular videos
                self._download_with_ytdlp(url, download_id)
            
            # Mark as completed
            self.queue_manager.mark_completed(url)
            print(f"\n 	⸜( ´ ꒳ ` )⸝ Completed: {url}")
            
        except Exception as e:
            error_msg = str(e)
            
            # Check for specific Cloudflare error and provide helpful message
            if "HTTP Error 403" in error_msg and "Cloudflare" in error_msg:
                enhanced_msg = f"Cloudflare protection detected. Try: pip install curl-cffi"
                print(f"\n🛡️  Cloudflare Protection: {url}")
                print("   💡 To bypass this, install: pip install curl-cffi")
                self.queue_manager.mark_failed(url, enhanced_msg)
            elif self.m3u8_handler.is_m3u8_url(url):
                # Enhanced M3U8 error handling with diagnosis
                diagnosis = self.m3u8_handler.diagnose_m3u8_issues(url, error_msg)
                enhanced_msg = f"M3U8 stream issue: {error_msg}"
                print(f"\n🔗 M3U8 Stream Issue: {url}")
                for diag_line in diagnosis:
                    print(f"   {diag_line}")
                self.queue_manager.mark_failed(url, enhanced_msg)
            else:
                # Mark as failed
                self.queue_manager.mark_failed(url, error_msg)
                print(f"\n	╮(￣ω￣;)╭  Failed: {url} - {e}")
        
        finally:
            # Remove from active downloads
            with self.download_lock:
                if download_id in self.active_downloads:
                    del self.active_downloads[download_id]
    
    def _download_m3u8_advanced(self, url, download_id):
        """Download M3U8 stream using advanced downloader"""
        try:
            # Update status
            with self.download_lock:
                if download_id in self.active_downloads:
                    self.active_downloads[download_id]['status'] = 'Parsing M3U8...'
            
            # Initialize advanced M3U8 downloader
            output_dir = self.settings_manager.get_output_directory()
            worker_count = min(self.settings_manager.get_worker_count(), 8)  # Limit for M3U8
            
            m3u8_downloader = AdvancedM3U8Downloader(
                output_dir=output_dir,
                max_workers=worker_count,
                max_retries=3
            )
            
            # Generate output filename
            import hashlib
            url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
            output_filename = f"m3u8_video_{url_hash}.mp4"
            
            # Update status
            with self.download_lock:
                if download_id in self.active_downloads:
                    self.active_downloads[download_id]['status'] = 'Downloading segments...'
            
            # Download the M3U8 stream
            output_path = m3u8_downloader.download_m3u8(url, output_filename)
            
            print(f"✅ M3U8 download completed: {output_path}")
            
        except Exception as e:
            raise Exception(f"Advanced M3U8 download failed: {e}")
    
    def _download_with_ytdlp(self, url, download_id):
        """Download using yt-dlp"""
        # Get video info first
        info = self._get_video_info(url)
        if not info:
            raise Exception("Failed to extract video information")
        
        # Prepare download options
        ydl_opts = self._prepare_download_options(info, download_id, url)
        
        # Download the video
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
    
    def _get_video_info(self, url):
        """Extract video information without downloading"""
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'skip_download': True,
                'ignoreerrors': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                return info
        except Exception as e:
            print(f" (°ロ°) !  Failed to extract info for {url}: {e}")
            return None
    
    def _prepare_download_options(self, info, download_id, url):
        """Prepare yt-dlp options for download"""
        output_dir = self.settings_manager.get_output_directory()
        quality = self.settings_manager.get_quality_preference()
        
        # Create output directory if it doesn't exist
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        # Set output template
        title = sanitize_filename(info.get('title', 'video'))
        ext = info.get('ext', 'mp4')
        output_template = str(Path(output_dir) / f"{title}.%(ext)s")
        
        # Quality format selection
        format_selector = self._get_format_selector(quality)
        
        # Progress hook
        def progress_hook(d):
            if d['status'] == 'downloading':
                try:
                    downloaded = d.get('downloaded_bytes', 0)
                    total = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
                    speed = d.get('speed', 0)
                    
                    if total > 0:
                        progress = (downloaded / total) * 100
                        speed_str = format_file_size(speed) + '/s' if speed else '0 B/s'
                        
                        with self.download_lock:
                            if download_id in self.active_downloads:
                                self.active_downloads[download_id].update({
                                    'progress': progress,
                                    'speed': speed_str,
                                    'status': 'Downloading'
                                })
                except:
                    pass
        
        # Base options
        ydl_opts = {
            **self.ydl_opts_base,
            'format': format_selector,
            'outtmpl': output_template,
            'progress_hooks': [progress_hook],
            'merge_output_format': 'mp4',
            'writesubtitles': False,
            'writeautomaticsub': False,
            'fragment_retries': 10,
            'hls_prefer_native': True,
        }
        
        # Enhanced options for M3U8 streams
        if self.m3u8_handler.is_m3u8_url(url):
            m3u8_opts = self.m3u8_handler.get_yt_dlp_options_for_m3u8(url)
            ydl_opts.update(m3u8_opts)
        
        return ydl_opts
    
    def _get_format_selector(self, quality):
        """Get format selector based on quality preference"""
        if quality == 'high':
            # Try to get best MP4/M3U8 format with good quality
            return 'best[height<=1080][ext=mp4]/best[height<=1080]/best[protocol^=m3u8]/best'
        elif quality == 'half':
            # Medium quality with preference for common formats
            return 'best[height<=720][ext=mp4]/best[height<=720]/best[protocol^=m3u8]/best'
        elif quality == 'worst':
            # Lowest quality but still prefer common formats
            return 'worst[ext=mp4]/worst[protocol^=m3u8]/worst'
        else:
            return 'best[ext=mp4]/best[protocol^=m3u8]/best'
