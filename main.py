#!/usr/bin/env python3
"""
High-Speed CLI Video Downloader
Main entry point for the application
"""

import argparse
import sys
import os
import signal
from pathlib import Path
from cli_interface import CLIInterface
from settings_manager import SettingsManager
from queue_manager import QueueManager
from downloader import VideoDownloader

def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully"""
    print("\n\n (◕‿◕✿) Shutting down gracefully...")
    sys.exit(0)

def main():
    """Main application entry point"""
    # Set up signal handler for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description="High-Speed CLI Video Downloader with Queue Management",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --workers 4 --quality high
  python main.py --output ~/Downloads/videos --quality half
  python main.py --reset-queue
        """
    )
    
    parser.add_argument(
        "--workers", "-w",
        type=int,
        default=4,
        help="Number of concurrent download workers (default: 4)"
    )
    
    parser.add_argument(
        "--quality", "-q",
        choices=["high", "half", "worst"],
        default="high",
        help="Video quality preference (default: high)"
    )
    
    parser.add_argument(
        "--output", "-o",
        type=str,
        help="Output directory for downloads"
    )
    
    parser.add_argument(
        "--reset-queue",
        action="store_true",
        help="Clear the download queue and start fresh"
    )
    
    parser.add_argument(
        "--list-queue",
        action="store_true",
        help="List current queue items and exit"
    )
    
    args = parser.parse_args()
    
    # Initialize components
    settings_manager = SettingsManager()
    
    # Update settings from command line arguments
    if args.output:
        settings_manager.set_output_directory(args.output)
    
    settings_manager.set_quality_preference(args.quality)
    settings_manager.set_worker_count(args.workers)
    
    # Initialize queue manager
    queue_manager = QueueManager()
    
    # Handle special commands
    if args.reset_queue:
        queue_manager.clear_queue()
        print("Queue cleared successfully!")
        return
    
    if args.list_queue:
        queue_manager.display_queue_status()
        return
    
    # Initialize downloader
    downloader = VideoDownloader(settings_manager, queue_manager)
    
    # Initialize CLI interface
    cli = CLIInterface(downloader, queue_manager, settings_manager)
    
    # Start the application
    print(" High-Speed Video Downloader Started!")
    print("")
    print("Created by:")
    print("")
    print("")
    print("████████╗███████╗ █████╗ ██████╗ ")
    print("╚══██╔══╝██╔════╝██╔══██╗██╔══██╗")
    print("   ██║   █████╗  ███████║██████╔╝")
    print("   ██║   ██╔══╝  ██╔══██║██╔══██╗")
    print("   ██║   ███████╗██║  ██║██║  ██║")
    print("   ╚═╝   ╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝")
    print("=" * 50)
    print(f"Workers: {args.workers}")
    print(f"Quality: {args.quality}")
    print(f"Output: {settings_manager.get_output_directory()}")
    print("=" * 50)
    print("Paste video URLs (type 'help' for commands, 'quit' to exit)")
    print()
    
    try:
        cli.run()
    except KeyboardInterrupt:
        print("\n\nShutting down gracefully...")
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
