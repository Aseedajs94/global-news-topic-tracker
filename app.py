import streamlit as st
import os
from datetime import datetime
import json
import pandas as pd
from news_scraper import GoogleNewsScraper
from llm_summarizer import LLMSummarizer
import time
import uuid

st.set_page_config(
    page_title="Global News Topic Tracker",
    page_icon="📰",
    layout="wide"
)

def init_session_state():
    if 'articles' not in st.session_state:
        st.session_state.articles = []
    if 'summary' not in st.session_state:
        st.session_state.summary = ""
    if 'topics' not in st.session_state:
        st.session_state.topics = []
    if 'session_id' not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())[:8]
    # Add timestamp for extra uniqueness
    st.session_state.timestamp = str(int(time.time()))

def check_ollama_status():
    """Check if Ollama is running and get available models"""
    try:
        summarizer = LLMSummarizer()
        is_running, models = summarizer.check_ollama_status()
        return is_running, models
    except:
        return False, []

def main():
    init_session_state()
    
    # Title and header
    st.title("📰 Global News Topic Tracker")
    st.markdown("*Scrape Google News and summarize trending topics using AI*")
    
    # Sidebar for configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # Ollama status check (cached)
        if 'ollama_status' not in st.session_state or st.button("🔄 Refresh Status", help="Check Ollama status"):
            is_running, available_models = check_ollama_status()
            st.session_state.ollama_status = (is_running, available_models)
        else:
            is_running, available_models = st.session_state.ollama_status
            
        if is_running:
            st.success("✅ Ollama is running")
            if available_models:
                selected_model = st.selectbox("🤖 AI Model", available_models, 
                                            index=0)
                st.session_state.selected_model = selected_model
            else:
                st.warning("⚠️ No models found. Pull a model with: ollama pull llama3.2:3b")
        else:
            st.error("❌ Ollama is not running")
            st.markdown("**To start Ollama:** `ollama serve`")
            st.markdown("**Install model:** `ollama pull llama3.2:3b`")
        
        st.divider()
        
        # News source options
        st.subheader("🌍 News Settings")
        language = st.selectbox("Language", ["en", "es", "fr", "de", "it"], index=0)
        location = st.selectbox("Location", ["US", "GB", "CA", "AU", "IN"], index=0)
        max_articles = st.slider("Max Articles to Process", 3, 10, 3)
    
    # Main content area
    tab1, tab2, tab3, tab4 = st.tabs(["🔥 Trending News", "🔍 Search Topic", "📊 Multi-Topic Analysis", "📋 Results History"])
    
    with tab1:
        st.header("🔥 Trending News")
        st.markdown("Get the latest trending news from Google News")
        
        col1, col2 = st.columns([3, 1])
        with col1:
            st.markdown("Click the button below to fetch trending news:")
        with col2:
            if st.button("📰 Get Trending News", type="primary"):
                get_trending_news(max_articles, language, location)
        
        display_results("trending")
    
    with tab2:
        st.header("🔍 Search Specific Topic")
        st.markdown("Search for news on a specific topic")
        
        col1, col2 = st.columns([3, 1])
        with col1:
            topic = st.text_input("Enter topic to search:", placeholder="e.g., artificial intelligence, climate change")
        with col2:
            st.markdown("<br>", unsafe_allow_html=True)  # Add spacing
            if st.button("🔍 Search Topic", type="primary"):
                if topic:
                    search_topic(topic, max_articles, language, location)
                else:
                    st.error("Please enter a topic to search")
        
        display_results("search")
    
    with tab3:
        st.header("📊 Multi-Topic Analysis")
        st.markdown("Analyze news across multiple topics")
        
        col1, col2 = st.columns([3, 1])
        with col1:
            topics_input = st.text_area("Enter topics separated by commas:", 
                                      placeholder="e.g., technology, politics, sports")
        with col2:
            st.markdown("<br><br>", unsafe_allow_html=True)  # Add spacing
            if st.button("📊 Analyze Topics", type="primary"):
                if topics_input:
                    topics = [t.strip() for t in topics_input.split(',')]
                    analyze_multiple_topics(topics, max_articles, language, location)
                else:
                    st.error("Please enter topics to analyze")
        
        display_results("multi_topic")
    
    with tab4:
        st.header("📋 Results History")
        st.markdown("View saved analysis results")
        
        # List JSON files
        json_files = [f for f in os.listdir('.') if f.startswith('news_analysis_') and f.endswith('.json')]
        
        if json_files:
            selected_file = st.selectbox("Select a previous analysis:", json_files)
            
            col1, col2 = st.columns([1, 1])
            with col1:
                if st.button("📖 Load Analysis"):
                    load_analysis(selected_file)
            with col2:
                if st.button("🗑️ Delete File"):
                    try:
                        os.remove(selected_file)
                        st.success(f"Deleted {selected_file}")
                        st.experimental_rerun()
                    except:
                        st.error("Error deleting file")
            
            display_results("history")
        else:
            st.info("No previous analyses found. Run some analyses first!")

