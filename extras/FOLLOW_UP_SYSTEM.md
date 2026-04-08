# Follow-Up Quiz System - Complete Documentation

## Overview

The mood-based learning system now includes a comprehensive **multi-phase assessment system** that allows students to:

1. **Take Initial Assessment (Phase 1)** - Detect current mood and get personalized strategies
2. **Work on Strategies** - Apply recommended techniques for 1-2 hours
3. **Take Follow-up Assessment (Phase 2)** - Track progress and measure intervention effectiveness
4. **View Progress** - Visualize mood changes over multiple attempts
5. **Repeat Indefinitely** - Continue refining strategies with unlimited retakes

---

## System Architecture

### Database Schema

Three key tables manage the multi-phase system:

```
sessions
├── id (PK)
├── user_id (FK → users)
├── session_name (e.g., "Session 2024-01-15")
├── status (active/completed)
├── created_at
└── last_quiz_at

quiz_attempts
├── id (PK)
├── session_id (FK → sessions)
├── user_id (FK → users)
├── attempt_number (1, 2, 3, ...)
├── primary_emotion (detected emotion)
├── emotions_json (all emotions with scores)
└── timestamp

quiz_responses
├── id (PK)
├── user_id (FK → users)
├── quiz_attempt_id (FK → quiz_attempts)
├── question_id
├── response (combined selected_option + custom_text)
├── emotion_detected
├── score
└── timestamp
```

### Two-Phase Questionnaire

#### Phase 1 (Initial Assessment) - 15 Questions
Focus: Establishing baseline emotional state and learning challenges
- Energy/motivation assessment
- Confidence levels
- Understanding and comprehension
- Stress/anxiety evaluation
- Motivation and inspiration
- Support system awareness
- Learning satisfaction

#### Phase 2 (Follow-up Assessment) - 15 Questions
Focus: Measuring progress and intervention effectiveness
- Strategy adoption ("Have you tried the suggestions?")
- Technique effectiveness ("How helpful were they?")
- Confidence changes ("How has confidence changed?")
- Energy improvement tracking
- Comprehension gains
- Mood comparison (directly vs initial)
- Obstacle manageability
- Success acknowledgment ("Any small wins?")
- Habit frequency ("How often using techniques?")
- Control/agency ("More in control now?")
- Anxiety reduction
- Interest changes
- Challenge readiness
- Sleep/recovery quality
- Intent to continue

---

## User Flow

### Complete Multi-Assessment Journey

```
1. User logs in
   ↓
2. Clicks "Take Quiz"
   ↓
3. Completes Phase 1 (15 questions)
   ↓
4. System detects mood + provides strategies
   ↓
5. [Student works for 1-2 hours with strategies]
   ↓
6. [After 1 hour: System sends notifications every 30 mins]
   ↓
7. User clicks "Take Follow-up Quiz"
   ↓
8. Completes Phase 2 (15 questions)
   ↓
9. System analyzes progress and shows comparison
   ↓
10. Progress page displays:
    - Initial emotion vs Latest emotion
    - Emotion journey chart (multiple attempts)
    - Improvement metrics
    ↓
11. User can:
    - Take another assessment (repeats Phase 2)
    - Start new session (fresh Phase 1 quiz)
    - Continue chatting
```

---

## API Routes

### Quiz Management Routes

| Route | Method | Purpose |
|-------|--------|---------|
| `/quiz` | GET | Display Phase 1 questionnaire (initial) |
| `/get-question/<id>` | GET | Fetch individual Phase 1 question |
| `/submit-answer` | POST | Submit Phase 1 answer & analyze emotion |
| `/submit-quiz` | GET | Complete Phase 1 quiz, show mood report |
| `/follow-up-quiz` | GET | Display Phase 2 questionnaire (follow-up) |
| `/get-followup-question/<id>` | GET | Fetch individual Phase 2 question |
| `/submit-followup-answer` | POST | Submit Phase 2 answer & analyze |
| `/complete-followup-quiz` | GET | Finalize Phase 2, show progress |

### Data Retrieval Routes

| Route | Method | Purpose | Returns |
|-------|--------|---------|---------|
| `/get-progress-data` | GET | Get all quiz attempts for visualization | JSON: `{ progress: [{attempt_number, primary_emotion, timestamp}] }` |
| `/get-session` | GET | Get current active session | JSON: Session details |

### Session Management Routes

| Route | Method | Purpose |
|-------|--------|---------|
| `/create-session` | POST | Create new learning session |
| `/get-session` | GET | Retrieve active session |

---

## Response Data Formats

### GET /get-followup-question/<id>
```json
{
  "id": 1,
  "text": "Have you attempted any of the suggested strategies...",
  "options": [
    {"value": "tried_all", "label": "✅ Tried Most of Them"},
    {"value": "tried_some", "label": "💪 Tried Some Strategies"},
    ...
  ],
  "progress": "Question 1 of 15"
}
```

### POST /submit-followup-answer
```json
{
  "question_id": 1,
  "selected_option": "tried_some",
  "custom_text": "The pomodoro technique really helped me focus"
}
```

