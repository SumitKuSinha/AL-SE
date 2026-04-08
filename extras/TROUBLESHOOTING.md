# Quick Troubleshooting Guide

## Issue: Gemini response still showing as null/empty

### Diagnostic Checklist

```
☐ 1. Is Flask running?
     Command: curl http://127.0.0.1:5000/ 
     Expected: HTTP 200 OK

☐ 2. Is .env file present with API key?
     File: .env
     Content: GEMINI_API_KEY=AIzaSyBXR8CGqD_aC8RuPzgYw0LFKD_uXUXKCQg
     
☐ 3. Check Flask logs for error messages
     Look for: ERROR, KeyError, 404, timeout
     
☐ 4. Run direct test
     Command: python test_gemini_direct.py
     Expected Output: "✅ Gemini response received"
     
☐ 5. Verify model name is correct
     File: gemini_client.py line 34
     Content: MODEL_NAME = "gemini-2.5-flash"
```

## Common Issues & Fixes

### Issue: "GEMINI_API_KEY not found in environment variables!"

**Cause:** .env file not loaded before reading the key  
**Fix:** Check that gemini_client.py has:
```python
from dotenv import load_dotenv
load_dotenv()
```

**Verification:**
```bash
python -c "from dotenv import load_dotenv; load_dotenv(); import os; print('API Key loaded:', 'AIzaSy' in os.getenv('GEMINI_API_KEY', ''))"
```
Expected: `API Key loaded: True`

---

### Issue: "404 models/gemini-1.5-flash is not found"

**Cause:** Wrong model name (deprecated)  
**Fix:** Update gemini_client.py line 34:
```python
MODEL_NAME = "gemini-2.5-flash"  # ← Change this
```

**Verification:**
```bash
python -c "
import google.generativeai as genai
from dotenv import load_dotenv
import os
load_dotenv()
genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
models = [m.name for m in genai.list_models()]
print('gemini-2.5-flash available:', 'models/gemini-2.5-flash' in models)
"
```
Expected: `gemini-2.5-flash available: True`

---

### Issue: Timeout or Connection Error

**Cause:** API is slow or network issue  
**Fix:** 
1. Check internet connection
2. Wait a moment and retry
3. App.py has default timeout of 30 seconds

**Verification:**
```bash
python -c "
import requests
response = requests.get('https://www.google.com', timeout=5)
print('Internet OK' if response.status_code == 200 else 'Connection issue')
"
```

---

### Issue: "Session not found" in API response

**Cause:** Not logged into web interface  
**Fix:** 
1. Login at http://127.0.0.1:5000/ first
2. Use browser, not direct API calls
3. Or add authentication token to requests

**Verification:**
- Visit http://127.0.0.1:5000/
- Click "Login" 
- Should redirect to dashboard

---

## Debug Commands

### Check API Key is loaded
```bash
cd "c:\VIT\SET conference\project"
python -c "from dotenv import load_dotenv; import os; load_dotenv(); print('✅ API Key loaded' if os.getenv('GEMINI_API_KEY') else '❌ API Key missing')"
```

### List available models
```bash
python list_available_models.py
```
Look for: `gemini-2.5-flash`

### Run direct Gemini test
```bash
python test_gemini_direct.py
```
Should show: `api_success: True` and `Gemini response received`

### Check Flask logs
Look in the terminal running Flask for:
- `"Step 2: Done ✅ - Success: True"`
- `"✅ Gemini response received"`
- `"Tokens Used: {.input': ..., 'output': ...}"`

### Monitor token usage
```bash
grep "tokens_used" logs/app.log
```

---

## Reset Everything (If Needed)

```bash
# Stop Flask
# Ctrl+C in Flask terminal

# Clear Python cache
py -3 -c "import shutil; shutil.rmtree('__pycache__', ignore_errors=True)"

# Restart Flask
python app.py
```

---

## Still Having Issues?

Check this order:
1. ✓ .env file exists and has API key
2. ✓ gemini_client.py has `load_dotenv()` calls
3. ✓ MODEL_NAME = "gemini-2.5-flash" (not 1.5!)
4. ✓ Flask is running (port 5000)
5. ✓ python google-generativeai is installed
6. ✓ test_gemini_direct.py passes
7. ✓ Check logs for actual error messages

If step 6 fails, the issue is in Gemini setup.  
If step 7 shows specific errors, Google those errors + "gemini api".

---

## Expected Behavior After Fix

### Web Interface Test
```
1. Go to http://127.0.0.1:5000/dashboard
2. Click on "Chat" tab
3. Type: "I'm confused about recursion"
4. Click Send
5. Should see:
   - Emotion detected: "Confusion" (94%)
   - Strategy: "Productive Struggle..."
   - Coaching: "Hey [Name], confusion is normal..." ← AI GENERATED
```

### Flask Logs Should Show
```
INFO:gemini_client:✅ Gemini API Key loaded: AIzaSyBXR8CGqD_aC8Ru...
Step 2: Calling get_coaching_response()...
Step 2: Done ✅ - Success: True
🚀 Calling Gemini API...
✅ Gemini response received (XXX chars)
```

---

## One Last Thing

The system works in 3 layers:

```
Layer 1: RoBERTa (emotion detection)     ← Check emotion detected correctly
Layer 2: Handlers (strategy response)    ← Check strategy fields appear
Layer 3: Gemini (AI coaching)            ← ← THIS IS WHAT WAS FIXED
```

If emotion strategy appears but coaching is missing, the issue was what you're reading now (Layers 1-2 OK, Layer 3 broken). All three layers should now be working.

Test each layer to isolate any issues!