def get_trending_news(max_articles, language, location):
    """Fetch trending news"""
    with st.spinner("🔄 Fetching trending news..."):
        scraper = GoogleNewsScraper()
        articles = scraper.get_trending_topics(language=language, location=location)
        
        if articles:
            st.session_state.articles = articles[:max_articles]
            st.success(f"✅ Found {len(st.session_state.articles)} articles")
            
            is_running, models = check_ollama_status()
            if is_running:
                with st.spinner("🤖 Generating AI summary with Ollama..."):
                    selected_model = st.session_state.get('selected_model', 'llama3.1')
                    summarizer = LLMSummarizer(model=selected_model)
                    st.session_state.summary = summarizer.summarize_articles(st.session_state.articles)
                    st.session_state.topics = summarizer.identify_trending_topics(st.session_state.articles)
                    
                # Save results
                save_results({
                    'timestamp': datetime.now().isoformat(),
                    'type': 'trending_news',
                    'model_used': selected_model,
                    'summary': st.session_state.summary,
                    'topics': st.session_state.topics,
                    'articles': st.session_state.articles
                })
            else:
                st.warning("⚠️ Ollama is not running. Showing articles without AI summary.")
        else:
            st.error("❌ No articles found")

def search_topic(topic, max_articles, language, location):
    """Search for specific topic"""
    with st.spinner(f"🔍 Searching for: {topic}"):
        scraper = GoogleNewsScraper()
        articles = scraper.get_trending_topics(topic=topic, language=language, location=location)
        
        if articles:
            st.session_state.articles = articles[:max_articles]
            st.success(f"✅ Found {len(st.session_state.articles)} articles for '{topic}'")
            
            is_running, models = check_ollama_status()
            if is_running:
                with st.spinner("🤖 Generating AI summary with Ollama..."):
                    selected_model = st.session_state.get('selected_model', 'llama3.1')
                    summarizer = LLMSummarizer(model=selected_model)
                    st.session_state.summary = summarizer.summarize_articles(st.session_state.articles)
                    st.session_state.topics = [topic]  # Single topic search
                    
                # Save results
                save_results({
                    'timestamp': datetime.now().isoformat(),
                    'type': 'topic_search',
                    'topic': topic,
                    'model_used': selected_model,
                    'summary': st.session_state.summary,
                    'articles': st.session_state.articles
                })
            else:
                st.warning("⚠️ Ollama is not running. Showing articles without AI summary.")
        else:
            st.error(f"❌ No articles found for '{topic}'")

