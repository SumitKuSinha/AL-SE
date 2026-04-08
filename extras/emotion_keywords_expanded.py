"""
Enhanced emotion detection correction with expanded keywords for educational context.
Use this to improve detection while collecting data for fine-tuning.
"""

EMOTION_KEYWORDS = {
    # Academic-related emotions
    "remorse": [
        "cheat", "cheated", "cheating", "guilty", "terrible", "ashamed",
        "shouldn't", "shouldn't have", "shouldn't of", "regret", "regretful",
        "mistake", "made a mistake", "wrong", "i failed", "plagiarism",
        "dishonest", "dishonesty", "copied", "unfair advantage"
    ],
    
    "annoyance": [
        "annoying", "annoyed", "kill", "killing my", "texting", "notifications",
        "interrupting", "interrupted", "distraction", "distracting", "bothering",
        "annoyer", "pest", "nuisance", "ugh", "argh", "interruptions"
    ],
    
    "fear": [
        "afraid", "terrified", "scared", "panic", "worry", "worried", "anxious",
        "anxiety", "nervous", "dread", "frightened", "horrified", "terror",
        "fail", "failing", "won't make it", "can't do it", "too hard"
    ],
    
    "anger": [
        "angry", "mad", "furious", "hate", "hated", "rage", "infuriated",
        "outraged", "livid", "damn", "crap", "screw", "unfair", "unjust",
        "discriminated", "treated unfairly"
    ],
    
    "confusion": [
        "confuse", "confused", "confusing", "don't understand", "makes no sense",
        "lost", "unclear", "bewildered", "what", "huh", "don't get",
        "lost me there", "not clear", "unclear explanation"
    ],
    
    "disappointment": [
        "disappointed", "disappointing", "expected better", "let down", "letdown",
        "worse than", "not as good", "failed to", "didn't work", "hopeful but",
        "thought it would", "underwhelming", "fell short"
    ],
    
    "sadness": [
        "sad", "sadness", "depressed", "depression", "down", "gloomy", "unhappy",
        "miserable", "grief", "sorrowful", "blue", "moody", "heartbroken",
        "can't", "feel like giving up", "hopeless"
    ],
    
    "approval": [
        "great", "awesome", "excellent", "perfect", "love it", "amazing",
        "brilliant", "fantastic", "wonderful", "impressed", "well done",
        "proud", "proud of", "achievement", "success"
    ],
    
    "gratitude": [
        "thank", "thanks", "grateful", "appreciate", "appreciate you", "helped me",
        "so helpful", "grateful for", "thank you", "indebted", "blessed"
    ],
    
    "pride": [
        "proud", "achievement", "accomplished", "success", "succeeded", "finally",
        "finally got it", "nailed it", "aced it", "made it", "accomplished",
        "overcame", "learned", "master", "mastered"
    ],
    
    "realization": [
        "realize", "realized", "understand", "understand now", "oh i see",
        "aha", "now i get it", "finally see", "click", "get it now",
        "dawned on me", "it hit me", "finally understand"
    ],
    
    "nervousness": [
        "nervous", "jittery", "anxious", "tense", "uneasy", "uncomfortable",
        "shaky", "trembling", "heart racing", "worried", "can't focus",
        "butterflies", "fidgety"
    ],
    
    "neutral": [
        "okay", "alright", "fine", "whatever", "sure", "i guess", "if you say so",
        "understood", "got it", "noted"
    ]
}

def correct_emotion_detection_expanded(user_text, detected_emotions):
    """
    Apply expanded keyword-based correction to emotion detection results.
    Fixes known model accuracy issues by detecting emotion-specific keywords.
    
    Args:
        user_text: The student's message
        detected_emotions: List of dicts with 'label' and 'score' keys
    
    Returns:
        Corrected list of emotion dicts with top emotion boosted
    """
    text_lower = user_text.lower()
    
    # Check each emotion's keywords
    for emotion, keywords in EMOTION_KEYWORDS.items():
        for keyword in keywords:
            if keyword in text_lower:
                # Found a matching keyword
                # Boost this emotion to top priority
                for i, emotion_dict in enumerate(detected_emotions):
                    if emotion_dict['label'].lower() == emotion:
                        emotion_dict['score'] = 0.9
                        detected_emotions.pop(i)
                        detected_emotions.insert(0, emotion_dict)
                        return detected_emotions
    
    # No keywords matched, return ordered by original scores
    return detected_emotions


# Test the expanded keywords
if __name__ == "__main__":
    test_messages = [
        "I cheated on that quiz and I feel terrible about it.",
        "Everyone keeps texting me and notifications are killing my focus.",
        "I'm so nervous about this exam, my heart is racing.",
        "I finally understand this concept! I'm so proud I got it.",
        "This explanation makes no sense, I'm confused.",
        "I accomplished my goal and I'm so proud!",
        "I appreciate your help, thank you so much.",
        "This is unfair treatment, I hate how they graded this.",
    ]
    
    # Mock emotion detection results (simulate model output)
    mock_results = [
        [{"label": "fear", "score": 0.47}, {"label": "remorse", "score": 0.21}],
        [{"label": "disappointment", "score": 0.40}, {"label": "annoyance", "score": 0.28}],
        [{"label": "fear", "score": 0.55}, {"label": "nervousness", "score": 0.22}],
        [{"label": "approval", "score": 0.45}, {"label": "pride", "score": 0.32}],
        [{"label": "nervousness", "score": 0.40}, {"label": "confusion", "score": 0.35}],
        [{"label": "approval", "score": 0.50}, {"label": "pride", "score": 0.30}],
        [{"label": "gratitude", "score": 0.60}, {"label": "approval", "score": 0.25}],
        [{"label": "disappointment", "score": 0.45}, {"label": "anger", "score": 0.32}],
    ]
    
    print("=" * 80)
    print("EXPANDED KEYWORD-BASED EMOTION CORRECTION TEST")
    print("=" * 80)
    
    for msg, results in zip(test_messages, mock_results):
        corrected = correct_emotion_detection_expanded(msg, results.copy())
        print(f"\nMessage: \"{msg}\"")
        print(f"Before: {results[0]['label']} ({results[0]['score']:.2f})")
        print(f"After:  {corrected[0]['label']} ({corrected[0]['score']:.2f})")
        if results[0]['label'] != corrected[0]['label']:
            print("✅ CORRECTED")
        else:
            print("✓ Already correct")