Response:
```json
{
  "success": true,
  "emotion": "optimism",
  "score": 0.87
}
```

### GET /get-progress-data
```json
{
  "success": true,
  "progress": [
    {
      "attempt_number": 1,
      "primary_emotion": "disappointment",
      "timestamp": "2024-01-15 10:30:45"
    },
    {
      "attempt_number": 2,
      "primary_emotion": "optimism",
      "timestamp": "2024-01-15 11:45:22"
    },
    {
      "attempt_number": 3,
      "primary_emotion": "joy",
      "timestamp": "2024-01-15 13:15:10"
    }
  ]
}
```

---

## Frontend Templates

### follow-up-quiz.html
**Purpose:** Display Phase 2 questionnaire with progress tracking

**Features:**
- 15-question quiz with progress bar
- Multiple choice options with emoji labels
- Optional custom text input for each question
- Progress tracking: "Question 5 of 15"
- Previous/Next navigation with state preservation
- Error messages for incomplete answers
- Automatic submission of responses to backend

**Flow:**
1. User answers question → Response sent via `/submit-followup-answer`
2. Progress bar updates
3. Next question loads
4. On question 15 → "Next" button changes to "Complete ✓"
5. Clicking Complete → Redirect to `/complete-followup-quiz`

### progress.html
**Purpose:** Display progress visualization and mood comparison

**Features:**
- Header showing completion badge ("Attempt 3 Completed")
- Metrics grid:
  - Number of attempts completed
  - Latest primary emotion
- Emotion comparison boxes:
  - Initial assessment emotion
  - Latest assessment emotion
- Line chart (Chart.js) showing emotion journey:
  - X-axis: Attempt numbers
  - Y-axis: Assessment sequence
  - Color gradient for visual appeal
  - Hover to see emotion details
- Improvements section with key insights
- Action buttons:
  - "Take Another Assessment" → `/follow-up-quiz` (repeats Phase 2)
  - "Start New Session" → `/create-session` then `/quiz` (new Phase 1)
  - "Continue Chat" → `/dashboard` (return to chat)

**Data Sources:**
- Fetches from `/get-progress-data` on page load
- Shows empty state if < 1 attempt exists
- Fully client-side rendering with Chart.js

---

## Emotion Analysis

### Integration Points

1. **During Phase 2 Answer Submission:**
   - Combined response = selected_option + custom_text
   - Analyzed by GoEmotions RoBERTa model
   - Detects all 28 emotions with confidence scores
   - Top emotion stored in `quiz_responses.emotion_detected`

2. **After Phase 2 Completion:**
   - All 15 responses combined and re-analyzed
   - Primary emotion = highest scoring emotion
   - All emotions stored in `quiz_attempts.emotions_json`
   - Allows detailed emotion progression tracking

### Example Analysis
```
User Response: "I tried the pomodoro technique and it really helped me focus better!"
GoEmotions Output: [
  {"label": "admiration", "score": 0.78},
  {"label": "optimism", "score": 0.65},
  {"label": "joy", "score": 0.58},
  {"label": "relief", "score": 0.42},
  ...
]
Primary Emotion: admiration
```

---

## Session Management Logic

### Creating a New Phase 2 Attempt

When user navigates to `/follow-up-quiz`:

1. Check if user is authenticated
2. Get the most recent active session
3. Count existing quiz_attempts for this session
4. Create new quiz_attempt with `attempt_number = count + 1`
5. Store `current_quiz_attempt_id` in Flask session (for reference during quiz)
6. Display follow-up-quiz.html

### Data Flow During Quiz Submission

```
User submits answer for question 1
→ POST /submit-followup-answer
→ Quiz response stored with quiz_attempt_id
→ User progresses to question 2
→ Repeat for all 15 questions
→ User clicks "Complete"
→ GET /complete-followup-quiz
→ All responses analyzed together
→ Primary emotion updated in quiz_attempts
→ Display progress.html with /get-progress-data
```

---

## Testing the System

### Test Scenario 1: Complete Multi-Phase Flow
1. **Sign up** with new account
2. **Take Phase 1 quiz** (15 questions)
3. **Verify mood detection** - Check what primary emotion was detected
4. **Talk with AI** - Get personalized strategies
5. **Take Phase 2 quiz** (15 questions)
6. **View progress page** - Should show both attempts and comparison
7. **Verify chart** - Should display emotion journey

### Test Scenario 2: Multiple Retakes
1. Complete Phase 1 & Phase 2 as above
2. Go to progress page
3. Click **"Take Another Assessment"**
4. Complete another Phase 2 quiz
5. Verify progress page shows 3 attempts (1 initial + 2 follow-ups)
6. Check chart displays all 3 emotions in sequence

### Test Scenario 3: New Session
1. Complete Phase 1 & Phase 2 as above
2. Go to progress page
3. Click **"Start New Session"**
4. Verify redirected to `/quiz` (new Phase 1)
5. Complete new quiz
6. Verify new session created with `attempt_number = 1`
7. Previous session remains in database with status 'active'

---

## Database Queries

