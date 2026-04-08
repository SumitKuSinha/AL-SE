#!/usr/bin/env python3
"""Test the Study Planner endpoint with the new Gemini model"""

import sys
sys.path.insert(0, r'c:\VIT\SET conference\project')

from gemini_client import call_gemini_direct

# Simulate what the study planner sends to Gemini
test_prompt = """You are an expert educational AI coach creating a HYPER-DETAILED, DAY-BY-DAY study plan.

USER CONTEXT:
- Goal: Machine Learning
- Current level: intermediate
- Available time: 10 hours per week (spread across the week)
- Duration: 2 weeks
- Current emotional state: neutral

EMOTIONAL COACHING NOTE:
Create a balanced, practical study plan.

Generate ONLY a valid JSON response with this exact structure. NO markdown, NO code blocks, NO explanations:

{
  "plan": [
    {
      "week": 1,
      "topics": [
        {
          "name": "Topic Name",
          "objective": "What students will learn",
          "total_hours": 5,
          "schedule": [
            {"day": "Monday", "time": "09:00-09:30", "action": "Watch video", "resource": "YouTube", "duration": "30 min", "type": "learning"}
          ],
          "learning_phase": "Mon-Wed",
          "practice_phase": "Wed-Fri",
          "mood_tips": ["Take breaks"]
        }
      ]
    }
  ]
}

CRITICAL REQUIREMENTS:
1. Return ONLY valid JSON
2. Escape all quotes in string values
3. Include specific times (HH:MM-HH:MM format)
4. Provide at least 3-5 schedule items per topic"""

try:
    print("Testing Study Planner with Gemini 3.1 Flash Lite...\n")
    response = call_gemini_direct(test_prompt, temperature=0.5)
    
    # Try to parse as JSON
    import json
    plan_data = json.loads(response)
    
    print("SUCCESS! Study Plan Generated:")
    print("=" * 70)
    print(json.dumps(plan_data, indent=2)[:800])
    print("\n...")
    print("\n✅ Study Planner endpoint is working correctly!")
    
except json.JSONDecodeError as e:
    print(f"JSON Parse Error: {str(e)}")
    print(f"Response received: {response[:500]}")
except Exception as e:
    print(f"Error: {type(e).__name__}")
    print(f"Message: {str(e)[:300]}")
