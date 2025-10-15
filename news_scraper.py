import requests
from bs4 import BeautifulSoup
import feedparser
from urllib.parse import quote
import time
import re

class GoogleNewsScraper:
    def __init__(self):
        self.base_url = "https://news.google.com/rss"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    
    def get_trending_topics(self, topic=None, language='en', location='US'):
        """Scrape Google News RSS feed for trending topics"""
        try:
            if topic:
                url = f"{self.base_url}/search?q={quote(topic)}&hl={language}&gl={location}&ceid={location}:{language}"
            else:
                url = f"{self.base_url}?hl={language}&gl={location}&ceid={location}:{language}"
            
            print(f"Fetching news from: {url}")
            
            feed = feedparser.parse(url)
            
            if not feed.entries:
                print("No news entries found")
                return []
            
            articles = []
            for entry in feed.entries[:3]:  # Get top 3 articles
                article = {
                    'title': entry.title,
                    'link': entry.link,
                    'published': entry.published,
                    'summary': getattr(entry, 'summary', ''),
                    'source': getattr(entry, 'source', {}).get('title', 'Unknown')
                }
                articles.append(article)
            
            print(f"Successfully scraped {len(articles)} articles")
            return articles
            
        except Exception as e:
            print(f"Error scraping news: {e}")
            return []
    
    def get_multiple_topics(self, topics_list):
        """Get news for multiple topics"""
        all_articles = []
        
        for topic in topics_list:
            print(f"\nFetching news for topic: {topic}")
            articles = self.get_trending_topics(topic=topic)
            
            for article in articles:
                article['topic'] = topic
            
            all_articles.extend(articles)
            time.sleep(1)  # Be respectful to the API
        
        return all_articles
    
    def extract_article_content(self, url):
        """Extract article content from URL"""
        try:
            print(f"Attempting to extract content from: {url}")
            
            # Handle Google News URLs - they are redirect URLs
            if 'news.google.com' in url:
                # Try to follow redirects to get the actual article URL
                response = requests.get(url, headers=self.headers, timeout=15, allow_redirects=True)
                final_url = response.url
                print(f"Redirected to: {final_url}")
                
                # If still on Google News, try to extract from the RSS content
                if 'news.google.com' in final_url:
                    # Get basic content from the title and any available text
                    soup = BeautifulSoup(response.content, 'html.parser')
                    
                    # Try to find any text content
                    text_elements = soup.find_all(['p', 'div', 'span'])
                    article_text = ""
                    for elem in text_elements:
                        text = elem.get_text(strip=True)
                        if len(text) > 50:  # Only meaningful text
                            article_text += text + " "
                    
                    if article_text:
                        return f"Limited content extracted: {article_text[:800]}"
                    else:
                        return "Google News content is behind paywall/redirect. Unable to extract full article."
                
                url = final_url
            
            # Get content from the actual news site
            response = requests.get(url, headers=self.headers, timeout=15)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove unwanted elements
            for unwanted in soup(["script", "style", "nav", "footer", "aside", "header", "menu"]):
                unwanted.decompose()
            
            # Try multiple content extraction strategies
            content_selectors = [
                'article',
                '[class*="article"]',
                '[class*="story"]', 
                '[class*="content"]',
                '[class*="post"]',
                'main',
                '.entry-content',
                '#content',
                'div[class*="text"]'
            ]
            
            article_text = ""
            
            # Strategy 1: Try semantic selectors
            for selector in content_selectors:
                elements = soup.select(selector)
                if elements:
                    for elem in elements:
                        text = elem.get_text(separator=' ', strip=True)
                        if len(text) > 100:  # Only substantial content
                            article_text += text + " "
                    if len(article_text) > 200:  # Found good content
                        break
            
            # Strategy 2: Fallback to paragraphs
            if len(article_text) < 200:
                paragraphs = soup.find_all('p')
                for p in paragraphs[:15]:  # Get more paragraphs
                    text = p.get_text(strip=True)
                    if len(text) > 20:  # Skip short paragraphs
                        article_text += text + " "
            
            # Strategy 3: Get any div with substantial text
            if len(article_text) < 200:
                divs = soup.find_all('div')
                for div in divs:
                    text = div.get_text(strip=True)
                    if 100 < len(text) < 1000:  # Good length content
                        article_text += text + " "
                        if len(article_text) > 500:
                            break
            
            # Clean up the text
            article_text = re.sub(r'\s+', ' ', article_text)
            article_text = article_text.strip()
            
            if len(article_text) < 50:
                return "Unable to extract meaningful content from this article. The content may be behind a paywall or require JavaScript."
            
            # Return first 1000 characters
            return article_text[:1000] + "..." if len(article_text) > 1000 else article_text
            
        except requests.exceptions.Timeout:
            return "Request timed out. The news website may be slow or unavailable."
        except requests.exceptions.ConnectionError:
            return "Connection error. Unable to reach the news website."
        except Exception as e:
            return f"Error extracting content: {str(e)}"