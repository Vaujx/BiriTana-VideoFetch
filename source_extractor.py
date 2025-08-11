"""
Advanced Source Video Link Extractor
Extracts original/source video URLs from various platforms and embedded players
"""

import re
import json
import requests
from urllib.parse import urljoin, urlparse, parse_qs, unquote
from bs4 import BeautifulSoup
import base64
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

class SourceExtractor:
    """Advanced source video link extractor"""
    
    def __init__(self, use_selenium=False):
        self.use_selenium = use_selenium
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        
        # Common video file extensions
        self.video_extensions = ['.mp4', '.m4v', '.webm', '.mkv', '.avi', '.mov', '.flv', '.wmv', '.m3u8', '.mpd']
        
        # Platform-specific extractors
        self.extractors = {
            'generic': self._extract_generic,
            'embedded': self._extract_embedded_player,
            'social': self._extract_social_media,
            'streaming': self._extract_streaming_sites,
            'adult': self._extract_adult_sites,
        }
    
    def extract_source_urls(self, url):
        """Extract all possible source video URLs from a given URL"""
        print(f"🔍 Extracting source URLs from: {url}")
        
        source_urls = []
        
        try:
            # Try different extraction methods
            for extractor_name, extractor_func in self.extractors.items():
                try:
                    urls = extractor_func(url)
                    if urls:
                        source_urls.extend(urls)
                        print(f"✅ Found {len(urls)} URLs using {extractor_name} extractor")
                except Exception as e:
                    print(f"⚠️  {extractor_name} extractor failed: {e}")
            
            # Remove duplicates while preserving order
            unique_urls = []
            seen = set()
            for url in source_urls:
                if url not in seen:
                    unique_urls.append(url)
                    seen.add(url)
            
            print(f"🎯 Total unique source URLs found: {len(unique_urls)}")
            return unique_urls
            
        except Exception as e:
            print(f"❌ Source extraction failed: {e}")
            return [url]  # Return original URL as fallback
    
    def _extract_generic(self, url):
        """Generic extraction method for common video hosting patterns"""
        source_urls = []
        
        try:
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            content = response.text
            
            # Parse HTML
            soup = BeautifulSoup(content, 'html.parser')
            
            # Method 1: Look for video tags
            video_tags = soup.find_all('video')
            for video in video_tags:
                src = video.get('src')
                if src:
                    source_urls.append(urljoin(url, src))
                
                # Check source tags within video
                sources = video.find_all('source')
                for source in sources:
                    src = source.get('src')
                    if src:
                        source_urls.append(urljoin(url, src))
            
            # Method 2: Look for direct video links in href attributes
            links = soup.find_all('a', href=True)
            for link in links:
                href = link['href']
                if any(ext in href.lower() for ext in self.video_extensions):
                    source_urls.append(urljoin(url, href))
            
            # Method 3: Extract from JavaScript variables
            js_urls = self._extract_from_javascript(content, url)
            source_urls.extend(js_urls)
            
            # Method 4: Look for meta tags with video URLs
            meta_tags = soup.find_all('meta', {'property': re.compile(r'og:video|twitter:player')})
            for meta in meta_tags:
                content_attr = meta.get('content')
                if content_attr:
                    source_urls.append(urljoin(url, content_attr))
            
        except Exception as e:
            print(f"Generic extraction error: {e}")
        
        return source_urls
    
    def _extract_embedded_player(self, url):
        """Extract from embedded video players"""
        source_urls = []
        
        try:
            response = self.session.get(url, timeout=15)
            content = response.text
            
            # Look for iframe embeds
            soup = BeautifulSoup(content, 'html.parser')
            iframes = soup.find_all('iframe')
            
            for iframe in iframes:
                src = iframe.get('src')
                if src and any(domain in src for domain in ['youtube.com', 'vimeo.com', 'dailymotion.com', 'twitch.tv']):
                    source_urls.append(urljoin(url, src))
            
            # Look for embed codes in JavaScript
            embed_patterns = [
                r'embed["\']?\s*:\s*["\']([^"\']+)["\']',
                r'player["\']?\s*:\s*["\']([^"\']+)["\']',
                r'video["\']?\s*:\s*["\']([^"\']+)["\']',
            ]
            
            for pattern in embed_patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                for match in matches:
                    if self._is_video_url(match):
                        source_urls.append(urljoin(url, match))
        
        except Exception as e:
            print(f"Embedded player extraction error: {e}")
        
        return source_urls
    
    def _extract_social_media(self, url):
        """Extract from social media platforms"""
        source_urls = []
        
        try:
            # Twitter/X video extraction
            if 'twitter.com' in url or 'x.com' in url:
                source_urls.extend(self._extract_twitter_video(url))
            
            # Instagram video extraction
            elif 'instagram.com' in url:
                source_urls.extend(self._extract_instagram_video(url))
            
            # TikTok video extraction
            elif 'tiktok.com' in url:
                source_urls.extend(self._extract_tiktok_video(url))
            
            # Facebook video extraction
            elif 'facebook.com' in url:
                source_urls.extend(self._extract_facebook_video(url))
        
        except Exception as e:
            print(f"Social media extraction error: {e}")
        
        return source_urls
    
    def _extract_streaming_sites(self, url):
        """Extract from streaming sites"""
        source_urls = []
        
        try:
            response = self.session.get(url, timeout=15)
            content = response.text
            
            # Look for M3U8 playlists
            m3u8_patterns = [
                r'["\']([^"\']*\.m3u8[^"\']*)["\']',
                r'playlist["\']?\s*:\s*["\']([^"\']*\.m3u8[^"\']*)["\']',
                r'hls["\']?\s*:\s*["\']([^"\']*\.m3u8[^"\']*)["\']',
            ]
            
            for pattern in m3u8_patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                for match in matches:
                    full_url = urljoin(url, match)
                    if self._validate_m3u8_url(full_url):
                        source_urls.append(full_url)
            
            # Look for MP4 direct links
            mp4_patterns = [
                r'["\']([^"\']*\.mp4[^"\']*)["\']',
                r'src["\']?\s*:\s*["\']([^"\']*\.mp4[^"\']*)["\']',
                r'file["\']?\s*:\s*["\']([^"\']*\.mp4[^"\']*)["\']',
            ]
            
            for pattern in mp4_patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                for match in matches:
                    if 'http' in match:
                        source_urls.append(match)
        
        except Exception as e:
            print(f"Streaming sites extraction error: {e}")
        
        return source_urls
    
    def _extract_adult_sites(self, url):
        """Extract from adult content sites with enhanced methods"""
        source_urls = []
        
        try:
            # Enhanced headers for adult sites
            headers = self.session.headers.copy()
            headers.update({
                'Referer': url,
                'Origin': f"{urlparse(url).scheme}://{urlparse(url).netloc}",
                'X-Requested-With': 'XMLHttpRequest',
            })
            
            response = self.session.get(url, headers=headers, timeout=15)
            content = response.text
            
            # Common adult site patterns
            adult_patterns = [
                r'videoUrl["\']?\s*:\s*["\']([^"\']+)["\']',
                r'mp4["\']?\s*:\s*["\']([^"\']+)["\']',
                r'video_url["\']?\s*:\s*["\']([^"\']+)["\']',
                r'media["\']?\s*:\s*["\']([^"\']+)["\']',
                r'quality_\d+p["\']?\s*:\s*["\']([^"\']+)["\']',
                r'["\']([^"\']*\/mp4\/[^"\']*\.mp4[^"\']*)["\']',
                r'["\']([^"\']*\.mp4\?[^"\']*)["\']',
            ]
            
            for pattern in adult_patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                for match in matches:
                    if self._is_video_url(match):
                        full_url = urljoin(url, match) if not match.startswith('http') else match
                        source_urls.append(full_url)
            
            # Look for base64 encoded URLs
            base64_pattern = r'atob$$["\']([A-Za-z0-9+/=]+)["\']$$'
            base64_matches = re.findall(base64_pattern, content)
            for encoded in base64_matches:
                try:
                    decoded = base64.b64decode(encoded).decode('utf-8')
                    if self._is_video_url(decoded):
                        source_urls.append(decoded)
                except:
                    pass
        
        except Exception as e:
            print(f"Adult sites extraction error: {e}")
        
        return source_urls
    
    def _extract_from_javascript(self, content, base_url):
        """Extract video URLs from JavaScript code"""
        source_urls = []
        
        # Common JavaScript patterns for video URLs
        js_patterns = [
            r'["\']([^"\']*\.mp4[^"\']*)["\']',
            r'["\']([^"\']*\.m3u8[^"\']*)["\']',
            r'["\']([^"\']*\.webm[^"\']*)["\']',
            r'src\s*:\s*["\']([^"\']+)["\']',
            r'file\s*:\s*["\']([^"\']+)["\']',
            r'url\s*:\s*["\']([^"\']+)["\']',
            r'video\s*:\s*["\']([^"\']+)["\']',
        ]
        
        for pattern in js_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches:
                if self._is_video_url(match):
                    if match.startswith('http'):
                        source_urls.append(match)
                    else:
                        source_urls.append(urljoin(base_url, match))
        
        return source_urls
    
    def _extract_twitter_video(self, url):
        """Extract video from Twitter/X posts"""
        source_urls = []
        
        try:
            # Use Twitter API or web scraping
            response = self.session.get(url, timeout=15)
            content = response.text
            
            # Look for video URLs in Twitter's JSON data
            video_patterns = [
                r'"video_info":\s*{[^}]*"variants":\s*\[([^\]]+)\]',
                r'"contentUrl":\s*"([^"]*\.mp4[^"]*)"',
            ]
            
            for pattern in video_patterns:
                matches = re.findall(pattern, content)
                for match in matches:
                    if '.mp4' in match:
                        source_urls.append(match)
        
        except Exception as e:
            print(f"Twitter extraction error: {e}")
        
        return source_urls
    
    def _extract_instagram_video(self, url):
        """Extract video from Instagram posts"""
        source_urls = []
        
        try:
            response = self.session.get(url, timeout=15)
            content = response.text
            
            # Instagram video patterns
            patterns = [
                r'"video_url":\s*"([^"]+)"',
                r'"src":\s*"([^"]*\.mp4[^"]*)"',
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, content)
                for match in matches:
                    # Decode escaped characters
                    decoded_url = match.replace('\\u0026', '&').replace('\\/', '/')
                    source_urls.append(decoded_url)
        
        except Exception as e:
            print(f"Instagram extraction error: {e}")
        
        return source_urls
    
    def _extract_tiktok_video(self, url):
        """Extract video from TikTok posts"""
        source_urls = []
        
        try:
            response = self.session.get(url, timeout=15)
            content = response.text
            
            # TikTok video patterns
            patterns = [
                r'"downloadAddr":\s*"([^"]+)"',
                r'"playAddr":\s*"([^"]+)"',
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, content)
                for match in matches:
                    decoded_url = match.replace('\\u0026', '&').replace('\\/', '/')
                    source_urls.append(decoded_url)
        
        except Exception as e:
            print(f"TikTok extraction error: {e}")
        
        return source_urls
    
    def _extract_facebook_video(self, url):
        """Extract video from Facebook posts"""
        source_urls = []
        
        try:
            response = self.session.get(url, timeout=15)
            content = response.text
            
            # Facebook video patterns
            patterns = [
                r'"videoData":\s*\[{[^}]*"sd_src":\s*"([^"]+)"',
                r'"hd_src":\s*"([^"]+)"',
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, content)
                for match in matches:
                    decoded_url = match.replace('\\/', '/')
                    source_urls.append(decoded_url)
        
        except Exception as e:
            print(f"Facebook extraction error: {e}")
        
        return source_urls
    
    def _is_video_url(self, url):
        """Check if URL appears to be a video"""
        if not url or len(url) < 10:
            return False
        
        url_lower = url.lower()
        
        # Check for video file extensions
        if any(ext in url_lower for ext in self.video_extensions):
            return True
        
        # Check for streaming indicators
        streaming_indicators = ['stream', 'video', 'media', 'play', 'watch']
        if any(indicator in url_lower for indicator in streaming_indicators):
            return True
        
        return False
    
    def _validate_m3u8_url(self, url):
        """Validate if M3U8 URL is accessible"""
        try:
            response = self.session.head(url, timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def extract_with_selenium(self, url):
        """Extract using Selenium for JavaScript-heavy sites"""
        if not self.use_selenium:
            return []
        
        source_urls = []
        
        try:
            # Setup Chrome options
            chrome_options = Options()
            chrome_options.add_argument('--headless')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            
            driver = webdriver.Chrome(options=chrome_options)
            driver.get(url)
            
            # Wait for page to load
            time.sleep(3)
            
            # Get page source after JavaScript execution
            content = driver.page_source
            
            # Extract URLs from the rendered content
            js_urls = self._extract_from_javascript(content, url)
            source_urls.extend(js_urls)
            
            # Look for video elements
            video_elements = driver.find_elements(By.TAG_NAME, 'video')
            for video in video_elements:
                src = video.get_attribute('src')
                if src:
                    source_urls.append(src)
            
            driver.quit()
            
        except Exception as e:
            print(f"Selenium extraction error: {e}")
        
        return source_urls
    
    def get_best_quality_url(self, urls):
        """Select the best quality URL from a list of source URLs"""
        if not urls:
            return None
        
        # Quality indicators (higher score = better quality)
        quality_scores = {}
        
        for url in urls:
            score = 0
            url_lower = url.lower()
            
            # Resolution indicators
            if '1080p' in url_lower or '1080' in url_lower:
                score += 100
            elif '720p' in url_lower or '720' in url_lower:
                score += 80
            elif '480p' in url_lower or '480' in url_lower:
                score += 60
            elif '360p' in url_lower or '360' in url_lower:
                score += 40
            
            # Format preferences
            if '.mp4' in url_lower:
                score += 20
            elif '.webm' in url_lower:
                score += 15
            elif '.m3u8' in url_lower:
                score += 10
            
            # Avoid low quality indicators
            if 'low' in url_lower or 'mobile' in url_lower:
                score -= 20
            
            quality_scores[url] = score
        
        # Return URL with highest score
        best_url = max(quality_scores.items(), key=lambda x: x[1])[0]
        return best_url
