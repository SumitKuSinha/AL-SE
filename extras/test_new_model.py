#!/usr/bin/env python3
"""Test if the new Gemini 3.1 Flash Lite model works for Chat"""

import sys
sys.path.insert(0, r'c:\VIT\SET conference\project')

from gemini_client import call_gemini_direct

# Test with a simple prompt matching the user's chat message
test_prompt = """You are an AI coach helping a confused student. 

The student says: 'I don't know what to do, there's a lot of work to do'

Provide a brief, encouraging response focusing on:
1. Understanding their feeling
2. A concrete next step
3. A motivational push

Be warm and supportive, use encouraging tone."""

try:
    print("Calling Gemini 3.1 Flash Lite model...")
    response = call_gemini_direct(test_prompt, temperature=0.7)
    print('\nSUCCESS! GEMINI RESPONSE RECEIVED:\n')
    print('=' * 70)
    print(response)
    print('=' * 70)
    print('\nYour Chat feature is now working with 500 RPD free tier!')
except Exception as e:
    print(f'\nError: {type(e).__name__}')
    print(f'Message: {str(e)[:500]}')
