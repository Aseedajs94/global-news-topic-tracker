#!/usr/bin/env python3

import os
import json
from datetime import datetime
from news_scraper import GoogleNewsScraper
from llm_summarizer import LLMSummarizer

def save_results(data, filename=None):
    """Save results to a JSON file"""
    if not filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"news_analysis_{timestamp}.json"
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"Results saved to: {filename}")

def main():
    print("=== Global News Topic Tracker ===\n")
    
    # Check if OpenAI API key is set
    if not os.getenv('OPENAI_API_KEY') or os.getenv('OPENAI_API_KEY') == 'your_openai_api_key_here':
        print("⚠️  Please set your OpenAI API key in the .env file")
        print("   Edit .env file and replace 'your_openai_api_key_here' with your actual API key")
        return
    
    # Initialize components
    scraper = GoogleNewsScraper()
    summarizer = LLMSummarizer()
    
    # Menu options
    while True:
        print("\nChoose an option:")
        print("1. Get trending news (general)")
        print("2. Search specific topic")
        print("3. Analyze multiple topics")
        print("4. Exit")
        
        choice = input("\nEnter your choice (1-4): ").strip()
        
        if choice == '1':
            print("\n📰 Fetching trending news...")
            articles = scraper.get_trending_topics()
            
            if articles:
                print(f"\n✅ Found {len(articles)} articles")
                
                # Generate summary
                print("\n🤖 Generating AI summary...")
                summary = summarizer.summarize_articles(articles)
                
                # Identify topics
                print("\n🔍 Identifying trending topics...")
                topics = summarizer.identify_trending_topics(articles)
                
                # Display results
                print("\n" + "="*60)
                print("TRENDING NEWS SUMMARY")
                print("="*60)
                print(summary)
                
                if topics:
                    print("\n🔥 TRENDING TOPICS:")
                    for i, topic in enumerate(topics, 1):
                        print(f"  {i}. {topic}")
                
                # Save results
                results = {
                    'timestamp': datetime.now().isoformat(),
                    'type': 'trending_news',
                    'summary': summary,
                    'topics': topics,
                    'articles': articles
                }
                save_results(results)
            
            else:
                print("❌ No articles found")
        
        elif choice == '2':
            topic = input("\nEnter topic to search: ").strip()
            if topic:
                print(f"\n🔍 Searching for: {topic}")
                articles = scraper.get_trending_topics(topic=topic)
                
                if articles:
                    print(f"\n✅ Found {len(articles)} articles")
                    
                    print("\n🤖 Generating AI summary...")
                    summary = summarizer.summarize_articles(articles)
                    
                    print("\n" + "="*60)
                    print(f"NEWS SUMMARY: {topic.upper()}")
                    print("="*60)
                    print(summary)
                    
                    # Save results
                    results = {
                        'timestamp': datetime.now().isoformat(),
                        'type': 'topic_search',
                        'topic': topic,
                        'summary': summary,
                        'articles': articles
                    }
                    save_results(results)
                else:
                    print("❌ No articles found for this topic")
        
        elif choice == '3':
            topics_input = input("\nEnter topics separated by commas: ").strip()
            if topics_input:
                topics = [t.strip() for t in topics_input.split(',')]
                print(f"\n🔍 Analyzing topics: {', '.join(topics)}")
                
                articles = scraper.get_multiple_topics(topics)
                
                if articles:
                    print(f"\n✅ Found {len(articles)} total articles")
                    
                    print("\n🤖 Generating comprehensive analysis...")
                    summary = summarizer.summarize_articles(articles, max_articles=15)
                    
                    print("\n" + "="*60)
                    print("MULTI-TOPIC ANALYSIS")
                    print("="*60)
                    print(summary)
                    
                    # Save results
                    results = {
                        'timestamp': datetime.now().isoformat(),
                        'type': 'multi_topic_analysis',
                        'topics': topics,
                        'summary': summary,
                        'articles': articles
                    }
                    save_results(results)
                else:
                    print("❌ No articles found")
        
        elif choice == '4':
            print("\n👋 Goodbye!")
            break
        
        else:
            print("❌ Invalid choice. Please try again.")

if __name__ == "__main__":
    main()