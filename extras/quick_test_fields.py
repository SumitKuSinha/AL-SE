#!/usr/bin/env python3
"""Quick test - check if emotion handlers have simple_explanation"""
import sys
sys.path.insert(0, r'c:\VIT\SET conference\project')

# Silence warnings
import warnings
warnings.filterwarnings('ignore')

# Load app without output
import logging
logging.getLogger().setLevel(logging.CRITICAL)

from app import emotion_strategies

emotions = list(emotion_strategies.keys())
print(f"\nTesting {len(emotions)} emotions...\n")

all_good = True
for emotion in emotions:
    handler = emotion_strategies[emotion]
    data = handler("Test")
    
    has_simple = "simple_explanation" in data
    has_tech = "technique_explanation" in data
    
    status = "OK" if (has_simple and has_tech) else "FAIL"
    print(f"[{status}] {emotion.ljust(20)} | simple: {str(has_simple).ljust(5)} | tech: {str(has_tech).ljust(5)}")
    
    if not (has_simple and has_tech):
        all_good = False

print()
if all_good:
    print("=" * 60)
    print("SUCCESS: All 28 emotions have simple + tech explanations!")
    print("=" * 60)
else:
    print("ERROR: Some emotions are missing fields")

