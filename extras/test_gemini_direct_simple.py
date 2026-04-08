#!/usr/bin/env python
"""Test: Call Gemini directly and see the raw response"""

import sys
import logging
import os
from dotenv import load_dotenv

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

load_dotenv()

import google.generativeai as genai

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    print("ERROR: GEMINI_API_KEY not found in .env")
    sys.exit(1)
    
genai.configure(api_key=api_key)
model = genai.GenerativeModel("gemini-2.5-flash")

prompt = """You are an AI coach. Please respond with:

[SUMMARY_START]
A 100-word summary about recursion.
[SUMMARY_END]

[BULLETS_START]
• Bullet 1
• Bullet 2
• Bullet 3
• Bullet 4
• Bullet 5
• Bullet 6  
• Bullet 7
[BULLETS_END]

[FULLRESPONSE_START]
Write 500+ words about recursion in detail.
[FULLRESPONSE_END]
"""

print("Calling Gemini with test prompt...")
print("="*70)

response = model.generate_content(
    prompt,
    generation_config=genai.types.GenerationConfig(
        temperature=0.7,
        max_output_tokens=4000,
        top_p=0.95
    )
)

text = response.text
print(f"Response length: {len(text)} characters")
print(f"Input tokens: {response.usage_metadata.prompt_token_count}")
print(f"Output tokens: {response.usage_metadata.candidates_token_count}")

print("\n" + "="*70)
print("RAW RESPONSE:")
print("="*70)
print(text[:2000])
if len(text) > 2000:
    print(f"\n... ({len(text) - 2000} more characters)\n")
    print(text[-500:])

print("\n" + "="*70)
print("MARKER CHECK:")
print("="*70)
print(f"[SUMMARY_START] found: {('[SUMMARY_START]' in text)}")
print(f"[SUMMARY_END] found: {('[SUMMARY_END]' in text)}")
print(f"[BULLETS_START] found: {('[BULLETS_START]' in text)}")
print(f"[BULLETS_END] found: {('[BULLETS_END]' in text)}")
print(f"[FULLRESPONSE_START] found: {('[FULLRESPONSE_START]' in text)}")
print(f"[FULLRESPONSE_END] found: {('[FULLRESPONSE_END]' in text)}")
