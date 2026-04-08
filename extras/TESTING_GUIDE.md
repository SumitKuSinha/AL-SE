# Quick Testing Guide - Follow-up Quiz System

## Prerequisites
- Flask server running on localhost:5000
- Database initialized (automatic on first run)
- GoEmotions model loaded (happens during Flask startup)

## Test Scenario 1: Basic Complete Flow (5-10 minutes)

### Step 1: Sign Up
1. Navigate to `http://localhost:5000`
2. Click "Sign Up"
3. Enter:
   - Email: `test@example.com`
   - Username: `TestUser`
   - Password: `password123`
4. Click Register
5. **Expected:** Redirected to login page

### Step 2: Login
1. Enter email and password
2. Click Login
3. **Expected:** Redirected to dashboard/home page

### Step 3: Take Initial Assessment (Phase 1)
1. Click "Take Quiz" button
2. Answer all 15 questions (mix of multiple choice and optional text)
3. Examples:
   - Q1: "How would you rate your current energy level?" → Select ⚡ High
   - Q5: "What's your confidence level?" → Select 💪 Medium + add text: "I'm working on it"
4. Click "Next" for each question
5. On question 15, button changes to "Complete ✓"
6. Click Complete
7. **Expected:** Shown results page with:
   - Primary emotion (e.g., "Optimism" 87%)
   - 4 other emotions detected
   - Personalized recommendations
   - 3 buttons: "Go to Chat Interface", "Take Follow-up Quiz", "Start Over"

### Step 4: Review Mood Report
1. Read the primary emotion and other detected emotions
2. Review recommendations relevant to your mood
3. Note the primary emotion detected (e.g., optimism, joy, disappointment, etc.)
4. **Expected:** All data displayed correctly with confidence scores

### Step 5: Take Follow-up Assessment (Phase 2)
1. Click "Take Follow-up Quiz" button
2. You're now in Phase 2 questionnaire
3. Answer all 15 follow-up questions (these measure progress):
   - Q1: "Did you try the strategies?" → Select 💪 Tried Some + text: "Pomodoro helped"
   - Q2: "How helpful?" → Select ⭐ Very Helpful
   - Q6: "Your mood vs initial?" → Select 😄 Much Better
   - Q11: "Anxiety level?" → Select ✓ Lower
4. Answer all questions and click Next
5. On last question, click "Complete ✓"
6. **Expected:** Redirected to progress.html

### Step 6: View Progress Visualization
1. You should see progress page with:
   - Header: "🎉 Great Progress! Attempt 2 Completed"
   - Metrics: "2 Attempts" and "Latest Primary Emotion"
   - Emotion comparison boxes (Initial vs Latest)
   - Chart showing emotion journey (2 points if this is first follow-up)
   - Improvement section with insights
   - 3 buttons: "Take Another Assessment", "Start New Session", "Continue Chat"
2. **Expected:** Both emotions visible, chart displays correctly

### Step 7: Test "Take Another Assessment"
1. Click "Take Another Assessment" button
2. You're back in Phase 2 quiz (follow-up)
3. Answer all 15 questions again
4. Complete quiz
5. On progress page, should now see:
   - "3 Attempts" (1 initial + 2 follow-ups)
   - Chart with 3 data points showing emotion progression
6. **Expected:** All 3 attempts visible in database and chart

### Step 8: Test "Start New Session"
1. Click "Start New Session"
2. Confirm in dialog
3. Redirected to Phase 1 quiz (starting fresh)
4. Answer all 15 questions for new session
5. Complete quiz → results page
6. Click "Take Follow-up Quiz"
7. Complete Phase 2
8. On progress page, verify you see:
   - 2 new attempts (1st from new session)
   - Chart shows emotion progression from new session
   - Previous session data is separate
9. **Expected:** New session is independent from first session

---

## Test Scenario 2: Database Verification

### Check if Quiz Attempts Are Stored Correctly

Open a terminal and run:

```powershell
# From project directory
python -c "
import sqlite3
conn = sqlite3.connect('users.db')
c = conn.cursor()

# Check quiz attempts
c.execute('SELECT id, user_id, session_id, attempt_number, primary_emotion FROM quiz_attempts')
print('Quiz Attempts:')
for row in c.fetchall():
    print(f'  ID: {row[0]}, User: {row[1]}, Session: {row[2]}, Attempt: {row[3]}, Emotion: {row[4]}')

# Check sessions
c.execute('SELECT id, user_id, session_name, status FROM sessions')
print('\nSessions:')
for row in c.fetchall():
    print(f'  ID: {row[0]}, User: {row[1]}, Name: {row[2]}, Status: {row[3]}')

# Check quiz responses linked to attempts
c.execute('SELECT COUNT(*) FROM quiz_responses WHERE quiz_attempt_id IS NOT NULL')
count = c.fetchone()[0]
print(f'\nTotal responses linked to attempts: {count}')

conn.close()
"
```

