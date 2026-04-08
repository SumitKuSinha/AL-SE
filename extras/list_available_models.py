#!/usr/bin/env python
"""Check what models are available with our API key"""

import os
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
print(f"API Key loaded: {GEMINI_API_KEY[:20] if GEMINI_API_KEY else 'NOT FOUND'}...")

if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    
    print("\n" + "=" * 70)
    print("AVAILABLE MODELS:")
    print("=" * 70)
    
    try:
        models = genai.list_models()
        for model in models:
            print(f"\n  Model: {model.name}")
            print(f"  Display Name: {model.display_name}")
            print(f"  Description: {model.description}")
            if hasattr(model, 'supported_generation_methods'):
                print(f"  Supported Methods: {model.supported_generation_methods}")
    except Exception as e:
        print(f"ERROR: {e}")
        print(f"Error Type: {type(e).__name__}")
