#!/usr/bin/env python3
"""
Test script to verify that all emotion handlers have simple_explanation and technique_explanation
"""

import sys
sys.path.insert(0, r'c:\VIT\SET conference\project')

from app import emotion_strategies

# Check all 28 emotions
emotions_to_check = [
    # Positive
    "admiration", "amusement", "approval", "excitement", "gratitude",
    "joy", "love", "optimism", "pride", "relief",
    # Negative
    "anger", "annoyance", "disappointment", "disapproval", "disgust",
    "fear", "grief", "remorse", "sadness", "embarrassment",
    "nervousness", "pain",
    # Ambiguous
    "confusion", "curiosity", "realization", "surprise", "desire",
    # Neutral
    "neutral"
]

print("=" * 80)
print("EMOTION HANDLER FIELD VERIFICATION")
print("=" * 80)

missing_fields = []
success_count = 0

for emotion in emotions_to_check:
    handler = emotion_strategies.get(emotion)
    if not handler:
        print(f"❌ {emotion.upper()}: Handler not found!")
        missing_fields.append((emotion, "handler"))
        continue
    
    # Call the handler
    data = handler("TestStudent")
    
    # Check required fields
    required_fields = ["emotion", "strategy", "technique", "simple_explanation", "technique_explanation"]
    missing = []
    
    for field in required_fields:
        if field not in data:
            missing.append(field)
    
    if missing:
        print(f"❌ {emotion.upper()}: Missing fields: {missing}")
        missing_fields.append((emotion, missing))
    else:
        print(f"✅ {emotion.upper()}")
        print(f"   Simple: {data['simple_explanation'][:80]}...")
        print(f"   Tech:   {data['technique_explanation'][:80]}...")
        success_count += 1

print("=" * 80)
print(f"Summary: {success_count}/28 emotions have all required fields")

if missing_fields:
    print(f"\n⚠️  Issues found in {len(missing_fields)} emotions:")
    for emotion, issue in missing_fields:
        print(f"   - {emotion}: {issue}")
else:
    print("\n✅ ALL EMOTIONS HAVE REQUIRED FIELDS!")

print("=" * 80)
