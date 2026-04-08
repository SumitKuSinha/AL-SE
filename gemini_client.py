"""
🔗 GEMINI CLIENT
Handles all Gemini API calls and orchestration logic.
This is where the "wiring" happens:
User Input → Emotion Detection → Fetch Strategy → Inject into Template → Call Gemini
"""

import google.generativeai as genai
import json
import os
import logging
from gemini_prompt_template import SYSTEM_PROMPT_TEMPLATE, USER_PROMPT_TEMPLATE
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables (.env file)
# This ensures API key is available whether called from app.py or directly
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Configure Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", None)

if not GEMINI_API_KEY:
    logger.error("❌ GEMINI_API_KEY not found in environment variables!")
    logger.error("Make sure .env file has: GEMINI_API_KEY=your-key-here")
else:
    logger.info(f"✅ Gemini API Key loaded: {GEMINI_API_KEY[:20]}...")
    genai.configure(api_key=GEMINI_API_KEY)

# Use gemini-3.1-flash-lite-preview (500 free requests/day - much better than 20 RPD limit!)
MODEL_NAME = "gemini-3.1-flash-lite-preview"


class GeminiCoach:
    """
    Main orchestrator for Gemini-based emotional learning coaching.
    
    Flow:
    1. User submits text
    2. Detect emotion using RoBERTa
    3. Fetch emotion strategy (12 fields)
    4. Inject into prompt template
    5. Call Gemini API
    6. Return personalized response
    """
    
    def __init__(self, model_name=MODEL_NAME):
        self.model = genai.GenerativeModel(model_name)
        self.cache = {}  # Simple in-memory cache
    
    def fill_prompt_template(self, emotion_data: dict, user_text: str, user_name: str = "Student") -> tuple:
        """
        Fill the prompt template with actual emotion data.
        
        Args:
            emotion_data (dict): The 12 fields from emotion handler
            user_text (str): User's original input
            user_name (str): Student's name
            
        Returns:
            tuple: (system_prompt, user_prompt) - ready for Gemini
        """
        
        # Inject emotion data into system prompt
        system_prompt = SYSTEM_PROMPT_TEMPLATE.format(
            emotion=emotion_data.get("emotion", "Unknown"),
            strategy=emotion_data.get("strategy", ""),
            technique=emotion_data.get("technique", ""),
            technique_explanation=emotion_data.get("technique_explanation", ""),
            why_it_works=emotion_data.get("why_it_works", ""),
            generic_task=emotion_data.get("generic_task", ""),
            research_goal=emotion_data.get("research_goal", ""),
            reference=emotion_data.get("reference", ""),
            tip=emotion_data.get("tip", "")
        )
        
        # Inject user context into user prompt
        user_prompt = USER_PROMPT_TEMPLATE.format(
            user_text=user_text,
            user_name=user_name,
            emotion=emotion_data.get("emotion", "Unknown"),
            strategy=emotion_data.get("strategy", ""),
            generic_task=emotion_data.get("generic_task", ""),
            reference=emotion_data.get("reference", "")
        )
        
        return system_prompt, user_prompt
    
    def call_gemini(self, system_prompt: str, user_prompt: str, temperature: float = 0.7) -> dict:
        """
        Make actual API call to Gemini.
        
        Args:
            system_prompt (str): System context with emotion strategy
            user_prompt (str): User input + emotion context
            temperature (float): Creativity level (0.7 = warm but structured)
            
        Returns:
            dict: Parsed response with coaching advice
        """
        
        try:
            logger.info(" Calling Gemini API...")
            
            # Check if API key is set
            if not GEMINI_API_KEY:
                logger.error(" API key not configured!")
                return {
                    "success": False,
                    "error": "Gemini API key not configured. Check .env file.",
                    "coaching_response": None,
                    "timestamp": datetime.now().isoformat()
                }
            
            # Combine prompts for Gemini
            full_prompt = f"{system_prompt}\n\n{user_prompt}"
            logger.debug(f"Prompt length: {len(full_prompt)} characters")
            
            # Call Gemini API
            response = self.model.generate_content(
                full_prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=4000,  # Generous limit for COMPLETE, detailed responses
                    top_p=0.95
                )
            )
            
            # Extract text response
            coaching_text = response.text
            logger.info(f" Gemini response received ({len(coaching_text)} chars)")
            
            return {
                "success": True,
                "coaching_response": coaching_text,
                "model": MODEL_NAME,
                "timestamp": datetime.now().isoformat(),
                "tokens_used": {
                    "input": response.usage_metadata.prompt_token_count,
                    "output": response.usage_metadata.candidates_token_count
                }
            }
        
        except Exception as e:
            logger.error(f" Gemini API Error: {str(e)}")
            logger.error(f"Error type: {type(e).__name__}")
            return {
                "success": False,
                "error": str(e),
                "coaching_response": None,
                "timestamp": datetime.now().isoformat()
            }
    
    def parse_coaching_response(self, full_response: str) -> dict:
        """
        Parse the Gemini response into three parts: summary, bullets, and full response.
        
        Expected format (with markers):
        [SUMMARY_START]...[SUMMARY_END]
        [BULLETS_START]...[BULLETS_END]
        [FULLRESPONSE_START]...[FULLRESPONSE_END]
        
        Fallback: If markers not found, composite summary/bullets + remaining text
        """
        
        parsed = {
            "summary": "",
            "bullets": [],
            "full_response": ""
        }
        
        try:
            # Extract summary
            summary_start = full_response.find("[SUMMARY_START]")
            summary_end = full_response.find("[SUMMARY_END]")
            if summary_start != -1 and summary_end != -1:
                parsed["summary"] = full_response[summary_start + len("[SUMMARY_START]"):summary_end].strip()
                logger.debug(f"✅ Found SUMMARY section ({len(parsed['summary'])} chars)")
            
            # Extract bullets
            bullets_start = full_response.find("[BULLETS_START]")
            bullets_end = full_response.find("[BULLETS_END]")
            if bullets_start != -1 and bullets_end != -1:
                bullets_text = full_response[bullets_start + len("[BULLETS_START]"):bullets_end].strip()
                # Split by bullet points and clean
                bullets = [
                    b.strip().lstrip('•').strip()
                    for b in bullets_text.split('\n')
                    if b.strip() and b.strip() != '•'
                ]
                parsed["bullets"] = [b for b in bullets if len(b) > 5]  # Filter out empty lines
                logger.debug(f"✅ Found BULLETS section ({len(parsed['bullets'])} bullets)")
            
            # Extract full response - be more flexible
            fullresp_start = full_response.find("[FULLRESPONSE_START]")
            fullresp_end = full_response.find("[FULLRESPONSE_END]")
            
            if fullresp_start != -1 and fullresp_end != -1:
                parsed["full_response"] = full_response[fullresp_start + len("[FULLRESPONSE_START]"):fullresp_end].strip()
                logger.debug(f" Found FULLRESPONSE section ({len(parsed['full_response'])} chars)")
            elif fullresp_start != -1:
                # If END marker not found, get everything after START
                parsed["full_response"] = full_response[fullresp_start + len("[FULLRESPONSE_START]"):].strip()
                logger.debug(f" Found FULLRESPONSE section (partial, {len(parsed['full_response'])} chars)")
            elif bullets_end != -1:
                # Fallback: get everything after bullets
                remaining = full_response[bullets_end + len("[BULLETS_END]"):].strip()
                # Remove any leftover markers
                remaining = remaining.replace("[FULLRESPONSE_START]", "").replace("[FULLRESPONSE_END]", "").strip()
                if remaining and len(remaining) > 100:
                    parsed["full_response"] = remaining
                    logger.debug(f" Extracted FULLRESPONSE from remaining text ({len(parsed['full_response'])} chars)")
            
            logger.debug(f"✅ Parsed response: summary={len(parsed['summary'])}c, bullets={len(parsed['bullets'])}, full={len(parsed['full_response'])}c")
            
        except Exception as e:
            logger.error(f"❌ Error parsing coaching response: {e}")
            # Fallback: use full response as coaching text
            parsed["full_response"] = full_response
        
        return parsed
    
    def get_emotional_guidance(self, emotion_data: dict, user_text: str, user_name: str = "Student") -> dict:
        """
        MAIN ORCHESTRATOR FUNCTION
        
        Takes emotion data + user input → Returns personalized Gemini coaching with summary
        
        This is the "wiring" that connects everything:
        1. Fill the prompt template with emotion data
        2. Call Gemini with filled template
        3. Parse response into summary, bullets, and full response
        4. Return structured response
        
        Args:
            emotion_data (dict): 12-field emotion strategy from handler
            user_text (str): User's original input
            user_name (str): Student's name
            
        Returns:
            dict: Complete coaching response with emotion data + Gemini guidance (3 sections)
        """
        
        logger.info(f" Getting emotional guidance for {user_name} ({emotion_data.get('emotion')})")
        
        # Step 1: Fill prompt template
        logger.debug("Step 1: Filling prompt template...")
        system_prompt, user_prompt = self.fill_prompt_template(emotion_data, user_text, user_name)
        
        # Step 2: Call Gemini API
        logger.debug("Step 2: Calling Gemini API...")
        gemini_response = self.call_gemini(system_prompt, user_prompt)
        
        # Step 3: Parse response into summary, bullets, and full response
        coaching_text = gemini_response.get("coaching_response", "")
        parsed_coaching = self.parse_coaching_response(coaching_text)
        
        # Step 4: Return comprehensive response
        return {
            "emotion": emotion_data.get("emotion"),
            "strategy": emotion_data.get("strategy"),
            "technique": emotion_data.get("technique"),
            "reference": emotion_data.get("reference"),
            "gemini_coaching_summary": parsed_coaching.get("summary", ""),
            "gemini_coaching_bullets": parsed_coaching.get("bullets", []),
            "gemini_coaching_full": parsed_coaching.get("full_response", ""),
            "api_success": gemini_response.get("success"),
            "timestamp": gemini_response.get("timestamp"),
            "tokens_used": gemini_response.get("tokens_used", {})
        }


