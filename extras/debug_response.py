#!/usr/bin/env python
"""Debug test to see the actual Gemini response structure"""

import logging
import json
import sys
import io

# Fix encoding for Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

logging.basicConfig(level=logging.DEBUG)

from gemini_client import get_coaching_response

test_emotion_data = {
    "emotion": "Confusion",
    "strategy": "Productive Struggle & Precision",
    "technique": "Metacognitive Gap Analysis",
    "technique_explanation": "Confusion is not failure",
    "why_it_works": "Confusion activates error-detection centers",
    "generic_task": "Write EXACTLY what confuses you",
    "research_goal": "Achieve Deep Conceptual Change",
    "reference": "Productive Struggle by Manu Kapur",
    "tip": "Precision is everything"
}

result = get_coaching_response(test_emotion_data, "I don't understand recursion", "Alex")

print("\n" + "=" * 70)
print("DEBUGGING PARSED RESPONSE:")
print("=" * 70)

print(f"\nSummary ({len(result.get('gemini_coaching_summary', ''))} chars):")
print(result.get('gemini_coaching_summary', 'EMPTY')[:200])

print(f"\nBullets ({len(result.get('gemini_coaching_bullets', []))} bullets):")
for i, bullet in enumerate(result.get('gemini_coaching_bullets', [])[:3], 1):
    print(f"  {i}. {bullet[:100]}")

print(f"\nFull Response ({len(result.get('gemini_coaching_full', ''))} chars):")
print(result.get('gemini_coaching_full', 'EMPTY')[:200])

print("\n" + "=" * 70)
print("(If full response is empty, Gemini isn't returning it with markers)")
print("=" * 70)
