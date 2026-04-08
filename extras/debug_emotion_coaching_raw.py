#!/usr/bin/env python
"""Debug: Print the raw Gemini response for emotion coaching"""

import sys 
import logging
from dotenv import load_dotenv

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

load_dotenv()
logging.basicConfig(level=logging.ERROR)  # Suppress logs

from gemini_client import GeminiCoach

coach = GeminiCoach()

test_emotion_data = {
    'emotion': 'Confusion',
    'strategy': 'Productive Struggle & Precision',
    'technique': 'Metacognitive Gap Analysis',
    'technique_explanation': 'Identify exactly where understanding breaks down',
    'why_it_works': 'Confusion triggers deep learning when analyzed precisely',
    'generic_task': 'Write EXACTLY what confuses you',
    'research_goal': 'Achieve Deep Conceptual Change',
    'reference': 'Manu Kapur | Metacognition Research',
    'tip': 'Precision is everything. Vague confusion keeps you stuck.'
}

system_prompt, user_prompt = coach.fill_prompt_template(test_emotion_data, "I struggle with recursion", "Alex")

print("Calling Gemini API...")
response = coach.call_gemini(system_prompt, user_prompt)

raw_text = response['coaching_response']

print(f"\nTotal response: {len(raw_text)} characters")
print(f"Input tokens: {response['tokens_used']['input']}")
print(f"Output tokens: {response['tokens_used']['output']}")

print("\n" + "="*70)
print("RAW GEMINI RESPONSE (LAST 1500 CHARS)")
print("="*70)
print(raw_text[-1500:])
print(f"\n... showing first 1500 of {len(raw_text)} chars")

print("\n" + "="*70)
print("CHECKING CONTENT")
print("="*70)
print(f"Has [SUMMARY_START]: {('[SUMMARY_START]' in raw_text)}")
print(f"Has [SUMMARY_END]: {('[SUMMARY_END]' in raw_text)}")
print(f"Has [BULLETS_START]: {('[BULLETS_START]' in raw_text)}")
print(f"Has [BULLETS_END]: {('[BULLETS_END]' in raw_text)}")
print(f"Has [FULLRESPONSE_START]: {('[FULLRESPONSE_START]' in raw_text)}")
print(f"Has [FULLRESPONSE_END]: {('[FULLRESPONSE_END]' in raw_text)}")

if '[FULLRESPONSE_START]' in raw_text:
    idx = raw_text.find('[FULLRESPONSE_START]')
    end_idx = raw_text.find('[FULLRESPONSE_END]', idx)
    if end_idx > 0:
        fullresp_content = raw_text[idx + len('[FULLRESPONSE_START]'):end_idx].strip()
    else:
        fullresp_content = raw_text[idx + len('[FULLRESPONSE_START]:')].strip()
    print(f"FULLRESPONSE content: {len(fullresp_content)} characters")
    print(f"FULLRESPONSE preview: {fullresp_content[:200]}")
else:
    print("\nWARNING: No [FULLRESPONSE_START] marker found!")
    print(f"Content ends with: ...{raw_text[-200:]}")
