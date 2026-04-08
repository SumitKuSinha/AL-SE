#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test Gemini plan generation to debug the output"""

import json
import sys
from gemini_client import call_gemini_direct

# Fix encoding for Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

goal = "ML"
difficulty = "beginner"
hours_per_week = 10
weeks = 2
current_emotion = "neutral"

emotion_guidance = {
    "anxiety": "Include shorter study sessions (45-60 min), more frequent breaks, and confidence-building foundational topics first.",
    "neutral": "Create a balanced, practical study plan."
}

emotion_note = emotion_guidance.get(current_emotion.lower(), "Create a balanced, practical study plan.")

prompt = f"""You are an expert educational AI coach creating a HYPER-DETAILED, DAY-BY-DAY study plan.

USER CONTEXT:
- Goal: {goal}
- Current level: {difficulty}
- Available time: {hours_per_week} hours per week (spread across the week)
- Duration: {weeks} weeks
- Current emotional state: {current_emotion}

EMOTIONAL COACHING NOTE:
{emotion_note}

For EACH TOPIC include:
- Topic name and learning objective
- Total hours
- Day-by-day schedule with:
  * Specific time (e.g., "Day 1: 09:00-09:30")
  * Specific action (e.g., "Watch StatQuest Linear Regression video")
  * Specific resource (e.g., "YouTube: StatQuest channel")
  * Duration (e.g., "20 min")

Return ONLY valid JSON (no markdown, no code blocks):
{{
  "plan": [
    {{
      "week": 1,
      "topics": [
        {{
          "name": "Machine Learning Basics",
          "objective": "Understand core ML concepts",
          "total_hours": 5,
          "schedule": [
            {{"day": "Monday", "time": "09:00-09:30", "action": "Watch 3Blue1Brown: Linear Algebra", "resource": "YouTube - 3Blue1Brown", "duration": "30 min", "type": "learning"}},
            {{"day": "Tuesday", "time": "10:00-11:30", "action": "Read ML fundamentals", "resource": "Coursera ML Course", "duration": "90 min", "type": "learning"}}
          ],
          "learning_phase": "Monday-Tuesday",
          "practice_phase": "Wednesday-Friday",
          "mood_tips": ["Start with concepts first"]
        }}
      ]
    }}
  ]
}}

Be ULTRA-SPECIFIC."""

print("=" * 80)
print(" TESTING GEMINI DIRECT CALL")
print("=" * 80)

try:
    response = call_gemini_direct(prompt, temperature=0.5)
    print("\n[OK] GOT RESPONSE")
    
    # Clean up response (remove markdown)
    response_clean = response.strip()
    if response_clean.startswith("```json"):
        response_clean = response_clean[7:]
    if response_clean.startswith("```"):
        response_clean = response_clean[3:]
    if response_clean.endswith("```"):
        response_clean = response_clean[:-3]
    
    # Try to parse
    plan_data = json.loads(response_clean)
    print("\n[OK] JSON PARSED!")
    print("\nTotal weeks:", len(plan_data.get("plan", [])))
    if plan_data.get("plan"):
        first_topic = plan_data["plan"][0].get("topics", [{}])[0]
        print("First topic:", first_topic.get("name", "N/A"))
        print("Hours:", first_topic.get("total_hours", "N/A"))
        print("Has schedule?", "schedule" in first_topic)
        if "schedule" in first_topic:
            print("Schedule items:", len(first_topic["schedule"]))
            print("\nFirst 3 schedule items:")
            for item in first_topic["schedule"][:3]:
                print(f"  - {item.get('day')} {item.get('time')}: {item.get('action')[:50]}")
    
except json.JSONDecodeError as e:
    print(f"\n[ERROR] JSON Parse failed: {e}")
    print("\nFirst 800 chars of response:")
    print(response[:800])
    
except Exception as e:
    print(f"\n[ERROR]: {str(e)}")
    import traceback
    traceback.print_exc()