def analyze_multiple_topics(topics, max_articles, language, location):
    """Analyze multiple topics"""
    with st.spinner(f"📊 Analyzing topics: {', '.join(topics)}"):
        scraper = GoogleNewsScraper()
        
        progress_bar = st.progress(0)
        all_articles = []
        
        for i, topic in enumerate(topics):
            articles = scraper.get_trending_topics(topic=topic, language=language, location=location)
            for article in articles:
                article['search_topic'] = topic
            all_articles.extend(articles)
            progress_bar.progress((i + 1) / len(topics))
            time.sleep(0.5)  # Be respectful to the API
        
        if all_articles:
            st.session_state.articles = all_articles[:max_articles]
            st.success(f"✅ Found {len(st.session_state.articles)} total articles across {len(topics)} topics")
            
            is_running, models = check_ollama_status()
            if is_running:
                with st.spinner("🤖 Generating comprehensive analysis with Ollama..."):
                    selected_model = st.session_state.get('selected_model', 'llama3.1')
                    summarizer = LLMSummarizer(model=selected_model)
                    st.session_state.summary = summarizer.summarize_articles(st.session_state.articles, max_articles=15)
                    st.session_state.topics = topics
                    
                # Save results
                save_results({
                    'timestamp': datetime.now().isoformat(),
                    'type': 'multi_topic_analysis',
                    'topics': topics,
                    'model_used': selected_model,
                    'summary': st.session_state.summary,
                    'articles': st.session_state.articles
                })
            else:
                st.warning("⚠️ Ollama is not running. Showing articles without AI summary.")
        else:
            st.error("❌ No articles found for the specified topics")

def display_results(tab_name="default"):
    """Display current results"""
    if st.session_state.articles:
        
        # AI Summary Section
        if st.session_state.summary:
            st.subheader("🤖 AI Summary")
            st.markdown(st.session_state.summary)
        
        # Trending Topics Section
        if st.session_state.topics:
            st.subheader("🔥 Trending Topics")
            # Display topics as modern badges
            topic_cols = st.columns(min(len(st.session_state.topics), 3))
            for i, topic in enumerate(st.session_state.topics[:3]):
                with topic_cols[i]:
                    st.markdown(f"""
                    <div style="
                        background: linear-gradient(90deg, #FF6B6B, #4ECDC4);
                        padding: 10px 15px;
                        border-radius: 25px;
                        text-align: center;
                        color: white;
                        font-weight: bold;
                        margin: 5px 0;
                        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                    ">
                        {topic}
                    </div>
                    """, unsafe_allow_html=True)
        
        # Articles Section
        st.subheader(f"📰 Articles ({len(st.session_state.articles)})")
        
        # Create DataFrame for better display
        articles_data = []
        for article in st.session_state.articles:
            articles_data.append({
                'Title': article['title'],
                'Source': article.get('source', 'Unknown'),
                'Published': article.get('published', 'Unknown'),
                'Topic': article.get('search_topic', article.get('topic', 'General')),
                'Link': article['link']
            })
        
        df = pd.DataFrame(articles_data)
        
        # AI Analysis Section - Single Selectbox Approach
        st.markdown("### 🤖 AI Article Analysis")
        
        # Single selectbox to choose which article to analyze
        article_options = [f"Article {i+1}: {article['title'][:50]}..." for i, article in enumerate(st.session_state.articles)]
        selected_article_idx = st.selectbox(
            "Choose an article for AI analysis:",
            range(len(st.session_state.articles)),
            format_func=lambda x: article_options[x],
            key=f"article_selector_{tab_name}_{st.session_state.session_id}"
        )
        
        # Always show generate button
        col1, col2 = st.columns([1, 1])
        with col1:
            if st.button("🤖 Generate AI Analysis", key=f"generate_analysis_{tab_name}_{st.session_state.session_id}"):
                with st.spinner("🔄 Analyzing..."):
                    get_article_summary_inline(st.session_state.articles[selected_article_idx], selected_article_idx)
                    st.rerun()
        
        # Show regenerate button if analysis exists
        analysis_key = f'analysis_{selected_article_idx}'
        if analysis_key in st.session_state:
            with col2:
                if st.button("🔄 Regenerate Analysis", key=f"regenerate_analysis_{tab_name}_{st.session_state.session_id}"):
                    with st.spinner("🔄 Regenerating..."):
                        get_article_summary_inline(st.session_state.articles[selected_article_idx], selected_article_idx)
                    st.rerun()
        
        # Display analysis if exists
        if analysis_key in st.session_state:
            st.success("✅ Analysis Complete")
            st.markdown("**🎯 AI Analysis:**")
            st.write(st.session_state[analysis_key])
        
        st.markdown("---")
        
        # Display all articles with clean layout
        for i, article in enumerate(st.session_state.articles):
            # Highlight selected article
            if i == selected_article_idx:
                st.markdown(f"### 🎯 Selected: Article {i+1}")
            else:
                st.markdown(f"### Article {i+1}")
                
            st.markdown(f"**{article['title']}**")
            st.markdown(f"🏢 {article.get('source', 'Unknown')} • 📅 {article.get('published', 'Unknown')[:10]}")
            st.markdown(f"[📖 **Read Full Article**]({article['link']})")
            st.markdown("---")