**Expected Output:**
```
Quiz Attempts:
  ID: 1, User: 1, Session: 1, Attempt: 1, Emotion: optimism
  ID: 2, User: 1, Session: 1, Attempt: 2, Emotion: joy
  ID: 3, User: 1, Session: 2, Attempt: 1, Emotion: confidence

Sessions:
  ID: 1, User: 1, Name: Session 2024-01-15 10:30, Status: active
  ID: 2, User: 1, Name: Session 2024-01-15 11:45, Status: active

Total responses linked to attempts: 30
```

---

## Test Scenario 3: API Endpoint Testing (Manual)

### Test /get-progress-data Endpoint

1. After completing at least 2 attempts, open Chrome Dev Tools (F12)
2. Go to Console tab
3. Paste:

```javascript
fetch('/get-progress-data')
  .then(r => r.json())
  .then(data => console.log(JSON.stringify(data, null, 2)))
```

**Expected Output:**
```json
{
  "success": true,
  "progress": [
    {
      "attempt_number": 1,
      "primary_emotion": "optimism",
      "timestamp": "2024-01-15 10:30:45"
    },
    {
      "attempt_number": 2,
      "primary_emotion": "joy",
      "timestamp": "2024-01-15 11:45:22"
    }
  ]
}
```

### Test /get-followup-question Endpoint

```javascript
fetch('/get-followup-question/1')
  .then(r => r.json())
  .then(data => console.log(JSON.stringify(data, null, 2)))
```

**Expected Output:**
```json
{
  "id": 1,
  "text": "Have you attempted any of the suggested strategies or techniques since the last check-in?",
  "options": [
    {"value": "tried_all", "label": "✅ Tried Most of Them"},
    {"value": "tried_some", "label": "💪 Tried Some Strategies"},
    ...
  ],
  "progress": "Question 1 of 15"
}
```

---

## Common Issues & Solutions

### Issue: "Take Follow-up Quiz" button doesn't appear
**Cause:** results.html not updated
**Fix:** Verify results.html has the Follow-up Quiz button
**Code:** Check for `<a href="/follow-up-quiz"...` in results.html

### Issue: Progress page shows empty state
**Cause:** Only 1 quiz attempt completed
**Solution:** This is correct - complete both Phase 1 AND Phase 2 to see progress
**Note:** After completing Phase 2 follow-up, progress page appears with data

### Issue: Chart not rendering
**Cause:** Chart.js not loading or not enough data points
**Solution:** 
- Check browser console for errors
- Ensure you have at least 2 quiz attempts
- Verify /get-progress-data returns data

### Issue: Emotion not being detected
**Cause:** GoEmotions model not loaded
**Check:** Look at Flask startup logs for "RobertaForSequenceClassification"
**If Missing:** Restart Flask server

### Issue: Can't login after signup
**Cause:** Password hashing issue
**Fix:** Verify werkzeug.security is imported
**Run:** `pip install werkzeug`

---

## Success Checklist

- [ ] Signup and login working
- [ ] Phase 1 quiz completes and detects mood
- [ ] Results page shows primary emotion with >80% confidence
- [ ] Can click "Take Follow-up Quiz" from results
- [ ] Phase 2 quiz loads and displays 15 questions
- [ ] Submitting Phase 2 answers works (no errors)
- [ ] Progress page displays after Phase 2 completion
- [ ] Progress page shows emotion comparison
- [ ] Chart displays 2+ data points
- [ ] "Take Another Assessment" button retakes Phase 2
- [ ] Progress page updates with 3+ attempts
- [ ] "Start New Session" creates independent session
- [ ] Database shows proper quiz_attempts relationships
- [ ] /get-progress-data returns correct data structure

---

## Performance Notes

- **GoEmotions Model Load:** ~5-10 seconds on first Flask startup
- **Emotion Analysis:** ~0.5-1 second per response
- **Chart Rendering:** Instant with Chart.js
- **Database Queries:** <100ms per query

---

## Debugging Tips

### Enable SQL Query Logging
Add to app.py after SQLite connection:
```python
import logging
logging.basicConfig()
logging.getLogger('sqlite3').setLevel(logging.DEBUG)
```

### Check Flask Debug Mode
Flask is running in debug mode (auto-reload on file changes)
- Check terminal for "Debug mode: on"
- Changes to Python files reload automatically
- Changes to HTML/CSS may need page refresh

### Check Network Calls
1. Open Chrome Dev Tools (F12)
2. Go to Network tab
3. Perform actions (answer question, complete quiz)
4. See POST/GET requests to endpoints
5. Click each request to see request/response data

---

## Expected User Journey Duration

- Signup/Login: 1 minute
- Phase 1 Quiz (15 Qs): 5-10 minutes
- Results Review: 2 minutes
- Phase 2 Quiz (15 Qs): 5-10 minutes
- Progress Visualization: 1 minute
- **Total First Run:** ~15-25 minutes
- **Subsequent Runs (Phase 2 only):** ~7-12 minutes

---

## Questions?

If you encounter issues:
1. Check Flask server logs for error messages
2. Look at browser console (F12) for JavaScript errors
3. Verify database tables exist: Check app.py init_db() section
4. Confirm GoEmotions model loaded on startup
