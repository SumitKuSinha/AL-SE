#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Debug study plan generation to see what Gemini returns"""

import json
import sys
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(name)s: %(message)s')

# Fix encoding for Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from gemini_client import call_gemini_direct

goal = "Machine Learning"
difficulty = "beginner"
hours_per_week = 10
weeks = 2
current_emotion = "neutral"

emotion_guidance = {
    "neutral": "Create a balanced, practical study plan."
}

emotion_note = emotion_guidance.get(current_emotion.lower(), "Create a balanced, practical study plan.")

prompt = f"""You are an expert educational AI coach creating a HYPER-DETAILED, DAY-BY-DAY study plan.

USER CONTEXT:
- Goal: {goal}
- Current level: {difficulty}
- Available time: {hours_per_week} hours per week
- Duration: {weeks} weeks
- Current emotional state: {current_emotion}

EMOTIONAL COACHING NOTE:
{emotion_note}

Generate ONLY a valid JSON response with this exact structure:

{{
  "plan": [
    {{
      "week": 1,
      "topics": [
        {{
          "name": "Topic Name",
          "objective": "Learning objective",
          "total_hours": 5,
          "schedule": [
            {{"day": "Monday", "time": "09:00-09:30", "action": "Watch video", "resource": "YouTube", "duration": "30 min", "type": "learning"}}
          ],
          "learning_phase": "Monday-Wednesday",
          "practice_phase": "Thursday-Friday",
          "mood_tips": ["Tip 1", "Tip 2"]
        }}
      ]
    }}
  ]
}}

Return ONLY valid JSON - no markdown, no extra text."""

print("=" * 80)
print("DEBUGGING STUDY PLAN GENERATION")
print("=" * 80)

try:
    print("[1] Calling Gemini...")
    response = call_gemini_direct(prompt, temperature=0.5)
    print(f"[2] Got response ({len(response)} chars)")
    print(f"[3] First 300 chars:\n{response[:300]}\n")
    
    # Clean up
    response_clean = response.strip()
    if response_clean.startswith("```json"):
        response_clean = response_clean[7:]
    if response_clean.startswith("```"):
        response_clean = response_clean[3:]
    if response_clean.endswith("```"):
        response_clean = response_clean[:-3]
    response_clean = response_clean.strip()
    
    print(f"[4] After cleanup ({len(response_clean)} chars)")
    print(f"[5] Attempting JSON parse...")
    
    plan_data = json.loads(response_clean)
    print(f"[6] SUCCESS! JSON parsed")
    print(f"[7] Structure:")
    print(f"    - Weeks: {len(plan_data.get('plan', []))}")
    if plan_data.get('plan'):
        topic = plan_data['plan'][0].get('topics', [{}])[0]
        print(f"    - First topic: {topic.get('name')}")
        print(f"    - Total hours: {topic.get('total_hours')}")
        print(f"    - Schedule items: {len(topic.get('schedule', []))}")
        
except json.JSONDecodeError as e:
    print(f"[ERROR] JSON Parse failed: {e}")
    print(f"Response around error position:")
    print(response_clean[max(0, e.pos-100):min(len(response_clean), e.pos+100)])
    
except Exception as e:
    print(f"[ERROR] Unexpected: {e}")
    import traceback
    traceback.print_exc()
