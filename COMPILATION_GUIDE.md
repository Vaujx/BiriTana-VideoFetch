Complete Compilation Guide - Video Downloader
This guide shows you how to compile your enhanced M3U8/HLS video downloader into a standalone .exe that opens its own terminal window.

Features in Compiled Version
✅ Enhanced M3U8/HLS Support: Advanced downloader with segment-based downloading
✅ AES Decryption: Handles encrypted streams automatically
✅ Cloudflare Bypass: Built-in anti-bot protection
✅ Multi-threaded Downloads: Configurable worker count
✅ Queue Management: Persistent download queue
✅ Standalone: No Python required on target machines
✅ Dedicated Terminal: Opens its own command window

Method 1: Automated Build (Recommended)
On Windows:
# Install build tools
pip install pyinstaller pycryptodome
# Run automated build
python build_windows.py
# Or use the batch file
build.bat
The executable will be created in the dist folder.

Method 2: Manual PyInstaller Command
For Windows .exe:
pyinstaller --onefile --console --name=VideoDownloader \
    --hidden-import=yt_dlp \
    --hidden-import=requests \
    --hidden-import=tqdm \
    --hidden-import=Crypto \
    --hidden-import=curl_cffi \
    --collect-all=yt_dlp \
    --collect-all=curl_cffi \
    --noupx \
    --version-file=version_info.txt \
    main.py
For Linux (testing only):
pyinstaller --onefile --console --name=VideoDownloader main.py
Method 3: Cross-Platform Build
You can build on one platform for another using these tools:

Using Wine (Linux → Windows):
# Install Wine and Windows Python
winecfg
# Install Python in Wine environment
# Then run PyInstaller through Wine
Using GitHub Actions (Automated):
# .github/workflows/build.yml
name: Build Executable
on: [push]
jobs:
  build:
    runs-on: windows-latest
    steps:
    - uses: actions/checkout@v2
    - uses: actions/setup-python@v2
      with:
        python-version: '3.11'
    - run: pip install -r requirements_build.txt
    - run: python build_windows.py
    - uses: actions/upload-artifact@v2
      with:
        name: VideoDownloader.exe
        path: dist/VideoDownloader.exe
What Gets Included
The compiled executable includes:

✅ Python Runtime: Complete Python 3.11 environment
✅ yt-dlp: Latest version with all extractors
✅ Advanced M3U8 Downloader: Custom implementation
✅ Crypto Libraries: AES decryption support
✅ Network Tools: Cloudflare bypass, HTTP clients
✅ Progress Tracking: tqdm and custom progress bars
✅ Queue System: Persistent download management
File Sizes
Expect these approximate sizes:

Windows .exe: 80-120 MB (includes Python runtime)
Linux binary: 90-130 MB
Compressed: 30-40 MB (if using UPX, not recommended)
Distribution
Single File Distribution:
VideoDownloader.exe  (80-120 MB)
That's it! The user just needs this one file.

With Config (Optional):
VideoDownloader.exe
config.json          (optional custom settings)
Testing Your Build
Copy the .exe to a clean Windows machine (no Python)
Double-click VideoDownloader.exe
Verify it opens its own terminal window
Test commands:
help
settings
m3u8 https://example.com/stream.m3u8
Troubleshooting
Build Issues
"PyInstaller not found"

pip install pyinstaller setuptools
"Module not found during build"

pip install yt-dlp tqdm requests curl-cffi pycryptodome
"Build succeeds but exe won't run"

Try without --noupx flag
Add --debug=all to see detailed errors
Use --windowed instead of --console for GUI mode
Runtime Issues
"Antivirus blocks the exe"

Add to antivirus exceptions
Some AVs flag PyInstaller binaries as suspicious
"Missing dependencies"

The exe should be self-contained
If issues persist, try --collect-all for problematic modules
"Console window closes immediately"

This is normal for GUI apps
Use --console to keep terminal open
Add input("Press Enter to exit...") to main.py if needed
Advanced Options
Custom Icon:

--icon=icon.ico
Minimize Console:

--hide-console=minimize-late
Add Splash Screen:

--splash=splash.png
Debug Mode:

--debug=all --console
Performance Tips
Faster Startup: Use --exclude-module for unused modules
Smaller Size: Use --strip on Linux
Better Compression: Use --upx-dir (if UPX available)
Runtime Speed: Compiled apps run slightly slower than native Python
Security Notes
The executable contains your source code
Use --key for basic code obfuscation
For sensitive applications, consider professional obfuscators
The exe is not digitally signed (users may see security warnings)
Final Executable Features
Your compiled VideoDownloader.exe will:

🔥 Open its own terminal window
🔥 Download M3U8/HLS streams with encryption support
🔥 Handle Cloudflare protection automatically
🔥 Support multi-threaded downloads
🔥 Persist download queue between sessions
🔥 Work on any Windows machine without installation

Command Summary
Quick build on Windows:

python build_windows.py
Manual build:

pyinstaller --onefile --console --name=VideoDownloader main.py
Test the result:

dist/VideoDownloader.exe
Your standalone video downloader with advanced M3U8/HLS support is ready for distribution!