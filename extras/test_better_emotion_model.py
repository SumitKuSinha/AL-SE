#!/usr/bin/env python3
"""Test alternative emotion detection models for better accuracy"""
import sys
sys.path.insert(0, r'c:\VIT\SET conference\project')

import warnings
warnings.filterwarnings('ignore')
import logging
logging.getLogger().setLevel(logging.CRITICAL)

# Test with j-hartmann model (better accuracy for subtle emotions)
from transformers import pipeline

print("=" * 80)
print("TESTING: j-hartmann/emotion-english-distilroberta-base")
print("=" * 80)

classifier = pipeline("text-classification", model="j-hartmann/emotion-english-distilroberta-base", top_k=6)

test_messages = [
    ("I cheated on that quiz and I feel terrible about it. I shouldn't have done that.", "shame/guilt/remorse"),
    ("Everyone keeps texting me while I'm trying to focus. The notifications are killing my concentration.", "annoyance/frustration"),
    ("I just watched how Sarah solved that complex problem so elegantly!", "admiration"),
    ("Haha, I've been studying wrong the whole time. Let me mess around with it!", "amusement"),
    ("I'm confused about how recursion works.", "confusion"),
]

for message, expected in test_messages:
    print(f"\nMessage: {message}")
    print(f"Expected: {expected}")
    
    results = classifier(message)
    
    print(f"Top predictions:")
    for i, result in enumerate(results[0], 1):
        emotion = result['label']
        score = result['score']
        print(f"  {i}. {emotion.ljust(15)} - {score:.4f}")
    print()

print("=" * 80)
