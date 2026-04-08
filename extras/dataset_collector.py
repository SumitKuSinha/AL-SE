"""
Dataset Collection Guide for Emotion Fine-Tuning
For: Educational AI Coaching System

Collect student messages and label them with correct emotions.
This data will be used to fine-tune the RoBERTa emotion model.
"""

import csv
import json
from datetime import datetime
from pathlib import Path

class DatasetCollector:
    """Helper class to collect and manage emotion-labeled student messages."""
    
    EMOTIONS_28 = [
        # High Priority (100+ examples needed)
        "remorse", "annoyance", "fear", "anger", "confusion",
        "disapproval", "gratitude", "pride", "realization",
        
        # Medium Priority (50-100 examples)
        "sadness", "nervousness", "approval", "excitement", "joy",
        "surprise", "disappointment", "embarrassment", "amusement",
        
        # Lower Priority (20-50 examples)
        "caring", "relief", "love", "optimism", "desire",
        "grief", "vulnerability", "neutral"
    ]
    
    def __init__(self, output_dir="emotion_dataset"):
        """Initialize the dataset collector."""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.data = []
        
    def add_message(self, text, emotion, source="manual", context=""):
        """
        Add a student message with its emotion label.
        
        Args:
            text: The student's message
            emotion: The emotion label (one of EMOTIONS_28)
            source: Where it came from (e.g., "feedback", "forum", "submission")
            context: Additional context (e.g., "exam_stress", "cheating", "distraction")
        """
        if emotion not in self.EMOTIONS_28:
            print(f"⚠️  Warning: '{emotion}' not in standard 28 emotions")
            return
        
        entry = {
            "text": text,
            "emotion": emotion,
            "source": source,
            "context": context,
            "date_added": datetime.now().isoformat()
        }
        self.data.append(entry)
        print(f"✓ Added: {emotion} | {text[:50]}...")
    
    def save_csv(self, filename="emotion_training_data.csv"):
        """Save data as CSV for easy viewing/editing in Excel."""
        filepath = self.output_dir / filename
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=["text", "emotion", "source", "context", "date_added"])
            writer.writeheader()
            writer.writerows(self.data)
        print(f"✓ Saved {len(self.data)} examples to {filepath}")
    
    def save_json(self, filename="emotion_training_data.json"):
        """Save data as JSON for ML training."""
        filepath = self.output_dir / filename
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)
        print(f"✓ Saved {len(self.data)} examples to {filepath}")
    
    def save_huggingface_format(self, filename="emotion_dataset_hf.json"):
        """Save in HuggingFace Dataset format."""
        filepath = self.output_dir / filename
        # Convert emotion names to IDs (0-27)
        dataset = []
        for entry in self.data:
            emotion_id = self.EMOTIONS_28.index(entry['emotion'])
            dataset.append({
                "text": entry['text'],
                "label": emotion_id
            })
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(dataset, f, indent=2)
        print(f"✓ Saved HuggingFace format to {filepath}")
    
    def stats(self):
        """Print dataset statistics."""
        emotion_counts = {}
        for entry in self.data:
            emotion = entry['emotion']
            emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
        
        print("\n" + "="*60)
        print("DATASET STATISTICS")
        print("="*60)
        print(f"Total examples: {len(self.data)}")
        print("\nExamples per emotion:")
        for emotion in sorted(emotion_counts.keys()):
            count = emotion_counts[emotion]
            status = "✅ Good" if count >= 50 else "⚠️  Low" if count >= 20 else "❌ Critical"
            print(f"  {emotion:20} : {count:3} examples {status}")
        
        missing = [e for e in self.EMOTIONS_28 if emotion_counts.get(e, 0) == 0]
        if missing:
            print(f"\n⚠️  Missing emotions with no examples:")
            for emotion in missing[:5]:
                print(f"  - {emotion}")
            if len(missing) > 5:
                print(f"  ... and {len(missing) - 5} more")


# EXAMPLE: How to use the collector
if __name__ == "__main__":
    collector = DatasetCollector()
    
    # High-priority academic examples
    print("Adding training examples...\n")
    
    # Remorse examples (Academic dishonesty context)
    collector.add_message(
        "I cheated on that quiz and I feel terrible about it.",
        "remorse",
        source="feedback",
        context="academic_dishonesty"
    )
    collector.add_message(
        "I copied the homework and I regret it deeply.",
        "remorse",
        source="submission_note"
    )
    
    # Annoyance examples (Distraction context)
    collector.add_message(
        "Everyone keeps texting me while I'm studying. It's killing my focus.",
        "annoyance",
        source="feedback"
    )
    collector.add_message(
        "The constant notifications are interrupting my work.",
        "annoyance",
        source="forum_post"
    )
    
    # Fear examples (Exam stress)
    collector.add_message(
        "I'm terrified I'll fail this exam. My heart is racing.",
        "fear",
        source="helpdesk_chat",
        context="exam_stress"
    )
    
    # Pride examples (Achievement)
    collector.add_message(
        "I finally understood this concept! I'm so proud of myself.",
        "pride",
        source="feedback"
    )
    
    # Confusion examples
    collector.add_message(
        "This explanation makes absolutely no sense to me.",
        "confusion",
        source="forum_post"
    )
    
    # Approval examples
    collector.add_message(
        "Great explanation! That really helped me understand.",
        "approval",
        source="feedback"
    )
    
    # Save in all formats
    print("\n")
    collector.save_csv()
    collector.save_json()
    collector.save_huggingface_format()
    
    # Show statistics
    collector.stats()
    
    print("\n" + "="*60)
    print("NEXT STEPS:")
    print("="*60)
    print("1. Open emotion_training_data.csv in Excel")
    print("2. Add your own student messages and labels")
    print("3. Aim for 50-100 examples per high-priority emotion")
    print("4. Run collector again with more data")
    print("5. Use emotion_dataset_hf.json for fine-tuning")
