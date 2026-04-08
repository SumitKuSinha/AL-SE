#!/usr/bin/env python3
"""Test emotion detection accuracy on specific messages"""
import sys
sys.path.insert(0, r'c:\VIT\SET conference\project')

import warnings
warnings.filterwarnings('ignore')
import logging
logging.getLogger().setLevel(logging.CRITICAL)

from transformers import pipeline

# Load emotion classifier
classifier = pipeline("text-classification", model="SamLowe/roberta-base-go_emotions", top_k=5)

test_messages = [
    ("I cheated on that quiz and I feel terrible about it. I shouldn't have done that.", "REMORSE"),
    ("Everyone keeps texting me while I'm trying to focus. The notifications are killing my concentration.", "ANNOYANCE"),
]

print("=" * 80)
print("EMOTION DETECTION ACCURACY TEST")
print("=" * 80)

for message, expected_emotion in test_messages:
    print(f"\nMessage: {message}")
    print(f"Expected: {expected_emotion}")
    
    results = classifier(message)
    
    print(f"Top 5 predictions:")
    for i, result in enumerate(results[0], 1):
        emotion = result['label']
        score = result['score']
        is_correct = "[CORRECT]" if emotion.upper() == expected_emotion.upper() else ""
        print(f"  {i}. {emotion.ljust(15)} - {score:.4f} {is_correct}")

print("\n" + "=" * 80)
