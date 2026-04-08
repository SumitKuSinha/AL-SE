#!/usr/bin/env python
"""Debug: Print the exact prompts being sent to Gemini"""

import sys
import logging
from dotenv import load_dotenv

# Fix encoding for Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

load_dotenv()
logging.basicConfig(level=logging.DEBUG, format='%(message)s')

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

user_text = "I struggle with recursion"
user_name = "Alex"

print("\n" + "="*80)
print("GENERATING PROMPTS")
print("="*80)

system_prompt, user_prompt = coach.fill_prompt_template(test_emotion_data, user_text, user_name)

print("\n" + "="*80)
print(f"SYSTEM PROMPT ({len(system_prompt)} chars)")
print("="*80)
print(system_prompt)

print("\n" + "="*80)
print(f"USER PROMPT ({len(user_prompt)} chars)")
print("="*80)
print(user_prompt)

print("\n" + "="*80)
print("CHECKING FOR MARKERS IN COMBINED PROMPTS")
print("="*80)

combined = system_prompt + "\n\n" + user_prompt

print(f"[SUMMARY_START] in prompts: {('[SUMMARY_START]' in combined)}")
print(f"[SUMMARY_END] in prompts: {('[SUMMARY_END]' in combined)}")
print(f"[BULLETS_START] in prompts: {('[BULLETS_START]' in combined)}")
print(f"[BULLETS_END] in prompts: {('[BULLETS_END]' in combined)}")
print(f"[FULLRESPONSE_START] in prompts: {('[FULLRESPONSE_START]' in combined)}")
print(f"[FULLRESPONSE_END] in prompts: {('[FULLRESPONSE_END]' in combined)}")

if '[FULLRESPONSE_START]' in combined:
    idx = combined.find('[FULLRESPONSE_START]')
    snippet = combined[idx:idx+300]
    print(f"\n[FULLRESPONSE_START] section preview:")
    print(snippet)
