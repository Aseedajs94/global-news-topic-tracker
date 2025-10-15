import requests
import json
from collections import Counter

class LLMSummarizer:
    def __init__(self, model='llama3.2:3b', base_url='http://localhost:11434'):
        self.model = model
        self.base_url = base_url
        self.api_url = f"{base_url}/api/generate"
    
    def _call_ollama(self, prompt, system_message="You are a helpful assistant."):
        """Make API call to Ollama"""
        try:
            payload = {
                "model": self.model,
                "prompt": f"System: {system_message}\n\nUser: {prompt}",
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "num_predict": 100,
                    "num_ctx": 1024
                }
            }
            
            response = requests.post(self.api_url, json=payload, timeout=180)
            
            if response.status_code == 200:
                result = response.json()
                return result.get('response', 'No response generated')
            else:
                return f"Error: Ollama API returned status {response.status_code}"
                
        except requests.exceptions.ConnectionError:
            return "Error: Cannot connect to Ollama. Make sure Ollama is running (ollama serve)"
        except requests.exceptions.Timeout:
            return "Error: Ollama request timed out"
        except Exception as e:
            return f"Error calling Ollama: {e}"
    
    def check_ollama_status(self):
        """Check if Ollama is running and return available models"""
        try:
            # Check if Ollama is running
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get('models', [])
                model_names = [model['name'] for model in models]
                return True, model_names
            else:
                return False, []
        except:
            return False, []

    def summarize_articles(self, articles, max_articles=2):
        """Summarize a list of articles using Ollama"""
        if not articles:
            return "No articles to summarize"
        
        # Check if Ollama is running
        is_running, models = self.check_ollama_status()
        if not is_running:
            return "❌ Ollama is not running. Please start it with: ollama serve"
        
        # Limit articles for efficiency
        articles_to_process = articles[:max_articles]
        
        # Prepare the text for summarization
        articles_text = []
        for i, article in enumerate(articles_to_process, 1):
            text = f"{i}. {article['title']}\n"
            if article.get('summary'):
                text += f"   Summary: {article['summary'][:150]}...\n"
            text += f"   Source: {article.get('source', 'Unknown')}\n"
            articles_text.append(text)
        
        combined_text = "\n".join(articles_text)
        
        prompt = f"""Summarize these {len(articles_to_process)} news articles briefly:

{combined_text[:500]}

Provide: 1) Main topics (1-2 sentences) 2) Key stories. Keep under 100 words."""
        
        system_message = "You are an expert news analyst who summarizes trending topics concisely and clearly."
        
        return self._call_ollama(prompt, system_message)
    
    def identify_trending_topics(self, articles):
        """Identify trending topics from article titles and summaries"""
        if not articles:
            return []
        
        # Check if Ollama is running
        is_running, models = self.check_ollama_status()
        if not is_running:
            print("Warning: Ollama is not running. Cannot identify trending topics.")
            return []
        
        # Extract text from titles and summaries
        all_text = []
        for article in articles:
            all_text.append(article['title'])
            if article.get('summary'):
                all_text.append(article['summary'])
        
        text_combined = ' '.join(all_text)
        
        prompt = f"""Analyze this news content and extract the top 5 trending topics or themes.
Return ONLY the topic names, one per line, without any explanations or bullet points.

Content: {text_combined[:1500]}"""
        
        system_message = "You are a topic extraction expert. Return only topic names, one per line."
        
        try:
            response = self._call_ollama(prompt, system_message)
            
            # Parse the response to extract topic names
            if "Error:" in response:
                print(f"Error identifying topics: {response}")
                return []
            
            topics = response.strip().split('\n')
            # Clean up the topics
            clean_topics = []
            for topic in topics:
                topic = topic.strip()
                # Remove any numbering or bullet points
                topic = topic.lstrip('1234567890.- ')
                if topic and len(topic) > 2:
                    clean_topics.append(topic)
            
            return clean_topics[:5]  # Return max 5 topics
            
        except Exception as e:
            print(f"Error identifying topics: {e}")
            return []