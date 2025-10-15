#!/usr/bin/env python3

# Simple test script to debug content extraction
from news_scraper import GoogleNewsScraper
from llm_summarizer import LLMSummarizer

def test_news_scraping():
    print("=== Testing News Scraping ===")
    scraper = GoogleNewsScraper()
    articles = scraper.get_trending_topics()
    
    print(f"Found {len(articles)} articles")
    if articles:
        first_article = articles[0]
        print(f"First article title: {first_article['title']}")
        print(f"First article link: {first_article['link']}")
        return first_article
    return None

def test_content_extraction(article):
    if not article:
        print("No article to test extraction")
        return None
        
    print("\n=== Testing Content Extraction ===")
    scraper = GoogleNewsScraper()
    content = scraper.extract_article_content(article['link'])
    
    print(f"Extracted content length: {len(content)}")
    print(f"Content preview: {content[:200]}...")
    return content

def test_ollama_connection():
    print("\n=== Testing Ollama Connection ===")
    summarizer = LLMSummarizer()
    is_running, models = summarizer.check_ollama_status()
    
    print(f"Ollama running: {is_running}")
    print(f"Available models: {models}")
    return is_running, models

def test_ai_summary(content):
    if not content or "Error" in content:
        print("No valid content to summarize")
        return
        
    print("\n=== Testing AI Summary ===")
    summarizer = LLMSummarizer()
    
    prompt = f"""Summarize this news content in 2 sentences:

{content[:300]}

Summary:"""
    
    response = summarizer._call_ollama(prompt, "You are a news summarizer.")
    print(f"AI Response: {response}")

if __name__ == "__main__":
    # Test all components
    article = test_news_scraping()
    content = test_content_extraction(article) if article else None
    is_running, models = test_ollama_connection()
    
    if is_running and content:
        test_ai_summary(content)
    else:
        print("\nSkipping AI test - Ollama not running or no content")
        
    print("\n=== Test Complete ===")