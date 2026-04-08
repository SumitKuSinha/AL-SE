#!/usr/bin/env python
"""Test the fixed API endpoint response structure"""

from gemini_client import get_coaching_response

test_emotion_data = {
    'emotion': 'Confusion',
    'strategy': 'Productive Struggle & Precision',
    'technique': 'Metacognitive Gap Analysis',
    'technique_explanation': 'test',
    'why_it_works': 'test',
    'generic_task': 'test',
    'research_goal': 'test',
    'reference': 'test',
    'tip': 'test'
}

print("\n" + "="*70)
print("TESTING UPDATED API RESPONSE STRUCTURE")
print("="*70)

result = get_coaching_response(test_emotion_data, 'I struggle with recursion', 'Alex')

print("\n✅ Response Fields Check:")
print(f"  ✓ emotion: {result.get('emotion')}")
print(f"  ✓ strategy: {result.get('strategy')}")
sum_len = len(result.get('gemini_coaching_summary', '') or '')
print(f"  ✓ gemini_coaching_summary: {sum_len} chars")
bullets_count = len(result.get('gemini_coaching_bullets', []) or [])
print(f"  ✓ gemini_coaching_bullets: {bullets_count} bullets")
full_len = len(result.get('gemini_coaching_full', '') or '')
print(f"  ✓ gemini_coaching_full: {full_len} chars")
print(f"  ✓ api_success: {result.get('api_success')}")

print("\n✅ Summary Preview:")
summary = result.get('gemini_coaching_summary', '')
if summary:
    print(summary[:150] + "..." if len(summary) > 150 else summary)
else:
    print("(empty)")

print("\n✅ Bullets List:")
bullets = result.get('gemini_coaching_bullets', [])
for i, bullet in enumerate(bullets[:3], 1):
    print(f"  {i}. {bullet[:60]}...")

print("\n✅ Full Response Preview:")
full = result.get('gemini_coaching_full', '')
if full:
    print(full[:150] + "..." if len(full) > 150 else full)
else:
    print("(empty)")

print("\n" + "="*70)
print(f"TOTAL COACHING CONTENT: {sum_len + full_len} characters")
print("="*70)
