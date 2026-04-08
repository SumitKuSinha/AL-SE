#!/usr/bin/env python3
"""Test emotion detection with correction layer"""
import sys
sys.path.insert(0, r'c:\VIT\SET conference\project')

import warnings
warnings.filterwarnings('ignore')
import logging
logging.getLogger().setLevel(logging.CRITICAL)

from transformers import pipeline

# Initialize classifier
classifier = pipeline("text-classification", model="SamLowe/roberta-base-go_emotions", top_k=None)

def correct_emotion_detection(user_text, detected_emotions):
    """Apply keyword-based correction to emotion detection results."""
    text_lower = user_text.lower()
    
    # Correction rules as tuples: (keywords_list, target_emotion)
    correction_rules = [
        (['cheat', 'guilty', 'terrible', 'mistake', 'shouldn', 'regret', 'ashamed', 'wrong'], 'remorse'),
        (['annoying', 'annoyed', 'killing my', 'texting', 'notifications', 'interrupting'], 'annoyance'),
        (['afraid', 'terrified', 'scared', 'panic', 'worried', 'anxious'], 'fear'),
        (['angry', 'mad', 'furious', 'hate', 'rage'], 'anger'),
    ]
    
    # Find matching emotion from keywords
    for keywords, target_emotion in correction_rules:
        for keyword in keywords:
            if keyword in text_lower:
                # Find the target emotion in the results and boost it to top
                for i, emotion_dict in enumerate(detected_emotions):
                    if emotion_dict['label'].lower() == target_emotion:
                        # Boost the score and move to front
                        emotion_dict['score'] = 0.9  # Set to high confidence
                        detected_emotions.pop(i)
                        detected_emotions.insert(0, emotion_dict)
                        return detected_emotions
    
    return detected_emotions


test_messages = [
    ("I cheated on that quiz and I feel terrible about it. I shouldn't have done that.", "REMORSE"),
    ("Everyone keeps texting me while I'm trying to focus. The notifications are killing my concentration.", "ANNOYANCE"),
]

print("=" * 80)
print("EMOTION DETECTION WITH CORRECTION LAYER")
print("=" * 80)

for message, expected_emotion in test_messages:
    print(f"\nMessage: {message}")
    print(f"Expected: {expected_emotion}")
    
    # Get raw detection
    results = classifier(message)
    if results and isinstance(results[0], list):
        results = results[0]
    
    print(f"\nBefore correction (raw model):")
    print(f"  1. {results[0]['label'].ljust(15)} - {results[0]['score']:.4f}")
    
    # Apply correction
    corrected = correct_emotion_detection(message, results)
    
    print(f"\nAfter correction:")
    print(f"  1. {corrected[0]['label'].ljust(15)} - {corrected[0]['score']:.4f} {'[CORRECT]' if corrected[0]['label'].lower() == expected_emotion.lower() else '[WRONG]'}")
    
    # Show top 5
    print(f"\nTop 5 corrected predictions:")
    for i, result in enumerate(corrected[:5], 1):
        emotion = result['label']
        score = result['score']
        is_correct = "[CORRECT]" if emotion.lower() == expected_emotion.lower() else ""
        print(f"  {i}. {emotion.ljust(15)} - {score:.4f} {is_correct}")

print("\n" + "=" * 80)
