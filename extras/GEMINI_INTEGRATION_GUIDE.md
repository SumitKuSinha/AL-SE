"""
⚡ GEMINI INTEGRATION GUIDE
How to wire Gemini coaching into your existing app.py
"""

# ==================== INSTALLATION ====================
# First, install the Gemini SDK:
# pip install google-generativeai

# ==================== SETUP ====================
# Set your environment variable:
# export GEMINI_API_KEY="your-api-key-here"
# 
# Or create a .env file:
# GEMINI_API_KEY=your-api-key-here
# 
# Then load it in app.py:
# from dotenv import load_dotenv
# load_dotenv()

# ==================== EXAMPLE 1: Simple Integration ====================
# Add this to your app.py:

"""
from flask import Flask, request, jsonify
from gemini_client import get_coaching_response
from app import emotion_strategies  # Your existing emotion handlers

@app.route('/api/emotional-guidance', methods=['POST'])
def emotional_guidance():
    '''
    Enhanced endpoint that combines:
    1. Emotion handler (deterministic)
    2. Gemini coaching (AI-personalized)
    '''
    
    data = request.json
    user_text = data.get('text', '')
    user_name = data.get('user_name', 'Student')
    emotion = data.get('emotion', 'neutral')  # Pre-detected emotion
    
    try:
        # Step 1: Get emotion strategy (your existing handler)
        emotion_strategy = emotion_strategies[emotion](user_name)
        
        # Step 2: Get Gemini coaching (NEW)
        coaching = get_coaching_response(emotion_strategy, user_text, user_name)
        
        # Step 3: Return combined response
        return jsonify({
            "success": True,
            "emotion": emotion,
            "emotion_strategy": emotion_strategy,
            "gemini_coaching": coaching['gemini_coaching'],
            "api_success": coaching['api_success'],
            "tokens_used": coaching['tokens_used']
        })
    
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "emotion_strategy": emotion_strategies[emotion](user_name)  # Fallback
        }), 500
"""

# ==================== EXAMPLE 2: With RoBERTa Emotion Detection ====================
# If you want automatic emotion detection:

"""
from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline
from gemini_client import get_coaching_response

# Load RoBERTa model
emotion_model = pipeline(
    "text-classification",
    model="SamLowe/roberta-base-go_emotions"
)

@app.route('/api/emotional-guidance-auto', methods=['POST'])
def emotional_guidance_auto():
    '''
    End-to-end: Detect emotion + Get strategy + Get Gemini coaching
    '''
    
    data = request.json
    user_text = data.get('text', '')
    user_name = data.get('user_name', 'Student')
    
    try:
        # Step 1: Detect emotion using RoBERTa
        emotions = emotion_model(user_text)
        top_emotion = emotions[0]['label'].lower()
        confidence = emotions[0]['score']
        
        # Step 2: Get emotion strategy
        emotion_strategy = emotion_strategies[top_emotion](user_name)
        
        # Step 3: Get Gemini coaching
        coaching = get_coaching_response(emotion_strategy, user_text, user_name)
        
        # Step 4: Return everything
        return jsonify({
            "success": True,
            "detected_emotion": top_emotion,
            "confidence": confidence,
            "emotion_strategy": emotion_strategy,
            "gemini_coaching": coaching['gemini_coaching'],
            "api_success": coaching['api_success']
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
"""

# ==================== EXAMPLE 3: Fallback Strategy ====================
# If Gemini API fails, return emotion handler (guaranteed):

"""
@app.route('/api/emotional-guidance-fallback', methods=['POST'])
def emotional_guidance_fallback():
    '''
    Safe approach: Always return emotion handler.
    Gemini response is a bonus if API works.
    '''
    
    data = request.json
    user_text = data.get('text', '')
    user_name = data.get('user_name', 'Student')
    emotion = data.get('emotion', 'neutral')
    
    # ALWAYS get emotion handler (guaranteed to work)
    emotion_strategy = emotion_strategies[emotion](user_name)
    
    # TRY to get Gemini coaching (bonus)
    coaching = None
    try:
        coaching = get_coaching_response(emotion_strategy, user_text, user_name)
    except:
        coaching = {"error": "Gemini API unavailable"}
    
    # Return both or just emotion handler
    return jsonify({
        "success": True,
        "emotion": emotion,
        "emotion_strategy": emotion_strategy,  # Guaranteed
        "gemini_coaching": coaching  # May be None
    })
"""

# ==================== TESTING ===================

"""
Test with cURL:

# Test the endpoint
curl -X POST http://localhost:5000/api/emotional-guidance \\
  -H "Content-Type: application/json" \\
  -d '{
    "text": "I dont understand recursion in Python",
    "user_name": "Alex",
    "emotion": "confusion"
  }'

Expected Response:
{
  "success": true,
  "emotion": "confusion",
  "emotion_strategy": {
    "emotion": "Confusion",
    "strategy": "Productive Struggle & Precision",
    ...
  },
  "gemini_coaching": "Confusion is actually a sign you're at your learning edge...",
  "api_success": true,
  "tokens_used": {"input": 450, "output": 120}
}
"""

# ==================== COST OPTIMIZATION ====================
"""
1. **Use gemini-1.5-flash** (cheaper than pro)
   - ~$0.075 per million input tokens
   - Great for coaching (doesn't need complex reasoning)

2. **Cache responses** to avoid duplicate API calls:
   from functools import lru_cache
   
   @lru_cache(maxsize=128)
   def get_teaching_response(emotion_key, user_text_hash):
       ...

3. **Batch requests** if multiple students ask same question

4. **Monitor token usage** - log tokens_used from API response
"""

# ==================== ERROR HANDLING ====================
"""
Common issues & fixes:

1. API Key not set:
   Error: "SyntaxError: invalid character ..."
   Fix: Set GEMINI_API_KEY environment variable
   
2. Quota exceeded:
   Error: "API quota exceeded"
   Fix: Check your Gemini API quota, reduce calls, or cache
   
3. Model not found:
   Error: "Model not found: gemini-1.5-flash"
   Fix: Use correct model name or check API access
   
4. Gemini API down:
   Solution: Return emotion_strategy as fallback
"""

print("✅ Integration guide created!")
print("Next steps:")
print("1. Install: pip install google-generativeai")
print("2. Set API key: export GEMINI_API_KEY='your-key'")
print("3. Add route to app.py (see examples above)")
print("4. Test with cURL or Postman")
