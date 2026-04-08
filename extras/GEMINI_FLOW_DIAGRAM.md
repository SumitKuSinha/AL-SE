"""
🔄 GEMINI INTEGRATION FLOW - VISUAL GUIDE

This file shows the exact flow of data through your system.
"""

FLOW_DIAGRAM = """

═══════════════════════════════════════════════════════════════════════════════
                    🧠 COMPLETE GEMINI INTEGRATION FLOW
═══════════════════════════════════════════════════════════════════════════════

┌─────────────────────────────────────────────────────────────────────────────┐
│ STEP 1: USER SUBMITS TEXT                                                   │
│                                                                              │
│   Flask Route: POST /api/emotional-guidance                                 │
│   User Input: "I'm so confused about recursion"                            │
│                                                                              │
└─────────────────────────┬───────────────────────────────────────────────────┘
                          │
                          ↓
┌─────────────────────────────────────────────────────────────────────────────┐
│ STEP 2: DETECT EMOTION (RoBERTa)                                            │
│                                                                              │
│   Your existing RoBERTa model processes the text                           │
│   Output: emotion = "confusion", confidence = 0.92                         │
│                                                                              │
└─────────────────────────┬───────────────────────────────────────────────────┘
                          │
                          ↓
┌─────────────────────────────────────────────────────────────────────────────┐
│ STEP 3: FETCH EMOTION STRATEGY (28 Handlers)                               │
│                                                                              │
│   From app.py:                                                             │
│   emotion_strategy = emotion_strategies["confusion"](user_name)           │
│                                                                              │
│   Returns 12-field dict:                                                   │
│   {                                                                         │
│     "emotion": "Confusion",                                               │
│     "strategy": "Productive Struggle & Precision",                         │
│     "technique": "Metacognitive Gap Analysis",                            │
│     "why_it_works": "...",                                                │
│     ... (9 more fields)                                                    │
│   }                                                                         │
│                                                                              │
└─────────────────────────┬───────────────────────────────────────────────────┘
                          │
                          ↓
┌─────────────────────────────────────────────────────────────────────────────┐
│ STEP 4: FILL PROMPT TEMPLATE (gemini_client.py)                           │
│                                                                              │
│   GeminiCoach.fill_prompt_template(emotion_data, user_text)               │
│                                                                              │
│   Takes the 12 fields and injects them into:                              │
│   - SYSTEM_PROMPT_TEMPLATE                                                │
│   - USER_PROMPT_TEMPLATE                                                  │
│                                                                              │
│   Before:                                                                  │
│   "Strategy: {strategy}"                                                   │
│                                                                              │
│   After:                                                                   │
│   "Strategy: Productive Struggle & Precision"                             │
│                                                                              │
└─────────────────────────┬───────────────────────────────────────────────────┘
                          │
                          ↓
┌─────────────────────────────────────────────────────────────────────────────┐
│ STEP 5: CALL GEMINI API (gemini_client.py)                                 │
│                                                                              │
│   GeminiCoach.call_gemini(system_prompt, user_prompt)                      │
│                                                                              │
│   Sends to Gemini:                                                         │
│   ┌────────────────────────────────────────────────────────────────────┐  │
│   │ SYSTEM PROMPT:                                                     │  │
│   │ You are an expert AI Learning Coach...                            │  │
│   │ Emotion: Confusion                                                │  │
│   │ Strategy: Productive Struggle & Precision                         │  │
│   │ Task: Write EXACTLY what confuses you                            │  │
│   │ Research: Manu Kapur's Productive Struggle                        │  │
│   │                                                                    │  │
│   │ USER PROMPT:                                                      │  │
│   │ Student Input: "I'm confused about recursion"                   │  │
│   │ Help them with the task above...                                 │  │
│   └────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
└─────────────────────────┬───────────────────────────────────────────────────┘
                          │
                          ↓
┌─────────────────────────────────────────────────────────────────────────────┐
│ STEP 6: GEMINI RETURNS COACHING RESPONSE                                    │
│                                                                              │
│   "Your confusion about recursion is actually a GOOD sign. It means       │
│    you're at your learning edge. Here's what to do:                      │
│                                                                              │
│    1. Write down EXACTLY where understanding breaks:                       │
│       'I understand the base case, but not how the return value flows     │
│        back up the call stack.'                                           │
│                                                                              │
│    2. Simplify: Trace ONE recursion manually with numbers                 │
│                                                                              │
│    3. Find the prerequisite: Do you understand function call stacks?      │
│                                                                              │
│    This is productive struggle. Your brain is building deep connections..." │
│                                                                              │
└─────────────────────────┬───────────────────────────────────────────────────┘
                          │
                          ↓
┌─────────────────────────────────────────────────────────────────────────────┐
│ STEP 7: RETURN RESPONSE TO FRONTEND                                         │
│                                                                              │
│   JSON Response:                                                           │
│   {                                                                         │
│     "success": true,                                                       │
│     "emotion": "confusion",                                                │
│     "emotion_strategy": {                                                  │
│       "emotion": "Confusion",                                              │
│       "strategy": "Productive Struggle & Precision",                       │
│       ...                                                                  │
│     },                                                                     │
│     "gemini_coaching": "Your confusion about recursion is actually...",   │
│     "api_success": true,                                                   │
│     "tokens_used": {"input": 450, "output": 185}                          │
│   }                                                                         │
│                                                                              │
└─────────────────────────┬───────────────────────────────────────────────────┘
                          │
                          ↓
┌─────────────────────────────────────────────────────────────────────────────┐
│ STEP 8: FRONTEND DISPLAYS TO USER                                          │
│                                                                              │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │ 🧠 You're Experiencing: CONFUSION                                  │  │
│   │                                                                     │  │
│   │ ✅ This is a LEARNING SIGNAL                                       │  │
│   │                                                                     │  │
│   │ 💡 Your AI Coach Says:                                            │  │
│   │ "Your confusion about recursion is actually a GOOD sign...        │  │
│   │  Here's what to do: ..."                                          │  │
│   │                                                                     │  │
│   │ 📊 Strategy: Productive Struggle & Precision                       │  │
│   │ 🔬 Research: Manu Kapur's Productive Struggle Theory              │  │
│   │                                                                     │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘


═══════════════════════════════════════════════════════════════════════════════
                            CODE FLOW (Files)
═══════════════════════════════════════════════════════════════════════════════

app.py (existing)
    ↓
    ├─ emotion_strategies[emotion](user_name)  ← Returns 12-field dict
    ↓
gemini_client.py (NEW)
    ├─ get_coaching_response(emotion_data, user_text, user_name)
    ├─ GeminiCoach.fill_prompt_template()
    │  └─ Injects into:
    │     └─ gemini_prompt_template.py
    │        ├─ SYSTEM_PROMPT_TEMPLATE
    │        └─ USER_PROMPT_TEMPLATE
    └─ GeminiCoach.call_gemini()
       └─ API Call: genai.GenerativeModel("gemini-1.5-flash")
          └─ Returns coached response


═══════════════════════════════════════════════════════════════════════════════
                        WHAT YOU GET AT EACH STEP
═══════════════════════════════════════════════════════════════════════════════

Input:
    user_text = "I'm so confused about recursion"
    emotion = "confusion"
    user_name = "Alex"

↓

Emotion Handler Output (12 fields):
    {
        "emotion": "Confusion",
        "strategy": "Productive Struggle & Precision",
        "technique": "Metacognitive Gap Analysis",
        "why_it_works": "Confusion activates deep learning mechanisms...",
        ...
    }

↓

Filled Template (System Prompt):
    "You are an AI Learning Coach.
     Emotion: Confusion
     Strategy: Productive Struggle & Precision
     Task: Write EXACTLY what confuses you
     Why It Works: Confusion activates deep learning..."

↓

Gemini Response:
    "Your confusion is a LEARNING SIGNAL. Here's what to do:
     1. Write down EXACTLY where understanding breaks
     2. Simplify and trace manually
     3. Find the prerequisite knowledge..."

↓

Final JSON Response:
    {
        "emotion": "confusion",
        "emotion_strategy": {...12 fields...},
        "gemini_coaching": "Your confusion is a LEARNING SIGNAL...",
        "tokens_used": {"input": 450, "output": 185}
    }


═══════════════════════════════════════════════════════════════════════════════
                            FALLBACK STRATEGY
═══════════════════════════════════════════════════════════════════════════════

If Gemini API fails:
    emotion_strategy (ALWAYS works) + null gemini_coaching

├─ Emotion handler works 100% of the time (no API)
└─ Gemini coaching is a bonus feature (only if API works)

This means user ALWAYS gets helpful response, even if Gemini is down.

"""

print(FLOW_DIAGRAM)
