"""
CLI Interface for Video Downloader
Handles user input and command processing
"""

import re
import threading
import time
from utils import validate_url, format_file_size, format_duration
from m3u8_handler import M3U8Handler

class CLIInterface:
    """Command-line interface for the video downloader"""
    
    def __init__(self, downloader, queue_manager, settings_manager):
        self.downloader = downloader
        self.queue_manager = queue_manager
        self.settings_manager = settings_manager
        self.running = True
        self.m3u8_handler = M3U8Handler()
        
        # Start background status updater
        self.status_thread = threading.Thread(target=self._status_updater, daemon=True)
        self.status_thread.start()
    
    def run(self):
        """Main CLI loop"""
        while self.running:
            try:
                user_input = input("(･ω<)☆  Enter URL or command: ").strip()
                
                if not user_input:
                    continue
                
                self._process_input(user_input)
                
            except EOFError:
                break
            except KeyboardInterrupt:
                break
        
        self.running = False
        print("\n (ᗒᗣᗕ)՞ Shutting down...")
        self.downloader.shutdown()
    
    def _process_input(self, user_input):
        """Process user input commands or URLs"""
        command = user_input.lower()
        
        # Handle commands
        if command in ['quit', 'exit', 'q']:
            self.running = False
            return
        
        elif command == 'help':
            self._show_help()
            return
        
        elif command == 'status':
            self._show_detailed_status()
            return
        
        elif command == 'queue':
            self.queue_manager.display_queue_status()
            return
        
        elif command == 'clear':
            self.queue_manager.clear_queue()
            print("✅ Queue cleared!")
            return
        
        elif command == 'settings':
            self._show_settings()
            return
        
        elif command.startswith('workers '):
            try:
                count = int(command.split()[1])
                if count > 0:
                    self.settings_manager.set_worker_count(count)
                    self.downloader.update_worker_count(count)
                    print(f"✅ Worker count updated to {count}")
                else:
                    print("❌ Worker count must be positive")
            except (ValueError, IndexError):
                print("❌ Invalid worker count. Usage: workers <number>")
            return
        
        elif command.startswith('quality '):
            try:
                quality = command.split()[1]
                if quality in ['high', 'half', 'worst']:
                    self.settings_manager.set_quality_preference(quality)
                    print(f"✅ Quality preference updated to {quality}")
                else:
                    print("❌ Invalid quality. Use: high, half, or worst")
            except IndexError:
                print("❌ Missing quality parameter. Usage: quality <high|half|worst>")
            return
        
        elif command.startswith('output '):
            try:
                output_dir = ' '.join(command.split()[1:])
                self.settings_manager.set_output_directory(output_dir)
                print(f"✅ Output directory updated to {output_dir}")
            except IndexError:
                print("❌ Missing output directory. Usage: output <path>")
            return
        
        elif command.startswith('test '):
            try:
                test_url = command.split(' ', 1)[1]
                self._test_stream(test_url)
            except IndexError:
                print("❌ Missing URL. Usage: test <url>")
            return
        
        elif command.startswith('m3u8 ') or command.startswith('hls '):
            try:
                stream_url = command.split(' ', 1)[1]
                self._download_m3u8_direct(stream_url)
            except IndexError:
                print("❌ Missing URL. Usage: m3u8/hls <url>")
            return
        
        # Handle URLs
        if validate_url(user_input):
            self.queue_manager.add_url(user_input)
            print(f"✅ Added to queue: {user_input}")
            
            # Start downloading if not already running
            if not self.downloader.is_running():
                self.downloader.start()
        else:
            print("❌ Invalid URL or command. Type 'help' for available commands.")
    
    def _show_help(self):
        """Display help information"""
        help_text = """
 ( ´ ▽ ` ) Available Commands:

  help                    - Show this help message
  status                  - Show detailed download status
  queue                   - Show current queue
  clear                   - Clear the queue
  settings                - Show current settings
  workers <number>        - Set number of download workers
  quality <high|half|worst> - Set video quality preference
  output <path>           - Set output directory
  test <url>              - Test stream accessibility (M3U8/video)
  m3u8/hls <url>          - Force download M3U8/HLS with advanced downloader
  quit/exit/q            - Exit the application

 	( ´ ω ` )ノﾞ URL Support:
     
  - YouTube videos and playlists
  - Vimeo videos
  - M3U8/HLS streams (with advanced downloader & Cloudflare bypass)
  - MP4 direct links and live streams
  - Encrypted content with AES decryption
  - Many other video platforms supported by yt-dlp

    18++ contents 	(⁄ ⁄•⁄ω⁄•⁄ ⁄) :

  - P**nH*b , XV*D , X*xx 
  - get the hls link or m3u8 then paste in the CLI 

 	(*￣▽￣)b Tips:
     
  - Paste multiple URLs quickly - they'll be queued automatically
  - Downloads run in parallel based on worker count
  - Queue persists between application restarts
  - Use 'test <url>' to check if M3U8/HLS streams are accessible
  - Use 'm3u8 <url>' or 'hls <url>' to force advanced stream downloading
        """
        print(help_text)
    
    def _show_detailed_status(self):
        """Show detailed download and queue status"""
        active_downloads = self.downloader.get_active_downloads()
        queue_stats = self.queue_manager.get_queue_stats()
        
        print("\n📊 Detailed Status:")
        print("=" * 50)
        
        # Active downloads
        if active_downloads:
            print("🔄 Active Downloads:")
            for i, download in enumerate(active_downloads, 1):
                url = download.get('url', 'Unknown')
                progress = download.get('progress', 0)
                speed = download.get('speed', 'Unknown')
                print(f"  {i}. {url[:60]}...")
                print(f"     Progress: {progress:.1f}% | Speed: {speed}")
        else:
            print("🔄 No active downloads")
        
        print(f"\n📋 Queue Stats:")
        print(f"  Pending: {queue_stats['pending']}")
        print(f"  Completed: {queue_stats['completed']}")
        print(f"  Failed: {queue_stats['failed']}")
        print(f"  Total: {queue_stats['total']}")
        
        print("=" * 50)
    
    def _show_settings(self):
        """Show current settings"""
        settings = self.settings_manager.get_all_settings()
        
        print("\n⚙️  Current Settings:")
        print("=" * 30)
        print(f"Output Directory: {settings['output_directory']}")
        print(f"Quality Preference: {settings['quality_preference']}")
        print(f"Worker Count: {settings['worker_count']}")
        print("=" * 30)
    
    def _status_updater(self):
        """Background thread to update status periodically"""
        while self.running:
            try:
                # Update queue display if there are active downloads
                if self.downloader.is_running():
                    active_count = len(self.downloader.get_active_downloads())
                    queue_stats = self.queue_manager.get_queue_stats()
                    
                    if active_count > 0:
                        status_line = f"\r🔄 Active: {active_count} | Pending: {queue_stats['pending']} | Completed: {queue_stats['completed']}"
                        print(status_line, end='', flush=True)
                
                time.sleep(2)
            except:
                break
    
    def _test_stream(self, url):
        """Test stream accessibility and show information"""
        print(f"🔍 Testing stream: {url}")
        
        if self.m3u8_handler.is_m3u8_url(url):
            print("🔗 Detected M3U8 stream")
            
            # Validate stream
            is_valid, message = self.m3u8_handler.validate_m3u8_stream(url)
            
            if is_valid:
                print(f"✅ Stream is accessible: {message}")
                
                # Get stream info
                info = self.m3u8_handler.get_stream_info(url)
                if info:
                    print(f"📊 Stream Type: {info['type']}")
                    print(f"🔴 Is Live: {'Yes' if info['is_live'] else 'No'}")
                    
                    if info['duration']:
                        print(f"⏱️  Target Duration: {info['duration']}s")
                    
                    if info['variants']:
                        print(f"🎥 Available Qualities: {len(info['variants'])} variants")
                        for i, variant in enumerate(info['variants'][:3], 1):  # Show first 3
                            bandwidth = variant.get('bandwidth', 0)
                            resolution = variant.get('resolution', 'Unknown')
                            print(f"   {i}. {resolution} ({bandwidth:,} bps)")
                        
                        if len(info['variants']) > 3:
                            print(f"   ... and {len(info['variants']) - 3} more")
                
            else:
                print(f"❌ Stream is not accessible: {message}")
                diagnosis = self.m3u8_handler.diagnose_m3u8_issues(url, message)
                for diag_line in diagnosis:
                    print(f"   {diag_line}")
        else:
            print("📹 Testing regular video URL...")
            if validate_url(url):
                print("✅ URL format is valid")
                print("💡 Try adding it to download queue to test further")
            else:
                print("❌ Invalid URL format")
    
    def _download_m3u8_direct(self, url):
        """Download M3U8/HLS using advanced downloader directly"""
        if not self.m3u8_handler.is_m3u8_url(url):
            print("❌ URL does not appear to be an M3U8/HLS stream")
            return
        
        print(f"🔗 Starting advanced M3U8/HLS download: {url}")
        
        try:
            # Import the advanced downloader
            from advanced_m3u8_downloader import AdvancedM3U8Downloader
            
            # Initialize downloader
            output_dir = self.settings_manager.get_output_directory()
            worker_count = self.settings_manager.get_worker_count()
            
            downloader = AdvancedM3U8Downloader(
                output_dir=output_dir,
                max_workers=min(worker_count, 8),
                max_retries=3
            )
            
            # Generate filename
            import hashlib
            url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
            output_filename = f"m3u8_advanced_{url_hash}.mp4"
            
            # Download
            output_path = downloader.download_m3u8(url, output_filename)
            print(f"✅ Advanced M3U8 download completed: {output_path}")
            
        except Exception as e:
            print(f"❌ Advanced M3U8 download failed: {e}")
            print("💡 You may need to install additional dependencies or check the stream URL")