### Get All Attempts for a User
```sql
SELECT attempt_number, primary_emotion, timestamp 
FROM quiz_attempts 
WHERE user_id = ? 
ORDER BY timestamp ASC
```

### Get All Responses for a Specific Attempt
```sql
SELECT question_id, response, emotion_detected, score 
FROM quiz_responses 
WHERE quiz_attempt_id = ? 
ORDER BY question_id ASC
```

### Get Active Sessions
```sql
SELECT * FROM sessions 
WHERE user_id = ? AND status = 'active' 
ORDER BY created_at DESC
```

### Track Progress Across Attempts
```sql
SELECT 
    qa.attempt_number,
    qa.primary_emotion,
    COUNT(qr.id) as responses_count,
    AVG(qr.score) as avg_emotion_score
FROM quiz_attempts qa
LEFT JOIN quiz_responses qr ON qa.id = qr.quiz_attempt_id
WHERE qa.user_id = ?
GROUP BY qa.attempt_number
ORDER BY qa.timestamp ASC
```

---

## Implementation Status

### ✅ COMPLETED
- [x] Database schema with sessions, quiz_attempts, quiz_responses tables
- [x] Phase 2 questionnaire (15 research-backed questions)
- [x] Session management routes (/create-session, /get-session)
- [x] Follow-up quiz routes (/follow-up-quiz, /get-followup-question, /submit-followup-answer, /complete-followup-quiz)
- [x] Progress data retrieval (/get-progress-data)
- [x] follow-up-quiz.html template with state management
- [x] progress.html template with Chart.js visualization
- [x] Proper emotion analysis on Phase 2 responses
- [x] Quiz attempt tracking with attempt numbers

### ⏳ PENDING (Optional Enhancements)
- [ ] Notification system (1-hour timer + 30-minute reminders)
- [ ] Update dashboard.html with session management UI
- [ ] Add "Sessions History" view
- [ ] Automatic reminder notifications
- [ ] Export progress data as PDF

---

## Code Examples

### Show Current Progress in Chat Interface
```javascript
async function showProgress() {
  const response = await fetch('/get-progress-data');
  const data = await response.json();
  
  if (data.success && data.progress.length > 0) {
    const latest = data.progress[data.progress.length - 1];
    console.log(`Latest emotion: ${latest.primary_emotion}`);
    console.log(`Total attempts: ${data.progress.length}`);
  }
}
```

### Create and Next Quiz Attempt
```javascript
async function startFollowUpQuiz() {
  // Automatically handled in /follow-up-quiz route
  window.location.href = '/follow-up-quiz';
  // Route creates new quiz_attempt with incremented attempt_number
}
```

### Get Emotion Progression
```python
def get_emotion_progression(user_id):
    conn = sqlite3.connect(DATABASE_PATH)
    c = conn.cursor()
    
    c.execute('''
        SELECT attempt_number, primary_emotion 
        FROM quiz_attempts 
        WHERE user_id = ? 
        ORDER BY timestamp ASC
    ''', (user_id,))
    
    return c.fetchall()
    # Returns: [(1, 'disappointment'), (2, 'optimism'), (3, 'joy')]
```

---

## Error Handling

### Common Issues and Fixes

**Issue:** "Not authenticated" on progress page
- **Cause:** Session expired or user not logged in
- **Fix:** Redirect to login, re-authenticate, then navigate to progress page

**Issue:** Progress chart shows only 1 point
- **Cause:** Only completed 1 quiz attempt
- **Cause:** Change showEmptyState threshold (currently < 1)
- **Fix:** Complete both Phase 1 and Phase 2 quizzes

**Issue:** Empty quiz attempts list
- **Cause:** No quiz_attempts created for this user
- **Fix:** Verify /follow-up-quiz creates attempt on load

**Issue:** Responses not linking to attempt
- **Cause:** current_quiz_attempt_id not stored in session
- **Fix:** Verify /follow-up-quiz stores `session['current_quiz_attempt_id']`

---

## Future Enhancements

1. **Notification System**
   - 1-hour countdown timer after Phase 1
   - Push notifications every 30 minutes
   - Option to reschedule quiz

2. **Advanced Analytics**
   - Emotion trend analysis (improving/declining)
   - Most effective strategies by emotion
   - Comparative metrics vs other students

3. **Adaptive Recommendations**
   - AI suggests different strategies based on Phase 2 results
   - Customized Phase 3 questions based on progress
   - Smart retake scheduling

4. **Progress Reports**
   - PDF export with emotion timeline
   - Week-over-week comparison
   - Strategy effectiveness report

5. **Social Features**
   - Anonymous peer comparison
   - Success story sharing
   - Study buddy matching by mood profile

---

## Support & Troubleshooting

For issues:
1. Check browser console for JavaScript errors
2. Verify SQLite database has tables created
3. Check Flask logs for backend errors
4. Ensure GoEmotions model loaded successfully
5. Verify session['user_id'] is set (check login route)

**Success indicators:**
- ✓ Phase 1 quiz completes and shows mood report
- ✓ Phase 2 quiz loads and submits answers
- ✓ Progress page displays emotion chart
- ✓ Multiple attempts tracked in database
