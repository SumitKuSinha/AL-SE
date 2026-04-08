#!/usr/bin/env python
"""Test the complete API response with all three fields"""

import sys
import json
from dotenv import load_dotenv

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

load_dotenv()

# Simulate the API endpoint call
from gemini_client import get_coaching_response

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

result = get_coaching_response(test_emotion_data, 'I struggle with recursion', 'Alex')

print("\n" + "="*70)
print("COMPLETE API RESPONSE TEST")
print("="*70)

print("\nField 1: emotion")
print(f"  Value: {result.get('emotion')}")

print("\nField 2: strategy")
print(f"  Value: {result.get('strategy')}")

sum_field = result.get('gemini_coaching_summary', '')
print(f"\nField 3: gemini_coaching_summary ({len(sum_field)} chars)")
print(f"  Preview: {sum_field[:100]}...")

bullets = result.get('gemini_coaching_bullets', [])
print(f"\nField 4: gemini_coaching_bullets ({len(bullets)} bullets)")
for i, bullet in enumerate(bullets[:3], 1):
    print(f"  {i}. {bullet[:50]}...")

full_field = result.get('gemini_coaching_full', '')
print(f"\nField 5: gemini_coaching_full ({len(full_field)} chars)")
print(f"  Preview: {full_field[:100]}...")

print(f"\nField 6: api_success: {result.get('api_success')}")
print(f"Field 7: tokens_used: {result.get('tokens_used')}")

print("\n" + "="*70)
print("FRONTEND RESPONSE SIMULATION")
print("="*70)

# What the frontend would receive
frontend_response = {
    "success": True,
    "emotion": result.get('emotion'),
    "emotion_strategy": result.get('strategy'),  # Simplified for example
    "gemini_coaching_summary": sum_field,
    "gemini_coaching_bullets": bullets,
    "gemini_coaching_full": full_field,
    "api_success": result.get('api_success'),
    "tokens_used": result.get('tokens_used')
}

print("\nJSON response that frontend would receive:")
print(f"  - emotion: {frontend_response['emotion']}")
print(f"  - emotion_strategy: {len(frontend_response['emotion_strategy'])} chars")
print(f"  - gemini_coaching_summary: {len(frontend_response['gemini_coaching_summary'])} chars")
print(f"  - gemini_coaching_bullets: {len(frontend_response['gemini_coaching_bullets'])} bullets")
print(f"  - gemini_coaching_full: {len(frontend_response['gemini_coaching_full'])} chars")
print(f"  - api_success: {frontend_response['api_success']}")

print("\n✅ READY FOR FRONTEND!")
print("="*70)