def get_article_summary(article, index):
    """Get AI analysis for the article"""
    # Check if Ollama is running first
    is_running, models = check_ollama_status()
    if not is_running:
        st.error("❌ Ollama not detected. Please start Ollama on Windows: `ollama serve`")
        st.info("💡 Make sure you're running this app on Windows (not WSL)")
        return
    
    # Show analysis section
    st.markdown("---")
    st.markdown(f"### 🤖 AI Analysis: {article['title'][:60]}...")
    
    with st.spinner("🔄 Generating analysis..."):
        try:
            # Prepare article info for analysis
            article_text = f"Title: {article['title']}\nSource: {article.get('source', 'Unknown')}"
            
            # Get AI analysis
            selected_model = st.session_state.get('selected_model', 'llama3.2:3b')
            summarizer = LLMSummarizer(model=selected_model)
            
            prompt = f"""Analyze this news headline and provide a brief summary of what this story is about:

{article_text}

Provide a 2-3 sentence analysis:"""
            
            analysis = summarizer._call_ollama(prompt, "You are a news analyst.")
            
            # Display results
            if "Error" in analysis or "Cannot connect" in analysis:
                st.error(f"❌ AI Error: {analysis}")
            else:
                st.success("✅ Analysis Complete")
                st.markdown("**🎯 What this story is about:**")
                st.write(analysis)
                
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")
    
    st.markdown("---")

def get_article_summary_inline(article, index):
    """Get AI analysis and store in session state"""
    try:
        # Check if Ollama is running
        is_running, models = check_ollama_status()
        if not is_running:
            st.error("❌ Ollama not running. Start with: ollama serve")
            return
        
        # Generate analysis
        selected_model = st.session_state.get('selected_model', 'llama3.2:3b')
        summarizer = LLMSummarizer(model=selected_model)
        
        article_text = f"Title: {article['title']}\nSource: {article.get('source', 'Unknown')}"
        
        prompt = f"""Analyze this news headline and provide a brief 2-sentence summary:

{article_text}

Analysis:"""
        
        analysis = summarizer._call_ollama(prompt, "You are a news analyst.")
        
        # Store in session state
        if "Error" not in analysis and "Cannot connect" not in analysis:
            st.session_state[f'analysis_{index}'] = analysis
        else:
            st.session_state[f'analysis_{index}'] = f"❌ Could not generate analysis: {analysis}"
            
    except Exception as e:
        st.session_state[f'analysis_{index}'] = f"❌ Error: {str(e)}"

def load_analysis(filename):
    """Load previous analysis"""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        st.session_state.articles = data.get('articles', [])
        st.session_state.summary = data.get('summary', '')
        st.session_state.topics = data.get('topics', [])
        
        st.success(f"✅ Loaded analysis from {filename}")
        
    except Exception as e:
        st.error(f"❌ Error loading analysis: {e}")

def save_results(data):
    """Save results to JSON file"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"news_analysis_{timestamp}.json"
    
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        st.success(f"💾 Results saved to {filename}")
    except Exception as e:
        st.error(f"❌ Error saving results: {e}")

if __name__ == "__main__":
    main()