# ==================== CONVENIENCE FUNCTION ====================
# Use this in app.py routes

def get_coaching_response(emotion_data: dict, user_text: str, user_name: str = "Student") -> dict:
    """
    Single-line function to get Gemini coaching.
    
    Usage in app.py:
    
    emotion_strategy = emotion_strategies["curiosity"](user_name)
    coaching = get_coaching_response(emotion_strategy, user_text, user_name)
    response = {
        "emotion_data": emotion_strategy,
        "gemini_coaching": coaching
    }
    return jsonify(response)
    """
    
    logger.info(f"📞 get_coaching_response() called for {user_name}")
    coach = GeminiCoach()
    result = coach.get_emotional_guidance(emotion_data, user_text, user_name)
    logger.info(f"📞 get_coaching_response() returned: success={result.get('api_success', 'N/A')}")
    return result


# ==================== DIRECT GEMINI CALL (For Study Planner, etc.) ====================

def call_gemini_direct(prompt: str, temperature: float = 0.7) -> str:
    """
    Direct call to Gemini with a raw prompt (no emotion/strategy injection).
    
    Usage for Study Planner:
    ```python
    plan_prompt = "Generate a study plan for..."
    response = call_gemini_direct(plan_prompt, temperature=0.5)
    plan_data = json.loads(response)
    ```
    
    Args:
        prompt (str): Raw prompt to send to Gemini
        temperature (float): Creativity level (0.5 = more focused, 0.7 = balanced, 1.0 = creative)
        
    Returns:
        str: Raw response from Gemini (usually JSON)
    """
    try:
        coach = GeminiCoach()
        model = genai.GenerativeModel(MODEL_NAME)
        
        # Call Gemini directly
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=temperature,
                max_output_tokens=4096
            )
        )
        
        logger.info(" Direct Gemini call succeeded")
        return response.text
        
    except Exception as e:
        logger.error(f"❌ Direct Gemini call failed: {str(e)}")
        raise


# ==================== TEST FUNCTION ====================
if __name__ == "__main__":
    # Quick test
    print("🧪 Testing Gemini Coach...")
    
    # Mock emotion data (what comes from emotion handlers)
    test_emotion_data = {
        "emotion": "Confusion",
        "strategy": "Productive Struggle & Precision",
        "technique": "Metacognitive Gap Analysis",
        "technique_explanation": "Identify exactly where understanding breaks down",
        "why_it_works": "Confusion triggers deep learning when analyzed precisely",
        "generic_task": "Write EXACTLY what confuses you",
        "research_goal": "Achieve Deep Conceptual Change",
        "reference": "Manu Kapur | Metacognition Research",
        "tip": "Precision is everything. Vague confusion keeps you stuck."
    }
    
    test_user_input = "I don't understand how recursion works in Python"
    test_user_name = "Alex"
    
    # Get coaching
    result = get_coaching_response(test_emotion_data, test_user_input, test_user_name)
    
    print("\n Response:")
    print(json.dumps(result, indent=2))
