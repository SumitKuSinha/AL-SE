#!/usr/bin/env python
"""Direct test of Gemini client without Flask"""

import logging
import json

# Set up verbose logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(levelname)s - %(name)s - %(message)s'
)

from gemini_client import get_coaching_response

# Test emotion data (from the emotion handler)
test_emotion_data = {
    "emotion": "Confusion",
    "strategy": "Productive Struggle & Precision",
    "technique": "Metacognitive Gap Analysis",
    "technique_explanation": "Confusion is not failure—it's your brain detecting a mismatch",
    "why_it_works": "Confusion activates the error-detection centers",
    "generic_task": "Write EXACTLY what confuses you",
    "research_goal": "Achieve Deep Conceptual Change",
    "reference": "Productive Struggle by Manu Kapur",
    "tip": "Precision is everything"
}

test_user_input = "I don't understand recursion"
test_user_name = "Alex"

print("\n" + "=" * 70)
print("TESTING GEMINI COACH DIRECTLY")
print("=" * 70 + "\n")

result = get_coaching_response(test_emotion_data, test_user_input, test_user_name)

print("\n" + "=" * 70)
print("RESULT:")
print("=" * 70)
print(f"API Success: {result.get('api_success')}")
print(f"Gemini Coaching Length: {len(result.get('gemini_coaching', '')) if result.get('gemini_coaching') else 0} chars")
print(f"Tokens Used: {result.get('tokens_used')}")
print(f"Error (if any): {result.get('error', 'None')}")

if result.get('gemini_coaching'):
    print(f"\nGemini Response (first 300 chars):")
    print("-" * 70)
    print(result.get('gemini_coaching')[:300])
    print("...")
else:
    print(f"\n❌ PROBLEM: Gemini Coaching is NULL or EMPTY!")
    print(f"   Gemini Coaching value: {repr(result.get('gemini_coaching'))}")
    if result.get('error'):
        print(f"   Error message: {result.get('error')}")

print("\n" + "=" * 70)
print("Full Result Dictionary:")
print("=" * 70)
print(json.dumps(result, indent=2, default=str))
