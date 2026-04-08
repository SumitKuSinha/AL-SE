#!/usr/bin/env python
"""Test the full emotional-guidance API endpoint"""

import requests
import json
import sys
import io

# Fix encoding for Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

session = requests.Session()

print("\n" + "=" * 70)
print("TESTING FULL API ENDPOINT")
print("=" * 70 + "\n")

# Step 1: Login
print("Step 1: Logging in...")
login_resp = session.post('http://127.0.0.1:5000/login', 
                         json={'username': 'test', 'password': 'test'})
print(f"  [OK] Login status: {login_resp.status_code}")

# Step 2: Test emotional-guidance endpoint
print("\nStep 2: Calling /api/emotional-guidance endpoint...")
test_data = {
    'text': 'I am struggling to understand how recursion works in Python',
    'user_name': 'TestStudent',
    'emotion': 'confusion'
}

response = session.post('http://127.0.0.1:5000/api/emotional-guidance', 
                       json=test_data)
print(f"  [OK] API response status: {response.status_code}")

# Step 3: Parse and display results
result = response.json()

print("\n" + "=" * 70)
print("RESULTS:")
print("=" * 70)

print(f"\n[OK] Success: {result.get('success')}")
print(f"[EMOTION] Emotion Detected: {result.get('emotion')}")

# Show emotion strategy
strategy = result.get('emotion_strategy', {})
if strategy:
    print(f"\n[STRATEGY]:")
    print(f"   Strategy: {strategy.get('strategy')}")
    print(f"   Technique: {strategy.get('technique')}")
    print(f"   Tip: {strategy.get('tip')[:100]}...")

# Show Gemini coaching (this was the missing piece!)
gemini = result.get('gemini_coaching', '')
if gemini:
    print(f"\n[GEMINI-AI] COACHING (NOW WORKING!):")
    print(f"   {gemini[:250]}...")
else:
    print("\n[ERROR] Gemini Coaching is MISSING or EMPTY!")

# Show tokens used
tokens = result.get('tokens_used', {})
if tokens:
    print(f"\n[TOKENS]:")
    print(f"   Input: {tokens.get('input')}")
    print(f"   Output: {tokens.get('output')}")

print("\n" + "=" * 70)
print("FULL RESPONSE JSON:")
print("=" * 70)
print(json.dumps(result, indent=2))
