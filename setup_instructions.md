Video Downloader Setup Instructions
Step-by-Step Installation Guide
Prerequisites
Python 3.8 or higher installed on your computer
Command prompt/terminal access
Step 1: Download the Project Files
Download all the project files to a folder on your computer
Make sure you have these files:
main.py
cli_interface.py
downloader.py
queue_manager.py
settings_manager.py
utils.py
Step 2: Open Command Prompt/Terminal
Windows: Press Win + R, type cmd, press Enter
Mac: Press Cmd + Space, type "Terminal", press Enter
Linux: Press Ctrl + Alt + T
Step 3: Navigate to Project Folder
cd "path/to/your/project/folder"
For your case:

cd "J:\Personal stuffs (jj')\JJ's projects\VideoFetch\VideoFetch"
Step 4: Install Required Packages
Run these commands one by one:

pip install yt-dlp
pip install tqdm
pip install requests
pip install curl-cffi
pip install ffmpeg-python
Alternative (if pip doesn't work):

python -m pip install yt-dlp tqdm requests curl-cffi ffmpeg-python
What these packages do:

yt-dlp: Main video downloader engine
tqdm: Progress bars for downloads
requests: HTTP requests for stream validation
curl-cffi: Bypasses Cloudflare anti-bot protection
ffmpeg-python: Handles M3U8 stream processing
Step 5: Run the Video Downloader
python main.py
Step 6: Using the Application
Once running, you can:

Paste any video URL to start downloading
Type help to see all commands
Type settings to view current settings
Type output /path/to/folder to change download location
Type quality high or quality half or quality worst to change quality
Type workers 4 to change number of download threads
Type quit to exit
Common Issues & Solutions
Issue: "Python is not recognized"
Solution: Install Python from python.org and make sure to check "Add Python to PATH" during installation.

Issue: "pip is not recognized"
Solution:

python -m ensurepip --upgrade
Issue: Permission denied
Solution: Run command prompt as Administrator (Windows) or use sudo (Mac/Linux).

Issue: SSL Certificate errors
Solution:

pip install --trusted-host pypi.org --trusted-host pypi.python.org --trusted-host files.pythonhosted.org yt-dlp tqdm
Example Usage
Start the application:

python main.py --workers 4 --quality high
Paste a YouTube URL:

📥 Enter URL or command: https://www.youtube.com/watch?v=example
✅ Added to queue: https://www.youtube.com/watch?v=example
Change settings:

📥 Enter URL or command: output C:\Downloads\MyVideos
✅ Output directory updated to C:\Downloads\MyVideos
Check queue status:

📥 Enter URL or command: queue
Supported Video Platforms
YouTube (videos and playlists)
Vimeo
Facebook
Instagram
TikTok
Twitter
M3U8 streams
Direct MP4/WEBM links
Many more via yt-dlp