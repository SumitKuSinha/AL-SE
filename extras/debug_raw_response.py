#!/usr/bin/env python
"""Debug: Print the COMPLETE raw Gemini response to see markers"""

import logging
import json
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.DEBUG, format='%(levelname)s:%(name)s:%(message)s')
logger = logging.getLogger(__name__)

from gemini_client import GeminiCoach

coach = GeminiCoach()

test_emotion_data = {
    "emotion": "Confusion",
    "strategy": "Productive Struggle & Precision",
    "technique": "Metacognitive Gap Analysis",
    "description": "Staying in the 'Fog' with deliberate focus until you find the exact point where the light breaks through.",
    "benefit": "Pinpointing the specific 'Missing Brick' in your wall of knowledge—the exact prerequisite or explanation you need.",
    "trigger": "Encountering a gap in understanding",
    "intensity": 7,
    "color": "#5B4D8F",
    "physical_sensations": ["Mental fatigue", "Slowed thinking"],
    "thought_patterns": ["Questions about concepts", "Searching for connections"],
    "behavioral_response": "Pause and analyze the confusion point",
    "positive_aspect": "Shows active learning"
}

user_text = "I'm struggling to understand recursion, especially when functions call themselves"
user_name = "Alex"

print("\n" + "="*80)
print("CALLING GEMINI API WITH STRUCTURED PROMPT")
print("="*80)

result = coach.get_emotional_guidance(test_emotion_data, user_text, user_name)

print("\n" + "="*80)
print("RAW RESPONSE FROM API (FULL TEXT):")
print("="*80)

# Access the raw response - we need to get it from the API call
# Let's call the API directly instead
from gemini_prompt_template import fill_user_prompt, fill_system_prompt

system_prompt = fill_system_prompt(test_emotion_data)
user_prompt = fill_user_prompt(test_emotion_data, user_text, user_name)

print("\nSYSTEM PROMPT:")
print("-" * 80)
print(system_prompt)

print("\n\nUSER PROMPT:")
print("-" * 80)
print(user_prompt)

print("\n\nCALLING GEMINI...")
api_response = coach.call_gemini(system_prompt, user_prompt)

print("\n" + "="*80)
print("COMPLETE RAW GEMINI RESPONSE:")
print("="*80)
print(api_response['response'])

print("\n\n" + "="*80)
print("CHECKING FOR MARKERS IN RESPONSE:")
print("="*80)

raw_text = api_response['response']
print(f"[SUMMARY_START] found: {('[SUMMARY_START]' in raw_text)}")
print(f"[SUMMARY_END] found: {('[SUMMARY_END]' in raw_text)}")
print(f"[BULLETS_START] found: {('[BULLETS_START]' in raw_text)}")
print(f"[BULLETS_END] found: {('[BULLETS_END]' in raw_text)}")
print(f"[FULLRESPONSE_START] found: {('[FULLRESPONSE_START]' in raw_text)}")
print(f"[FULLRESPONSE_END] found: {('[FULLRESPONSE_END]' in raw_text)}")

# Show indices
if '[FULLRESPONSE_START]' in raw_text:
    idx = raw_text.find('[FULLRESPONSE_START]')
    print(f"\n[FULLRESPONSE_START] at position {idx}")
    print(f"Content after [FULLRESPONSE_START]: {raw_text[idx:idx+200]}")
else:
    print("\n⚠️  NO [FULLRESPONSE_START] MARKER FOUND!")

print(f"\n\nTotal response length: {len(raw_text)} characters")
print(f"Tokens used - Input: {api_response['tokens_used'].get('input', 0)}, Output: {api_response['tokens_used'].get('output', 0)}")
