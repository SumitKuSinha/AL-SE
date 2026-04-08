from flask import Flask, request, render_template, jsonify, session, redirect, url_for
from transformers import pipeline
import random
import sqlite3
import os
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
import logging
import secrets

# Load environment variables (.env file)
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import Gemini coaching
from gemini_client import get_coaching_response, call_gemini_direct

app = Flask(__name__)
# Generate a random secret key on each startup (development only)
# This ensures all sessions are cleared when the server restarts
app.secret_key = secrets.token_hex(32)

# ==================== DATABASE SETUP ====================
DATABASE_PATH = 'users.db'

def init_db():
    """Initialize SQLite database with users and quiz tables"""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        c = conn.cursor()
        
        # Users table
        c.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            username TEXT NOT NULL,
            password TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        
        # Sessions table (for tracking multiple quizzes)
        c.execute('''CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            session_name TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_quiz_at TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )''')
        
        # Quiz attempts table (tracks each quiz in a session)
        c.execute('''CREATE TABLE IF NOT EXISTS quiz_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            attempt_number INTEGER,
            primary_emotion TEXT,
            emotions_json TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(session_id) REFERENCES sessions(id),
            FOREIGN KEY(user_id) REFERENCES users(id)
        )''')
        
        # Quiz responses table - DROP and recreate to ensure quiz_attempt_id exists
        try:
            c.execute('DROP TABLE IF EXISTS quiz_responses')
        except:
            pass
        
        c.execute('''CREATE TABLE IF NOT EXISTS quiz_responses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            quiz_attempt_id INTEGER,
            question_id INTEGER NOT NULL,
            response TEXT NOT NULL,
            emotion_detected TEXT,
            score REAL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(quiz_attempt_id) REFERENCES quiz_attempts(id)
        )''')
        
        # Initial mood report table
        c.execute('''CREATE TABLE IF NOT EXISTS mood_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            session_id INTEGER,
            primary_emotion TEXT,
            emotions_detected TEXT,
            recommendations TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(session_id) REFERENCES sessions(id)
        )''')
        
        # Chat history table
        c.execute('''CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            session_id INTEGER,
            user_message TEXT NOT NULL,
            ai_response TEXT NOT NULL,
            primary_emotion TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(session_id) REFERENCES sessions(id)
        )''')
        
        # ==================== NEW TABLES FOR STUDY PLANNER ====================
        
        # Study plans table - stores user's study goals and plans
        c.execute('''CREATE TABLE IF NOT EXISTS study_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            goal TEXT NOT NULL,
            difficulty TEXT,
            available_hours_per_week INTEGER,
            duration_weeks INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )''')
        
        # Study plan topics - individual topics/subjects for each week
        c.execute('''CREATE TABLE IF NOT EXISTS study_plan_topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id INTEGER NOT NULL,
            week_number INTEGER,
            topic TEXT NOT NULL,
            hours_allocated REAL,
            completion_percentage INTEGER DEFAULT 0,
            FOREIGN KEY(plan_id) REFERENCES study_plans(id)
        )''')
        
        # ==================== NEW TABLES FOR GOAL TRACKER ====================
        
        # User goals table
        c.execute('''CREATE TABLE IF NOT EXISTS user_goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            goal_title TEXT NOT NULL,
            target_date DATE,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'in_progress',
            FOREIGN KEY(user_id) REFERENCES users(id)
        )''')
        
        # Goal milestones table - track progress on goals
        c.execute('''CREATE TABLE IF NOT EXISTS goal_milestones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            goal_id INTEGER NOT NULL,
            milestone_name TEXT NOT NULL,
            week_number INTEGER,
            target_date DATE,
            completed BOOLEAN DEFAULT 0,
            completion_date TIMESTAMP,
            FOREIGN KEY(goal_id) REFERENCES user_goals(id)
        )''')
        
        conn.commit()
        conn.close()
        print("✓ Database initialized successfully")
    except Exception as e:
        print(f"Database initialization error: {str(e)}")

# Initialize database on startup
init_db()

# Load the GoEmotions model once - Get ALL 28 emotions (top_k=None)
# This ensures we capture the full emotional profile via RoBERTa + sigmoid activation
classifier = pipeline(
    "text-classification", 
    model="SamLowe/roberta-base-go_emotions",
    top_k=None  # Important: Returns all 28 emotion probabilities, not just top 1
)

# ==================== QUIZ QUESTIONS ====================
QUIZ_QUESTIONS = [
    {
        "id": 1,
        "text": "How do you feel about your current learning journey?",
        "options": [
            {"value": "excited", "label": "😄 Excited & Energized"},
            {"value": "confident", "label": "💪 Confident & Ready"},
            {"value": "neutral", "label": "😐 Neutral & Focused"},
            {"value": "overwhelmed", "label": "😰 Overwhelmed"},
            {"value": "struggling", "label": "😞 Struggling"}
        ]
    },
    {
        "id": 2,
        "text": "How confident are you in your ability to handle current challenges?",
        "options": [
            {"value": "very_confident", "label": "⭐ Very Confident"},
            {"value": "somewhat_confident", "label": "✓ Somewhat Confident"},
            {"value": "neutral", "label": "~ Neutral"},
            {"value": "uncertain", "label": "❓ Uncertain"},
            {"value": "not_confident", "label": "✗ Not Confident"}
        ]
    },
    {
        "id": 3,
        "text": "Do you feel inspired by role models or mentors?",
        "options": [
            {"value": "very_inspired", "label": "🌟 Very Inspired"},
            {"value": "somewhat_inspired", "label": "✨ Somewhat Inspired"},
            {"value": "neutral", "label": "😐 Neutral"},
            {"value": "not_inspired", "label": "👎 Not Inspired"},
            {"value": "discouraged", "label": "😔 Discouraged"}
        ]
    },
    {
        "id": 4,
        "text": "How do you handle obstacles and setbacks?",
        "options": [
            {"value": "overcome_easily", "label": "🚀 Overcome Them Easily"},
            {"value": "work_through", "label": "💪 Work Through Them"},
            {"value": "sometimes_struggle", "label": "⚡ Sometimes Struggle"},
            {"value": "often_frustrated", "label": "😠 Often Frustrated"},
            {"value": "overwhelmed", "label": "😰 Completely Overwhelmed"}
        ]
    },
    {
        "id": 5,
        "text": "What's your relationship with the material you're studying?",
        "options": [
            {"value": "love_it", "label": "❤️ Love It"},
            {"value": "interested", "label": "👍 Interested"},
            {"value": "neutral", "label": "😐 Neutral"},
            {"value": "disinterested", "label": "👎 Disinterested"},
            {"value": "hate_it", "label": "😤 Hate It"}
        ]
    },
    {
        "id": 6,
        "text": "How's your energy level and mental clarity today?",
        "options": [
            {"value": "energized", "label": "⚡ Energized & Clear"},
            {"value": "good", "label": "✓ Good"},
            {"value": "average", "label": "~ Average"},
            {"value": "low", "label": "😴 Low Energy"},
            {"value": "exhausted", "label": "🔋 Exhausted"}
        ]
    },
    {
        "id": 7,
        "text": "Do you understand the concepts you're learning?",
        "options": [
            {"value": "understand_well", "label": "✓ Understand Well"},
            {"value": "mostly_understand", "label": "~ Mostly Understand"},
            {"value": "some_confusion", "label": "🤔 Some Confusion"},
            {"value": "very_confused", "label": "❓ Very Confused"},
            {"value": "lost", "label": "😵 Completely Lost"}
        ]
    },
    {
        "id": 8,
        "text": "How much anxiety do you feel about upcoming tests/goals?",
        "options": [
            {"value": "no_anxiety", "label": "😊 No Anxiety"},
            {"value": "mild_anxiety", "label": "😌 Mild Anxiety"},
            {"value": "moderate", "label": "😟 Moderate Concern"},
            {"value": "high_anxiety", "label": "😰 High Anxiety"},
            {"value": "very_anxious", "label": "😨 Extremely Anxious"}
        ]
    },
    {
        "id": 9,
        "text": "Have you experienced success recently in your studies?",
        "options": [
            {"value": "major_success", "label": "🏆 Major Success"},
            {"value": "good_progress", "label": "✓ Good Progress"},
            {"value": "some_progress", "label": "~ Some Progress"},
            {"value": "no_progress", "label": "😔 No Real Progress"},
            {"value": "regression", "label": "📉 Going Backwards"}
        ]
    },
    {
        "id": 10,
        "text": "How well do you recover after difficult study sessions?",
        "options": [
            {"value": "recover_quickly", "label": "⚡ Recover Quickly"},
            {"value": "recover_well", "label": "✓ Recover Well"},
            {"value": "takes_time", "label": "🕐 Takes Time"},
            {"value": "very_hard", "label": "😫 Very Hard"},
            {"value": "stay_drained", "label": "🔋 Stay Drained"}
        ]
    },
    {
        "id": 11,
        "text": "Do you have strong support (friends, family, mentors)?",
        "options": [
            {"value": "great_support", "label": "🙏 Great Support"},
            {"value": "good_support", "label": "✓ Good Support"},
            {"value": "some_support", "label": "~ Some Support"},
            {"value": "limited_support", "label": "😟 Limited Support"},
            {"value": "no_support", "label": "😔 No Support"}
        ]
    },
    {
        "id": 12,
        "text": "Do your results ever surprise you (positively or negatively)?",
        "options": [
            {"value": "pleasant_surprises", "label": "😊 Pleasant Surprises"},
            {"value": "often_surprised", "label": "😲 Often Surprised"},
            {"value": "sometimes", "label": "~ Sometimes"},
            {"value": "rarely", "label": "😐 Rarely"},
            {"value": "never", "label": "😐 Never"}
        ]
    },
    {
        "id": 13,
        "text": "How clear is your vision for what you want to achieve?",
        "options": [
            {"value": "crystal_clear", "label": "🎯 Crystal Clear"},
            {"value": "pretty_clear", "label": "✓ Pretty Clear"},
            {"value": "somewhat_clear", "label": "~ Somewhat Clear"},
            {"value": "unclear", "label": "❓ Unclear"},
            {"value": "lost", "label": "😵 Completely Lost"}
        ]
    },
    {
        "id": 14,
        "text": "How do you feel about the effort you're putting in?",
        "options": [
            {"value": "very_satisfied", "label": "😄 Very Satisfied"},
            {"value": "satisfied", "label": "✓ Satisfied"},
            {"value": "neutral", "label": "~ Neutral"},
            {"value": "unsatisfied", "label": "😔 Unsatisfied"},
            {"value": "wasted_effort", "label": "😞 Wasted Effort"}
        ]
    },
    {
        "id": 15,
        "text": "What's your overall mood right now?",
        "options": [
            {"value": "excellent", "label": "🌟 Excellent"},
            {"value": "good", "label": "😊 Good"},
            {"value": "okay", "label": "😐 Okay"},
            {"value": "poor", "label": "😔 Poor"},
            {"value": "terrible", "label": "😞 Terrible"}
        ]
    }
]

# ==================== PHASE 2 QUESTIONNAIRE (Follow-up Assessment) ====================
# Research: Measuring intervention effectiveness, habit formation tracking, progress monitoring
QUIZ_QUESTIONS_PHASE2 = [
    {
        "id": 1,
        "text": "Have you attempted any of the suggested strategies or techniques since the last check-in?",
        "options": [
            {"value": "tried_all", "label": "✅ Tried Most of Them"},
            {"value": "tried_some", "label": "💪 Tried Some Strategies"},
            {"value": "tried_one", "label": "👍 Tried One Strategy"},
            {"value": "not_yet", "label": "🕐 Not Yet, But Planning"},
            {"value": "no_attempt", "label": "❌ Haven't Tried"}
        ]
    },
    {
        "id": 2,
        "text": "How helpful were the techniques you tried?",
        "options": [
            {"value": "very_helpful", "label": "⭐ Very Helpful"},
            {"value": "somewhat_helpful", "label": "✓ Somewhat Helpful"},
            {"value": "neutral", "label": "~ Neutral"},
            {"value": "not_helpful", "label": "😟 Not Helpful"},
            {"value": "didnt_try", "label": "⏭️ Haven't Tried Yet"}
        ]
    },
    {
        "id": 3,
        "text": "How has your confidence changed since the initial assessment?",
        "options": [
            {"value": "much_improved", "label": "📈 Much Improved"},
            {"value": "improved", "label": "✓ Improved"},
            {"value": "same", "label": "~ About the Same"},
            {"value": "decreased", "label": "📉 Decreased"},
            {"value": "much_worse", "label": "⬇️ Much Worse"}
        ]
    },
    {
        "id": 4,
        "text": "How is your energy and motivation now compared to before?",
        "options": [
            {"value": "highly_energized", "label": "⚡ Much Higher"},
            {"value": "somewhat_better", "label": "✓ Somewhat Better"},
            {"value": "unchanged", "label": "~ Unchanged"},
            {"value": "decreased", "label": "😴 Lower"},
            {"value": "very_low", "label": "🔋 Much Lower"}
        ]
    },
    {
        "id": 5,
        "text": "Are you able to understand your study material better now?",
        "options": [
            {"value": "much_better", "label": "💡 Much Better"},
            {"value": "somewhat_better", "label": "✓ Somewhat Better"},
            {"value": "no_change", "label": "~ No Change"},
            {"value": "more_confused", "label": "🤔 More Confused"},
            {"value": "very_lost", "label": "😵 More Lost"}
        ]
    },
    {
        "id": 6,
        "text": "What's your current mood compared to your initial assessment?",
        "options": [
            {"value": "much_better", "label": "😄 Much Better"},
            {"value": "better", "label": "😊 Better"},
            {"value": "same", "label": "😐 Same"},
            {"value": "worse", "label": "😔 Worse"},
            {"value": "much_worse", "label": "😞 Much Worse"}
        ]
    },
    {
        "id": 7,
        "text": "How manageable do obstacles feel now?",
        "options": [
            {"value": "very_manageable", "label": "🚀 Very Manageable"},
            {"value": "manageable", "label": "💪 Manageable"},
            {"value": "somewhat_hard", "label": "⚡ Somewhat Hard"},
            {"value": "very_hard", "label": "😫 Very Hard"},
            {"value": "overwhelming", "label": "😰 Overwhelming"}
        ]
    },
    {
        "id": 8,
        "text": "Have you experienced any small wins or successes since the initial assessment?",
        "options": [
            {"value": "multiple_wins", "label": "🏆 Multiple Wins"},
            {"value": "couple_wins", "label": "✓ A Couple Wins"},
            {"value": "one_small_win", "label": "👍 One Small Win"},
            {"value": "not_yet", "label": "🕐 Not Yet"},
            {"value": "no_progress", "label": "📉 No Progress"}
        ]
    },
    {
        "id": 9,
        "text": "How often are you using the techniques from our recommendations?",
        "options": [
            {"value": "daily", "label": "📅 Daily"},
            {"value": "several_times", "label": "✓ Several Times a Week"},
            {"value": "once_a_week", "label": "~ Once a Week"},
            {"value": "rarely", "label": "rarely"},
            {"value": "never", "label": "❌ Never"}
        ]
    },
    {
        "id": 10,
        "text": "Do you feel more in control of your learning journey?",
        "options": [
            {"value": "much_more_control", "label": "🎯 Much More Control"},
            {"value": "more_control", "label": "✓ More Control"},
            {"value": "same", "label": "~ Same as Before"},
            {"value": "less_control", "label": "😟 Less Control"},
            {"value": "very_lost", "label": "😵 Very Lost"}
        ]
    },
    {
        "id": 11,
        "text": "What's your anxiety level now compared to before?",
        "options": [
            {"value": "much_lower", "label": "😊 Much Lower"},
            {"value": "lower", "label": "✓ Lower"},
            {"value": "same", "label": "~ Same"},
            {"value": "higher", "label": "😟 Higher"},
            {"value": "much_higher", "label": "😰 Much Higher"}
        ]
    },
    {
        "id": 12,
        "text": "Are you more interested in your subject of study now?",
        "options": [
            {"value": "much_more", "label": "❤️ Much More Interested"},
            {"value": "somewhat_more", "label": "✓ Somewhat More"},
            {"value": "same", "label": "~ Same Level"},
            {"value": "less", "label": "😐 Less Interested"},
            {"value": "much_less", "label": "😤 Much Less"}
        ]
    },
    {
        "id": 13,
        "text": "How ready do you feel to face the next challenge?",
        "options": [
            {"value": "very_ready", "label": "🚀 Very Ready"},
            {"value": "ready", "label": "✓ Ready"},
            {"value": "somewhat_ready", "label": "⚡ Somewhat Ready"},
            {"value": "hesitant", "label": "😟 Hesitant"},
            {"value": "not_ready", "label": "😰 Not Ready"}
        ]
    },
    {
        "id": 14,
        "text": "What's your sleep and recovery quality like?",
        "options": [
            {"value": "excellent", "label": "😴 Excellent"},
            {"value": "good", "label": "✓ Good"},
            {"value": "okay", "label": "~ Okay"},
            {"value": "poor", "label": "😫 Poor"},
            {"value": "very_poor", "label": "🔋 Very Poor"}
        ]
    },
    {
        "id": 15,
        "text": "Would you like to continue with more advanced strategies?",
        "options": [
            {"value": "definitely_yes", "label": "✅ Definitely Yes"},
            {"value": "yes", "label": "👍 Yes"},
            {"value": "maybe", "label": "~ Maybe"},
            {"value": "take_break", "label": "🕐 Take a Break"},
            {"value": "no", "label": "❌ No"}
        ]
    }
]

# ==================== AUTHENTICATION ROUTES ====================

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        try:
            data = request.json
            email = data.get('email')
            username = data.get('username')
            password = data.get('password')
            
            if not email or not username or not password:
                return jsonify({"success": False, "message": "All fields required!"})
            
            conn = sqlite3.connect(DATABASE_PATH)
            c = conn.cursor()
            
            hashed_password = generate_password_hash(password)
            c.execute('INSERT INTO users (email, username, password) VALUES (?, ?, ?)',
                     (email, username, hashed_password))
            user_id = c.lastrowid
            conn.commit()
            conn.close()
            
            # Auto-login after registration
            session['user_id'] = user_id
            session['username'] = username
            
            return jsonify({"success": True, "message": "Registration successful!", "redirect": "/check-phase"})
        except sqlite3.IntegrityError as e:
            return jsonify({"success": False, "message": "Email already exists!"})
        except Exception as e:
            print(f"Registration error: {str(e)}")
            return jsonify({"success": False, "message": f"Error: {str(e)}"})
    
    return render_template('login.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        try:
            data = request.json
            email = data.get('email')
            password = data.get('password')
            
            if not email or not password:
                return jsonify({"success": False, "message": "Email and password required!"})
            
            conn = sqlite3.connect(DATABASE_PATH)
            c = conn.cursor()
            c.execute('SELECT id, username, password FROM users WHERE email = ?', (email,))
            user = c.fetchone()
            conn.close()
            
            if user and check_password_hash(user[2], password):
                session['user_id'] = user[0]
                session['username'] = user[1]
                return jsonify({"success": True, "message": "Login successful!", "redirect": "/check-phase"})
            else:
                return jsonify({"success": False, "message": "Invalid email or password!"})
        except Exception as e:
            print(f"Login error: {str(e)}")
            return jsonify({"success": False, "message": f"Error: {str(e)}"})
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

# ==================== QUIZ ROUTES ====================

@app.route('/quiz')
def quiz():
    """Show Phase 1 initial quiz"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Always show Phase 1 quiz - don't auto-redirect
    return render_template('questionnaire.html')

@app.route('/get-question/<int:question_id>')
def get_question(question_id):
    if 'user_id' not in session:
        return jsonify({"error": "Not logged in"}), 401
    
    if 1 <= question_id <= len(QUIZ_QUESTIONS):
        q = QUIZ_QUESTIONS[question_id - 1]
        return jsonify({
            "id": q['id'],
            "text": q['text'],
            "options": q.get('options', []),
            "progress": f"{question_id}/{len(QUIZ_QUESTIONS)}"
        })
    return jsonify({"error": "Question not found"}), 404

@app.route('/submit-answer', methods=['POST'])
def submit_answer():
    if 'user_id' not in session:
        return jsonify({"error": "Not logged in"}), 401
    
    data = request.json
    question_id = data.get('question_id')
    selected_option = data.get('selected_option', '')
    custom_text = data.get('custom_text', '')
    
    # Combine selected option and custom text for analysis
    combined_response = f"{selected_option}. {custom_text}".strip()
    
    if not combined_response:
        return jsonify({"error": "Please select an option or write something"}), 400
    
    # Analyze combined response with GoEmotions
    emotion_result = classifier(combined_response)
    if isinstance(emotion_result[0], list):
        emotion_result = emotion_result[0]
    
    # Get top emotion
    top_emotion = emotion_result[0]['label'].lower() if emotion_result else 'neutral'
    top_score = emotion_result[0]['score'] if emotion_result else 0
    
    # Store in database
    conn = sqlite3.connect(DATABASE_PATH)
    c = conn.cursor()
    c.execute('INSERT INTO quiz_responses (user_id, question_id, response, emotion_detected, score) VALUES (?, ?, ?, ?, ?)',
             (session['user_id'], question_id, combined_response, top_emotion, top_score))
    conn.commit()
    conn.close()
    
    return jsonify({"success": True, "emotion": top_emotion, "score": top_score})

@app.route('/complete-quiz')
def complete_quiz():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = sqlite3.connect(DATABASE_PATH)
    c = conn.cursor()
    
    # Get the current active session
    c.execute('''SELECT id FROM sessions WHERE user_id = ? AND status = 'active' 
                 ORDER BY created_at DESC LIMIT 1''', (user_id,))
    active_session = c.fetchone()
    session_id = active_session[0] if active_session else None
    
    if not session_id:
        # Create a new session if needed
        c.execute('''INSERT INTO sessions (user_id, session_name, status) 
                     VALUES (?, ?, 'active')''', (user_id, f"Session {datetime.now().strftime('%Y-%m-%d %H:%M')}"))
        session_id = c.lastrowid
    
    # Get all responses for this user's latest quiz
    c.execute('''SELECT response FROM quiz_responses 
                 WHERE user_id = ? ORDER BY id DESC LIMIT 15''', (user_id,))
    
    responses = c.fetchall()
    
    # Combine all responses into one text for final analysis
    combined_text = ' '.join([r[0] for r in responses]) if responses else "neutral feeling"
    
    # Analyze combined text with GoEmotions to get final mood profile
    overall_emotions = classifier(combined_text)
    
    if isinstance(overall_emotions[0], list):
        overall_emotions = overall_emotions[0]
    
    # Filter by threshold
    threshold = 0.1
    filtered_emotions = [e for e in overall_emotions if e['score'] >= threshold]
    filtered_emotions.sort(key=lambda x: x['score'], reverse=True)
    
    primary_emotion = filtered_emotions[0]['label'].lower() if filtered_emotions else 'neutral'
    
    # Create quiz attempt for Phase 1
    c.execute('''INSERT INTO quiz_attempts (session_id, user_id, attempt_number, primary_emotion, emotions_json) 
                 VALUES (?, ?, 1, ?, ?)''',
             (session_id, user_id, primary_emotion, str(filtered_emotions)))
    
    conn.commit()
    conn.close()
    
    return render_template('results.html', emotions=filtered_emotions, username=session.get('username'))

# ==================== EXISTING EMOTION PREDICTION ROUTE ====================
# Based on Barbara Fredrickson's Broaden-and-Build Theory (2001)

def handle_admiration(user_name):
    """Strategy: Model-Based Learning | Study Plan: Deliberate Imitation"""
    return {
        "emotion": "Admiration",
        "strategy": "Model-Based Learning: Using an 'Expert Example' to guide your own growth.",
        "technique": "Deliberate Imitation: Breaking down a 'Master's' work and trying to replicate their logic.",
        "technique_explanation": "When you feel admiration, your brain is identifying mastery patterns. Instead of passively admiring, actively break down the work: What decisions did they make? What constraints shaped those choices? Why this approach instead of another?",
        "simple_explanation": "Look at someone really good at this. Figure out HOW they did it step-by-step, then try to do it yourself the same way.",
        "why_it_works": "Admiration triggers mirror neuron activation (Rizzolatti). By deliberately imitating the structure and logic (not just copying), you move these patterns from observation into embodied knowledge through Deliberate Practice.",
        "generic_task": "Find a high-quality example of your topic (an essay, a solved problem, a project, or a speech). Analyze the steps taken by the expert. Then try to recreate ONE part from scratch without looking.",
        "research_goal": "Trigger mirror neurons by observing expert actions, and use Deliberate Practice to move the skill into long-term memory.",
        "message": f"{user_name}, that admiration you feel is your brain recognizing mastery. Don't just observe—deconstruct it. Break it into steps. Then rebuild it yourself. That's how mastery transfers.",
        "motivational_line": "\"The masters didn't start as masters. They studied their masters. You're following the same path.\"",
        "task": "Find someone or something you admire in your learning area. Spend 20 minutes analyzing HOW they did it. Then recreate one part from scratch.",
        "reference": "Mirror Neuron Research by Rizzolatti | Deliberate Practice by Ericsson | Cognitive Load Theory",
        "tip": "When studying a master's work, ask: 'What constraint made them choose THIS?' The answer reveals their thinking pattern."
    }

def handle_amusement(user_name):
    """Strategy: Playful Exploration | Study Plan: Curiosity-Driven Learning"""
    return {
        "emotion": "Amusement",
        "strategy": "Playful Exploration: Treating the subject like a toy or a game to remove the fear of making mistakes.",
        "technique": "Curiosity-Driven Learning: Following 'What if?' questions without worrying about the final grade.",
        "technique_explanation": "When you're amused, your brain is in exploration mode—flexible, creative, and unguarded. Instead of studying for mastery, play with the concepts. Break them. Remix them. See what happens. This playfulness unlocks creative insights.",
        "simple_explanation": "Stop studying seriously. Play with the idea instead. Break it, remix it, experiment. See what happens. That's how you discover new things.",
        "why_it_works": "Amusement activates Flow state (Csikszentmihalyi) and Discovery Learning pathways. When you play, you remove performance anxiety. Your brain makes unexpected connections. You learn patterns through exploration rather than instruction.",
        "generic_task": "Take a concept and 'remix' it. Try to explain it using only emoji, or write the most 'intentionally wrong' summary you can imagine to see where the logic breaks.",
        "research_goal": "Achieve Flow (Csikszentmihalyi) by balancing a fun challenge with your skill level. Use Discovery Learning to find hidden patterns.",
        "message": f"{user_name}, you're in discovery mode right now. Your brain is making weird, creative connections. Follow that! Explore sideways, upside-down, inside-out. Your best insights come from playful tangents.",
        "motivational_line": "\"The best learning happens when you're not trying to learn—it happens when you're playing. Let curiosity be your compass.\"",
        "task": "Pick something that seems fun to you. Remix it, break it, rebuild it differently. Write the WORST solution you can imagine. Laugh at it. That's how you learn.",
        "reference": "Flow Theory by Csikszentmihalyi | Discovery Learning Research | Creative Networks in Neuroscience",
        "tip": "Follow the fun. If you're bored, you're doing it wrong. Play like a child—try things that make no sense. Some of your best breakthroughs will come from playful accidents."
    }

def handle_approval(user_name):
    """Strategy: Validation-Driven Application | Technique: Transfer to Novel Contexts"""
    return {
        "emotion": "Approval",
        "strategy": "Validation-Driven Application: Confirming your knowledge by using it in the real world.",
        "technique": "Transfer to Novel Contexts: Moving a 'rule' or 'fact' from the textbook into a new, unrelated situation.",
        "technique_explanation": "Approval validates that you understand something in ONE context. But true mastery means you own the PRINCIPLE - not just the application. By transferring the core concept to a completely different domain, you prove you've extracted the universal rule, not just memorized a solution.",
        "simple_explanation": "You understand this in one place. Now prove you truly get it by using the same idea in a completely different situation. That's real mastery.",
        "why_it_works": "Transfer learning activates your prefrontal cortex's pattern-recognition system. When you apply a principle to novel contexts, you're forcing your brain to extract abstract relationships rather than surface features. This moves knowledge from 'Procedural Expertise' (knowing HOW) to 'Conceptual Fluency' (knowing WHY and WHERE). Research shows transfer is the strongest indicator of genuine understanding.",
        "generic_task": "Take the 'Main Rule' of what you learned and apply it to a completely different subject. For example: if you learned about 'Balance' in design/art, how does it apply to 'Balance' in chemistry/physics/relationships? Create ONE concrete example.",
        "research_goal": "Achieve Deep Transfer: moving knowledge from 'Short-term Memory' (passing a test) to 'Functional Wisdom' (solving problems in new contexts) by solving different problems using the same principle.",
        "message": f"{user_name}, your approval just came through - beautiful confirmation that you understand something well. Now comes the test of REAL mastery: can you take that principle and apply it to a completely different situation? That's where true learning lives.",
        "motivational_line": "\"Approval from others is validation of technique. True mastery is when you solve what no one taught you. Transfer your principle to a new domain.\"",
        "task": "Pick another domain (different subject/skill/field) and find ONE place where the same principle applies. Write it down and explain the connection.",
        "reference": "Transfer Learning Research (Haskell) | Deep Learning by Design (Wiggins & McTighe) | Mastery through Abstract Pattern Extraction",
        "tip": "Don't copy the solution - extract the RULE. Ask: 'What's the deeper principle at work here?' Then ask: 'Where else in life does this same principle show up?' That question is the key to transfer."
    }

def handle_excitement(user_name):
    """Strategy: Peak Energy Deployment | Technique: ZPD Attack"""
    return {
        "emotion": "Excitement",
        "strategy": "Peak Energy Deployment: Using maximum mental fuel to attack the most difficult parts of the syllabus.",
        "technique": "ZPD Attack (Zone of Proximal Development): Working on tasks that are just beyond your current reach but possible with intense focus.",
        "technique_explanation": "Excitement creates a 2-3 hour window of peak neuroplasticity - your brain is primed for maximum learning. ZPD Attack means targeting problems that are just scary enough to require 100% focus but not so hard that they're impossible. This is the 'Goldilocks zone' where neurological breakthroughs happen fastest.",
        "simple_explanation": "You have peak brain power right now (2-3 hours only). Use it to tackle something hard that scares you a little - not impossible, but definitely tough. This is when your brain grows fastest.",
        "why_it_works": "Arousal + Optimal Challenge = Peak Performance (Yerkes-Dodson Law). Excitement triggers dopamine release and elevated glutamate (neuroplasticity neurotransmitter). Working at ZPD (just beyond current ability) forces your brain to build new neural connections 10x faster than routine tasks. This window is TIME-LIMITED - your excited state won't last.",
        "generic_task": "Pick the 'Monster Topic'—the one you usually avoid because it is too hard. Set a 60-minute timer and try to combine two difficult ideas into one solution.",
        "research_goal": "Utilize Arousal to reach the 'Optimal Performance Zone.' Use the ZPD to force a sudden leap in understanding by attacking something that requires your FULL brain capacity.",
        "message": f"{user_name}, you're in peak neuroplasticity mode right now. This energy window lasts only 2-3 hours. Don't waste it on tutorials - attack the 'Monster Topic' you've been avoiding. Combine two hard ideas. This is where exponential growth happens.",
        "motivational_line": "\"This sensation is your brain saying 'I'm READY for a breakthrough.' Hunt the hardest problem NOW. This energy is your competitive advantage - it won't last long.\"",
        "task": "Choose one concept that scares you slightly. Combine it with another hard concept you know. Work for 60 minutes without stopping. Push until something clicks.",
        "reference": "Zone of Proximal Development by Vygotsky | Yerkes-Dodson Law (Arousal & Performance) | Neuroplasticity Research by Norman Doidge",
        "tip": "Time is your constraint. 2-3 hours of peak state is all you get. Close everything else. No distractions. One monster problem. Go. The harder it is, the better - that's where your brain grows fastest right now."
    }

def handle_gratitude(user_name):
    """Strategy: Reflection & Teaching | Technique: Feynman Technique"""
    return {
        "emotion": "Gratitude",
        "strategy": "Reflection & Teaching: Strengthening your own memory by simplifying ideas for others.",
        "technique": "The Feynman Technique: Explaining a complex topic in the simplest possible language (as if to a child).",
        "technique_explanation": "The Feynman Technique forces you to extract CORE concepts by explaining them simply. Complex jargon hides gaps in understanding. When you can teach it to someone with zero background, you've achieved genuine mastery—not superficial familiarity.",
        "simple_explanation": "Explain this to someone who knows nothing about it. If you can't explain it simply, you don't really understand it yet. Teaching is the best way to learn.",
        "why_it_works": "Gratitude activates your semantic memory (connecting concepts) and increases cognitive flexibility. Teaching forces elaboration and retrieval practice—the two strongest learning mechanisms. Bloom's Taxonomy shows teaching/creating is the highest level of understanding. Research: You remember 90% of what you teach versus 5% of what you read.",
        "generic_task": "Write a 'Beginner's Guide' for your current topic. If you can't explain it simply, you don't understand it deeply yet. Try to mentor a friend or write a 3-sentence summary that a 10-year-old could understand.",
        "research_goal": "Reach the highest level of Bloom's Taxonomy (Creating/Evaluating). Use the 90% Rule: You remember 90% of what you teach others. Transform surface-level knowledge into permanent, transferable mastery.",
        "message": f"{user_name}, gratitude signals that you're ready to teach. You've learned something. Now simplify it. Explain it to someone confused. Watch your own understanding deepen 10x. Teaching is the ultimate learning hack.",
        "motivational_line": "\"Mastery isn't proven by how much you can say. It's proven by how simply you can explain it. Teach it like they're 10 years old. That's real understanding.\"",
        "task": "Pick ONE concept you just learned. Explain it to a friend (or write it down) WITHOUT using jargon. Use metaphors, stories, analogies. If you can't explain it clearly, you found your next study target.",
        "reference": "Feynman Technique by Richard Feynman | Bloom's Taxonomy (Teaching = Highest Level) | Learning by Teaching Research (90% Retention) | Elaboration Theory by Charles Reigeluth",
        "tip": "The '10-year-old test' is your truth detector. If a 10-year-old wouldn't understand your explanation, you're hiding gaps in understanding behind jargon. Simplify. That simplicity IS mastery."
    }

def handle_joy(user_name):
    """Strategy: Creative Synthesis | Technique: Mind Mapping"""
    return {
        "emotion": "Joy",
        "strategy": "Creative Synthesis: Combining separate pieces of information into one big, beautiful 'Whole.'",
        "technique": "Mind Mapping: Using visual branches, colors, and keywords to mirror how the brain naturally thinks.",
        "technique_explanation": "Joy unlocks divergent thinking—your brain's ability to see connections across domains. Mind Mapping harnesses this by externalizing your thoughts visually. Branches represent associations; colors encode meaning. This mirrors your brain's natural associative structure, making learning stick faster and more beautifully.",
        "simple_explanation": "Draw a map with your idea in the center. Add branches for related ideas. Use colors. Find connections. This is how your brain naturally thinks - visually and connected.",
        "why_it_works": "Joy activates the right hemisphere and prefrontal cortex, triggering 'radiant thinking' (Buzan's term). Positive affect increases divergent thinking by 40-50% (Fredrickson's Broaden-and-Build Theory). Visual organization leverages spatial memory. Colors enhance recall by 80% versus black-and-white. You're not just learning—you're choreographing ideas into patterns your brain loves.",
        "generic_task": "Put your 'Core Concept' in the center of a page. Draw branches for related ideas. Use different colors for different themes. Find a creative analogy (e.g., 'This topic is like a tree because...' or 'It's like jazz because...'). Make it weird, colorful, and beautiful.",
        "research_goal": "Trigger Radiant Thinking (Tony Buzan). Use the 'Positive Affect' of joy to increase divergent thinking and creative problem-solving. Transform linear knowledge into a rich, interconnected mental model that's memorable AND beautiful.",
        "message": f"{user_name}, your brain is in peak creative mode right now. This is when divergent thinking happens—when you see connections others miss. Build something visual. Make it colorful. Connect dots in weird ways. Your joy IS your creative superpower.",
        "motivational_line": "\"Creativity isn't organized from the outside. It's expressed by the brain's natural associations. Use colors, branches, metaphors. Make it beautiful. Beauty IS learning sticking.\"",
        "task": "Create ONE mind map. Put your topic in the center. Branch out to related ideas using colors. Find 3 creative analogies. Share it or photograph it. Let the visual process do the work.",
        "reference": "Mind Mapping by Tony Buzan | Radiant Thinking Research | Broaden-and-Build Theory by Barbara Fredrickson | Color & Memory Research | Divergent Thinking & Creativity Studies",
        "tip": "The weirder and more colorful, the better. Your brain LOVES associations and colors. Don't organize logically—organize creatively. Connections matter more than hierarchy. Make it beautiful. That beauty encodes learning into long-term memory."
    }

def handle_love(user_name):
    """Strategy: Deep Mastery | Technique: Self-Directed Learning"""
    return {
        "emotion": "Love",
        "strategy": "Deep Mastery: Moving from being a 'student' to being an 'explorer' who seeks the truth.",
        "technique": "Self-Directed Learning: Choosing your own path, setting your own rules, and following your curiosity.",
        "technique_explanation": "Love transforms learning from obligation into obsession. Self-directed learning means YOU choose what fascinates you, YOU set the pace, YOU decide the depth. This intrinsic motivation isn't just pleasant—it's neurologically different. Your brain releases dopamine continuously, making learning feel effortless rather than effortful.",
        "simple_explanation": "Follow what you love about this topic. Go 3 levels deeper on the parts that fascinate you. When you love something, learning happens on its own - no forcing needed.",
        "why_it_works": "Love activates intrinsic motivation (Deci's Self-Determination Theory)—the most powerful learning fuel. Passion triggers continuous dopamine release (reward system), making complex learning feel engaging instead of draining. Andragogy (Knowles) shows adults learn best when self-governing. Experts aren't created through textbooks—they're created through obsession over time.",
        "generic_task": "Go '3 levels deeper.' If you like a fact, ask 'But why?' and then 'How does that work?' for that answer too. Create a small personal project or 'Case Study' on a real-world example you love—something you can build, investigate, or explore.",
        "research_goal": "Trigger the Inherent Satisfaction found in Intrinsic Motivation (Edward Deci). Use Andragogy (Malcolm Knowles) to make learning self-governed and relevant. Transform from consumer-of-knowledge to creator-of-knowledge.",
        "message": f"{user_name}, what you're feeling right now? That's not just happiness—that's your future expertise being born. Love is the rarest fuel. Follow it obsessively. Expert knowledge is built on passion, not obligation.",
        "motivational_line": "\"People don't become masters of things they tolerate. They become masters of things they love. You're in that space now. Let it consume you. The best experts couldn't STOP loving their field.\"",
        "task": "Choose ONE thing you love about this topic. Go 3 levels deeper: ask 'why?' Build a small personal project exploring something in real-world context. This is where mastery begins.",
        "reference": "Self-Directed Learning by Malcolm Knowles | Self-Determination Theory by Edward Deci | Intrinsic Motivation Research | Andragogy (Adult Learning Theory) | Dopamine & Passion Research",
        "tip": "Block out time. No distractions. This is your golden zone where flow happens and expertise compounds exponentially. Let curiosity be your compass. The best experts followed their passion, not a curriculum."
    }

def handle_optimism(user_name):
    """Strategy: Planning Mode | Technique: SMART Goals"""
    return {
        "emotion": "Optimism",
        "strategy": "Planning Mode: Turning a positive feeling into a structured, executable map.",
        "technique": "SMART Goals: Setting objectives that are Specific, Measurable, Achievable, Relevant, and Time-bound.",
        "technique_explanation": "Optimism activates your vision center—you can see success clearly. SMART Goals channel this clarity into a concrete walkway from 'vision' to 'reality.' Specificity turns hope into action by removing ambiguity about what comes next.",
        "simple_explanation": "You can see success right now. Write down 5 specific goals with dates. Break them into 2-week steps. Turn your hope into a clear plan you can actually follow.",
        "why_it_works": "Optimism activates prefrontal cortex + dopamine (reward anticipation). This state uniquely combines vision (seeing the goal clearly) with emotional fuel (belief it's possible). Goal Setting Theory (Locke & Latham): Clear, specific goals increase success by 42% and persistence by 75%. Vision Activation during optimism primes your brain's 'goal-pursuit system.'",
        "generic_task": "Create your 'Success Roadmap.' List 5 specific milestones you will reach (be exact—'Learn XYZ by Date' not 'get better'). Break your main goal into 2-week 'sprints' to keep momentum high. Make it measurable and time-bound.",
        "research_goal": "Trigger Vision Activation in the brain. Use Goal Setting Theory to increase persistence and effort through clear targets. Transform optimism from temporary emotion into lasting momentum through structured planning.",
        "message": f"{user_name}, optimism is your vision coming alive. You can see the path forward clearly. This is THE moment to plan. Write down 5 specific milestones. Make them measurable. Optimism + structure = guaranteed success.",
        "motivational_line": "\"Optimism + Planning = Unstoppable. Dream big, but PLAN bigger. Structure transforms hope into reality. You're in the best mental state to plan—do it NOW while clarity is high.\"",
        "task": "Create ONE 'Success Roadmap': 5 specific, measurable milestones over next 3 months. Break into 2-week sprints. Write it down. Share with someone. Lock in accountability.",
        "reference": "Goal Setting Theory by Locke & Latham | Vision Activation Research | SMART Goals Framework | Persistence & Motivation Studies",
        "tip": "While optimism is HIGH, commit to your plan. Write it publicly. Tell someone. Accountability is the bridge between hope and reality. Future you will reference this plan when doubt creeps in."
    }

def handle_pride(user_name):
    """Strategy: Challenge Scaling | Technique: Stretch Goals"""
    return {
        "emotion": "Pride",
        "strategy": "Challenge Scaling: Intentionally increasing the difficulty of a task to match your high confidence.",
        "technique": "Stretch Goals: Setting targets that require you to 'stretch' your current skills to the absolute limit.",
        "technique_explanation": "Pride signals competence—you've proven something. Stretch Goals channel this confidence into growth by intentionally targeting the edge of your abilities. This is NOT about staying comfortable. It's about translating earned confidence into the next challenge.",
        "simple_explanation": "You've earned this success. Don't stay comfortable. Use your confidence to tackle something harder than you've ever tried. Growth lives at the edge of what you can do.",
        "why_it_works": "Pride triggers confidence + dopamine release. Growth happens at the edge of current ability (ZPD—Vygotsky). A stretched goal feels slightly scary but definitely achievable (optimal arousal). Growth Mindset (Dweck) shows that valuing effort + challenge develops intelligence faster than coasting in comfort zones. Pride + purposeful struggle = exponential growth.",
        "generic_task": "Don't settle for the basic answer. Attempt the 'Advanced' or 'Honor' level problems. Try to solve the same problem using a more complex method or combine two difficult concepts into one. Choose something that makes you slightly nervous—that's the edge.",
        "research_goal": "Reinforce a Growth Mindset (Dweck) by valuing the struggle of a hard task. Use ZPD to move from 'Competence' (what you've proven) to 'Mastery' (what you're becoming). Transform pride from a resting point into a launching pad.",
        "message": f"{user_name}, pride means you've earned this—you're READY for harder challenges. Don't stay comfortable. Your past success was practice for what comes next. Use this confidence as fuel for the stretch. Attack the 'Advanced' level.",
        "motivational_line": "\"Pride without growth is stagnation. Take earned confidence and channel it into bigger challenges. Growth lives just beyond your comfort zone. You've proven you can reach the edge—now go PAST it.\"",
        "task": "Find ONE problem that scares you slightly. Solve it using the most complex method you can attempt. Or combine two hard concepts. Work at the edge where struggle is real but success is possible.",
        "reference": "Zone of Proximal Development by Vygotsky | Growth Mindset by Carol Dweck | Stretch Goals & Challenge Research | Optimal Arousal in Learning",
        "tip": "The best feeling? When you're struggling at something you couldn't even attempt last month. That's pride being channeled correctly. Don't let pride become a ceiling—make it a launch pad to your next level."
    }

def handle_relief(user_name):
    """Strategy: Recovery & Consolidation | Technique: Spaced Repetition"""
    return {
        "emotion": "Relief",
        "strategy": "Recovery & Consolidation: Turning 'Temporary Relief' into 'Permanent Memory' while the brain is relaxed.",
        "technique": "Spaced Repetition: Reviewing the same information at increasing intervals to fight the 'Forgetting Curve.'",
        "technique_explanation": "Relief drops stress levels, allowing your prefrontal cortex to consolidate memories properly. Spaced Repetition leverages your brain's natural spacing effect: reviewing right before forgetting happens (1 day, 3 days, 1 week, 2 weeks, 1 month) creates exponentially stronger long-term memory than massed practice.",
        "simple_explanation": "Organize your notes now while you're calm. Review key points in 3 days, then 1 week, then 2 weeks. This spacing locks learning into your brain permanently - much better than one big study session.",
        "why_it_works": "Relief indicates stress release—your amygdala quiets down, allowing consolidation. Ebbinghaus's Forgetting Curve shows memory decays exponentially unless reinforced. Spacing Effect research: reviewing at optimal intervals increases retention to 80%+ versus 5% from single review. Relief is the IDEAL time to consolidate because your brain isn't in fight-or-flight mode.",
        "generic_task": "Organize your messy notes into a clean summary. Look at ONE mistake you made earlier and write why it happened—extract the learning. Set a reminder to look at this again in 3 days. Then 1 week. Then 2 weeks.",
        "research_goal": "Combat the Forgetting Curve (Ebbinghaus). Use Spacing Effect to move data from working memory to long-term storage. Transform temporary relief into permanent mastery through strategic review.",
        "message": f"{user_name}, relief is your mind settling—and this calm state is PERFECT for consolidation. Your brain can actually cement what you've learned now. Organize your knowledge. Review intelligently. Lock it into permanent memory.",
        "motivational_line": "\"Relief isn't the end—it's the beginning of permanence. Use this calm to consolidate learning forever. The struggle was the learning. Now cement it through review.\"",
        "task": "Organize notes into clean summary. Find ONE mistake and write why it happened. Schedule review: 3 days, 1 week, 2 weeks, 1 month. Use spaced repetition app or manual reminders.",
        "reference": "Ebbinghaus Forgetting Curve | Spacing Effect in Memory Research | Consolidation & Sleep Research | Hermann Ebbinghaus's Law of Repetition",
        "tip": "Don't just re-read passively. Test yourself. Active recall (trying to remember) is 50% better than passive review. Schedule repeats at: 1 day, 3 days, 1 week, 2 weeks, 1 month. That's when your brain needs the reinforcement."
    }


# ==================== NEGATIVE EMOTIONS ====================
# Based on Pekrun's Control-Value Theory
# Core Rules: Break tasks into small steps, Reconnect with purpose, Use short bursts (10-15 min)

def handle_anger(user_name):
    """Strategy: Energy Channeling | Technique: Directed Intensity"""
    return {
        "emotion": "Anger",
        "strategy": "Energy Channeling: Converting the 'heat' of frustration into 'power' for problem-solving.",
        "technique": "Directed Intensity: Shifting the focus from yourself ('I am bad at this') to the obstacle ('This problem is a challenge I will beat').",
        "technique_explanation": "Anger mobilizes massive energy + focus. Most people waste it spiraling internally ('I'm stupid') or venting. Directed Intensity redirects that fuel at the EXTERNAL obstacle. This shifts ownership from self-blame to problem-solving—a neurologically transformative move.",
        "simple_explanation": "You're angry because you care. Don't blame yourself or vent. Instead, attack the PROBLEM with all that energy. Pick exactly what made you angry and beat it.",
        "why_it_works": "Pekrun's Control-Value Theory: Anger arises when you CARE (high value) but feel BLOCKED (low control). Your nervous system mobilizes for action—adrenaline, norepinephrine, heightened focus. The key: REDIRECT this energy from emotional reactivity to task focus. Channeled anger = 40% faster problem-solving + persistence (research shows angry people persist longer when focused on obstacles vs. threat).",
        "generic_task": "Physical Reset first: Do 10 jumping jacks or wash your face with cold water. Reset the nervous system. Then, pick ONE specific 'enemy' (a hard paragraph, a math problem, a concept) and attack it with 100% intensity for 15 minutes. Channel pure power at that ONE obstacle.",
        "research_goal": "Increase Personal Control (Pekrun). Move from 'Emotional Reactivity' (spiral) to 'Task-Focused Effort' (power) through Emotion Regulation. Transform anger from liability into learning advantage.",
        "message": f"{user_name}, something frustrated you because you CARE about getting it right. That anger is passion showing up. Don't suppress it—REDIRECT it. Find PRECISELY what blocked you. Attack THAT obstacle with all the intensity you feel. Channel it as power.",
        "motivational_line": "\"Anger is high-value energy. Wasted if scattered. FOCUSED anger is unstoppable. Channel it at the PROBLEM, not at yourself. You care deeply—PROVE it by solving what made you mad.\"",
        "task": "Physical reset (10 jumping jacks or cold water on face). Identify ONE specific concept/obstacle that made you angry. Attack it with 100% directed intensity for 15 minutes. Make it your enemy. Beat it.",
        "reference": "Pekrun's Control-Value Theory | Emotion Regulation in Learning Research | Sympathetic Nervous System & Focus | Anger & Persistence Studies",
        "tip": "Anger = wasted energy ONLY if scattered. The moment you name PRECISELY what made you angry and attack THAT obstacle, anger becomes your superpower. Physical reset first, then directed assault on the problem."
    }

def handle_annoyance(user_name):
    """Strategy: Remove Friction | Technique: Environmental Optimization"""
    return {
        "emotion": "Annoyance",
        "strategy": "Remove Friction: Identifying and deleting the small things that are stealing your attention.",
        "technique": "Environmental Optimization: Creating a 'Deep Work Sanctuary' where distractions cannot enter.",
        "technique_explanation": "Annoyance signals attention theft—external friction is dividing your cognitive resources. Environmental Optimization removes the irritant before it cascades into frustration. Small environmental fixes restore massive cognitive capacity: your brain stops fighting distractions and can actually focus.",
        "simple_explanation": "Something's annoying you and stealing your focus. Find it and fix it. Phone in another room, close extra tabs, put headphones on. Remove one annoyance and watch your focus return instantly.",
        "why_it_works": "Psychological research: cognitive load theory shows distractions consume 30-40% of working memory. Annoyance is your amygdala detecting a threat to focus. Remove ONE irritant (notifications, noise, clutter), and prefrontal cortex capacity returns immediately. Environmental Psychology: context shapes cognition. Clean the context first—learning follows naturally.",
        "generic_task": "Perform a '3-Point Sweep': 1. Phone in another room (not visible). 2. Close all unnecessary browser tabs. 3. Put on noise-canceling headphones or white noise. Then, do a 5-minute 'Minimal Burst'—just start the task. Momentum builds automatically once friction disappears.",
        "research_goal": "Reduce Cognitive Load by eliminating external 'noise.' Use Environmental Psychology to trigger 'Focus State' automatically. Transform annoyance from blocker into signal—'fix THIS and watch focus return.'",
        "message": f"{user_name}, something's in the way. Find it. Fix it. That one action will shift your whole state. You don't need a big change—just remove the stone in your shoe. Your brain will thank you with immediate focus.",
        "motivational_line": "\"Small frictions create big frustrations. Remove ONE annoyance, and momentum returns. That's all you need. Your environment shapes your mind—clean it first.\"",
        "task": "3-Point Sweep: Phone in another room. Close extra tabs. Headphones on. Then 5-minute Minimal Burst. Watch focus return automatically without willpower.",
        "reference": "Environmental Psychology Research | Cognitive Load Theory by John Sweller | Distraction Elimination Studies | Context & Cognition Research",
        "tip": "Identify THE irritant precisely ('Is it notifications? Noise? Clutter?'). Fix THAT specifically. Small environmental change = huge focus boost. One action removes annoyance + restores cognitive power."
    }

def handle_disappointment(user_name):
    """Strategy: Confidence Rebuild | Technique: Quick Wins"""
    return {
        "emotion": "Disappointment",
        "strategy": "Confidence Rebuild: Proving to your brain that you are still capable and smart.",
        "technique": "Quick Wins (Active Recall): Testing yourself on material you already know to trigger a positive feeling.",
        "technique_explanation": "Disappointment erodes self-efficacy—your belief in capability. Quick Wins restore it by creating PROOF of success. By revisiting mastered material and succeeding, you interrupt the negative spiral and rebuild belief in competence. This is neurologically restorative.",
        "simple_explanation": "You're doubting yourself right now. Go back to something you already know you can do. Answer 5 easy questions or review material you mastered before. One win restores confidence. Then another.",
        "why_it_works": "Disappointment activates the default-mode network (rumination). Quick wins activate the reward circuit: dopamine release + prefrontal cortex engagement. Each success strengthens self-efficacy beliefs (Bandura). Crucially: success on EASY material works because your brain needs proof TODAY, not future potential.",
        "generic_task": "Go back to a chapter you mastered last week. Answer 5 easy questions or use flashcards on a topic you know well. Look at a high grade or project you finished excellently. Accumulate 3-5 small wins. Let your brain taste success again.",
        "research_goal": "Trigger Dopamine Release through small successes. Use Self-Efficacy Theory to rebuild the 'Success Spiral.' Transform disappointment from identity threat ('I'm not smart') into task setback ('That task was hard, but I CAN do easier things').",
        "message": f"{user_name}, disappointment erased your confidence temporarily—it's not permanent. Prove to yourself right NOW that you're still capable. Do something you KNOW you can do well. Succeed once. Then again. Momentum returns when you rebuild proof.",
        "motivational_line": "\"Disappointment is a liar. It says you've lost capability you actually still have. Go WIN something small. Then win again. That's how comeback starts—one proven success at a time.\"",
        "task": "Revisit ONE chapter you mastered. Answer 5 easy recall questions correctly. Look at your best past work—a high grade, finished project you're proud of. Accumulate small wins. Let brain prove: 'I can still do this.'",
        "reference": "Self-Efficacy Theory by Albert Bandura | Dopamine & Motivation Research | Rumination & Reward Circuitry | Default Mode Network Studies",
        "tip": "The goal ISN'T challenge—it's PROOF. Easy material works because your brain needs evidence you're still capable. Each small win releases dopamine. Stack wins. Momentum builds automatically as confidence returns."
    }

def handle_disapproval(user_name):
    """Strategy: Shift to Critical Thinking | Technique: Elaborative Interrogation"""
    return {
        "emotion": "Disapproval",
        "strategy": "Shift to Critical Thinking: Using your doubt as a tool to dig deeper into the 'Truth' of a subject.",
        "technique": "Elaborative Interrogation: Asking 'Why' and 'How' repeatedly to find the core logic (or the flaws) in a concept.",
        "technique_explanation": "Disapproval signals high standards—you see gaps or flaws. Rather than reject passively, interrogate deeply. Each 'Why?' forced-uncovers another layer of understanding. This active questioning transforms disapproval from judgment into mastery.",
        "simple_explanation": "You see a flaw or gap. Don't just reject it. Instead, ask 'Why?' five times in a row about it. Dig deeper. Your doubt is pointing you to what you need to truly understand.",
        "why_it_works": "Elaborative Interrogation forces prefrontal cortex engagement with content at deep levels. Research shows asking 'why?' repeatedly increases comprehension by 50%+ and creates structural understanding (not surface facts). Disapproval emotions activate scrutiny networks—this is your brain's built-in quality-control system. Channel it toward deeper learning.",
        "generic_task": "Don't just accept the fact/rule. Ask 'Why?' 5 times in a row about this concept. After each answer, ask 'Why?' again—dig into fundamentals. Then design YOUR OWN version of this rule and test if it works better than original. Document both versions.",
        "research_goal": "Achieve 3x Deeper Learning through active questioning. Use Critical Thinking to move from 'Passive Acceptance' (surface reading) to 'Structural Understanding' (seeing internal logic + alternatives).",
        "message": f"{user_name}, your disapproval shows high standards—you SEE gaps others miss. That's a gift, not a flaw. Use it. Ask 'Why?' until you hit bedrock. Design your own version. Your critical eye becomes your competitive edge in mastery.",
        "motivational_line": "\"Those with low standards accept passively. Those with high standards question deeply. Your disapproval isn't rejection—it's permission to think HARDER. Question everything.\"",
        "task": "Take something you disapprove of. Ask 'Why it that way?' Write answer. Ask 'Why?' again. Repeat 5 times. Then design YOUR version. Would it work better? How would you defend it?",
        "reference": "Elaborative Interrogation Research by Jean Mandler | Deep Learning via Critical Thinking | Cognitive Depth Studies | Active Questioning & Comprehension",
        "tip": "The 'Why' chain is your deepest learning tool. Each 'Why?' forces you below surface facts into structural logic. Your disapproval is signal: 'This deserves deeper thinking.' Honor it by thinking DEEPER, not by rejecting."
    }

def handle_disgust(user_name):
    """Strategy: Value Reframing | Technique: Utility-Value Intervention"""
    return {
        "emotion": "Disgust",
        "strategy": "Value Reframing: Changing your perspective to see a 'boring' or 'ugly' topic as a powerful tool that solves real problems.",
        "technique": "Utility-Value Intervention: Explicitly connecting the information to your personal goals or a real-world problem you care about.",
        "technique_explanation": "Disgust means the topic feels worthless, ugly, or pointless. The Utility-Value Intervention bypasses this by finding CONTEXT that matters—one real application, one connection to your own goals. When you see why it MATTERS to YOU, disgust transforms into fascination instantaneously.",
        "simple_explanation": "This topic disgusts you because it seems pointless. Find ONE real-world story where this knowledge mattered or solved a problem. Connect it to something YOU care about. Watch disgust turn into fascination.",
        "why_it_works": "Disgust activates the insula and anterior cingulate cortex (rejection centers). Seeing utility activates the ventromedial prefrontal cortex (reward/value systems). Neuroimaging shows utility-value reframing literally DEACTIVATES the disgust response and shifts focus to reward pathways. One connection rewires perception from 'useless' to 'powerful.' This is one of the fastest emotion-to-engagement transformations in learning neuroscience.",
        "generic_task": "Don't study the theory yet. Instead: Find ONE real-world benefit or application of this topic. Search for a famous 'Success Story' where this specific knowledge saved the day or solved a problem. Connect it to a value YOU hold (like helping people, building something, being an expert, creating impact). Make it concrete and human.",
        "research_goal": "Trigger Neuroscience of Value Reframing. Move the topic from the 'Disgust Center' (insula) to the 'Reward Center' (ventromedial prefrontal cortex + dopamine pathways) by finding its purpose. Transform: 'This is useless/ugly' → 'This is powerful/relevant to me.'",
        "message": f"{user_name}, your disgust is a signal: you haven't connected this to YOUR world yet. Find ONE real-world use. One story where this knowledge mattered. One connection to something you care about. Watch disgust transform into fascination instantly. It's not about the topic—it's about PURPOSE.",
        "motivational_line": "\"What repels you is genius waiting to matter to YOU. Find that moment—that real use, that person who benefited, that problem it solved. One connection. That's when everything shifts from 'gross' to 'powerful.' Go find YOUR reason.\"",
        "task": "Search: 'How is [topic] used in real life?' or 'Famous breakthrough with [topic]'. Find ONE concrete example. Read it. Make it real. Connect it to something you value. Notice when disgust starts to fade. That's when learning can begin.",
        "reference": "Utility-Value Intervention by Chris Hulleman & Judith Harackiewicz | Neuroscience of Value Reframing | Insula Function & Disgust | Reward System Activation Studies | Identity-Value Alignment Research",
        "tip": "The magic is CONTEXT. Disgust doesn't care about the topic—it cares about meaning. Give it meaning, and disgust evaporates. Find the story: who used this? What problem did it solve? How does it connect to YOUR goals? One connection = game over for disgust."
    }

def handle_fear(user_name):
    """Strategy: Threat Reduction | Technique: Low-Stakes Exposure"""
    return {
        "emotion": "Fear",
        "strategy": "Threat Reduction: Turning a 'scary monster' topic into a 'harmless neighbor' through safe, pressure-free observation.",
        "technique": "Low-Stakes Exposure: Gently touching the material WITHOUT any goal of 'mastering' it yet—just getting familiar.",
        "technique_explanation": "Fear causes avoidance, which strengthens threat beliefs. Low-stakes exposure breaks this cycle by proving safety through direct but non-threatening contact. You're not trying to learn—you're just proving the material won't hurt you. This is fundamentally different from forced learning and feels genuinely safe.",
        "simple_explanation": "You're scared of this topic. Don't force yourself to study it yet. Just look at it gently for 5 minutes - no pressure, no tests, just observe. Prove to your brain: 'This won't hurt me.' That's enough for today.",
        "why_it_works": "Your amygdala (fear center) labels this material as threat. Gradual exposure triggers Extinction Learning: your brain creates a new memory that says 'This is safe' alongside the old fear. Repeated, safe exposure strengthens the safety signal. Brain scans show that after 5-7 safe exposures, amygdala hyperactivation drops 60%+. The key is LOW PRESSURE—if you feel tested or forced, the amygdala stays activated. Pressure-free observation deactivates the threat response naturally.",
        "generic_task": "DON'T try to learn. Just skim the pages for 5 minutes. Look at the pictures or the headings. Read only the first sentence of one page, then stop. No pressure. No testing. No grades. No understanding required. Just: Look. Observe. Breathe. Prove to your amygdala: 'This is safe.'",
        "research_goal": "Achieve Amygdala Desensitization. Move from 'High-Stress Avoidance' (running from threat) to 'Low-Stress Observation' (calmly seeing material is harmless) through Gradual Exposure. Build extinction memories that override fear conditioning.",
        "message": f"{user_name}, your amygdala sees this as dangerous. It's wrong, but it's convinced. Don't fight the fear or force learning. Just prove safety through gentle observation. Skim. Look. Breathe. One small, pressure-free exposure. That's all your brain needs to start learning: 'This is safe.' Not today—but this tiny step begins that learning.",
        "motivational_line": "\"Fear isn't weakness—it's your brain being overprotective. Courage isn't fighting the fear; it's providing gentle proof that the threat was imaginary. One calm look. That's the proof your brain needs. You're not conquering—you're teaching peace.\"",
        "task": "Skim the material for 5 minutes. Look at ONE page's pictures/headings. Read the first sentence only. Feel zero pressure to understand. Just observe. When anxiety rises, breathe and remember: 'I'm just looking. This is safe observation, not learning.' One exposure. That's enough for today.",
        "reference": "Exposure Therapy Research by Edna Foa | Amygdala Desensitization & Extinction Learning | Fear Conditioning & Reconsolidation Studies | Anxiety Disorder Treatment Research | Brain Imaging of Threat Response Regulation",
        "tip": "The MAGIC is: Zero pressure while observing. No tests. No timers. No 'you should understand this.' Just gentle, curious observation. This trains your amygdala to de-threat the material naturally. Forced learning reactivates fear. Pressure-free observation deactivates it. Stay pressure-free, and exposure works like neuroscience magic."
    }

def handle_grief(user_name):
    """Strategy: Gentle Recovery | Technique: Reflective Journaling"""
    return {
        "emotion": "Grief",
        "strategy": "Gentle Recovery: Prioritizing the PERSON over the progress. Healing the 'Student' before the 'Study.' Your learning matters, but YOU matter more.",
        "technique": "Reflective Journaling: Using writing to move heavy emotions out of your mind and onto paper—externalizing the weight so you can process it.",
        "technique_explanation": "Grief is heavy because the loss was meaningful. Journaling doesn't fix the loss—it processes the emotion. By writing freely, you externalize the burden, activate your parasympathetic nervous system (calm), and naturally begin to extract meaning from the experience. Writing IS the healing mechanism.",
        "simple_explanation": "Write down how you're feeling - everything, no filter. Don't try to fix it or study. Just get the feelings out of your head and onto paper. That's how your brain heals.",
        "why_it_works": "Grief activates the anterior insula (pain centers) and default-mode network (rumination). Suppressing grief keeps cortisol elevated, preventing recovery. Therapeutic journaling deactivates rumination circuits and activates the parasympathetic nervous system—literally lowering cortisol levels. Research shows 20 minutes of expressive writing reduces physiological stress markers by 30%+. Journaling also engages meaning-making networks in the prefrontal cortex, transforming raw pain into integrated wisdom. This is the neuroscience of processing: externalize pain, lower stress hormones, extract meaning.",
        "generic_task": "DON'T open your textbook yet. Instead: Write a 'Letter to Yourself' about how you feel right now—no filter, no judgment. Journal freely for 10 minutes. Let emotions flow. Then try to find just ONE piece of wisdom or 'Lesson Learned' from this difficult experience. That's enough for today. Healing before studying.",
        "research_goal": "Achieve Emotional Processing. Use Therapeutic Journaling to lower cortisol levels and prevent 'Mental Burnout.' Move from 'Rumination & Suppression' (stuck in pain) to 'Processing & Meaning-Making' (integrated healing) so you can return to learning as yourself, not as someone drowning.",
        "message": f"{user_name}, grief is real, and it deserves real time. You don't need to push through it—you need to process it. Write. Let it out. Find the smallest piece of meaning. That's not weakness; that's wisdom. Learn when you're ready. Right now, be gentle with yourself.",
        "motivational_line": "\"Grief honors what mattered. Don't rush it or hide it. Write it. Feel it. The meaning you extract becomes the wisdom you carry. Healing before studying isn't delay—it's respect for what you've lost.\"",
        "task": "Write a letter to yourself: 'Dear [name], I'm grieving because...' Write freely for 10 minutes. Don't edit. Don't judge. Just externalize the feeling. Then, read it back. Find ONE thing you learned or ONE small wisdom. That's healing happening. That's enough.",
        "reference": "Therapeutic Journaling Research by James Pennebaker | Expressive Writing & Cortisol Studies | Grief Processing Research by Stroebe & Schut | Default Mode Network & Rumination | Parasympathetic Activation via Writing | Meaning-Making in Grief Literature",
        "tip": "Journaling isn't about being 'productive' or learning something 'valuable.' It's about moving the weight from inside your mind to outside on paper, so your nervous system can calm. One letter. Ten minutes. That's the whole dose. Your learning will wait. You healing is the priority."
    }

def handle_remorse(user_name):
    """Strategy: Forward-Focused Learning | Technique: Error-Based Learning"""
    return {
        "emotion": "Remorse",
        "strategy": "Forward-Focused Learning: Using the 'sting' of a mistake to build a stronger shield for the future. Remorse is your brain's error alarm—weaponize it for precision.",
        "technique": "Error-Based Learning: Deconstructing the failure to find the exact 'turning point' where things went wrong—then designing a countermeasure.",
        "technique_explanation": "Remorse activates your error-detection circuits. This is the prime window for learning. Rather than general improvement ('study harder'), you zoom into the precise moment of failure ('I didn't check the formula, so I got the calculation wrong'). This specificity strengthens neural pathways that recognize similar danger zones before you reach them again.",
        "simple_explanation": "You made a specific mistake. Don't just say 'I'll do better.' Write down EXACTLY what went wrong, WHY it happened, and what you'll do instead next time. This precision trains your brain to catch this mistake before you make it again.",
        "why_it_works": "Remorse activates the anterior cingulate cortex (error-detection center) and the prefrontal cortex (correction planning). When you process errors consciously and specifically, you strengthen the neural circuits that FLAG those errors earlier next time. Brain scans show error-based learning creates 3x stronger memory traces than passive study. Crucially: the brain learns via CONTRAST. By explicitly naming the mistake AND the correction, you create a sharp distinction in neural firing patterns. Next time you approach a similar scenario, your brain recognizes the 'danger pattern' milliseconds faster. This is metacognitive regulation: the brain learning to regulate itself.",
        "generic_task": "DON'T just say 'I'm sorry' or 'I'll do better.' Instead: Create an Error Log. Write: (1) The specific mistake [not 'I failed' but 'I didn't check the original problem statement'], (2) WHY it happened [distraction, rushing, misunderstanding a step], (3) The EXACT Correction [what you'll do instead]. Then complete: 'Next time, I will...' Make it a precise rule your brain can recognize and apply.",
        "research_goal": "Achieve Metacognitive Regulation. Use Error-Based Learning to strengthen neural pathways so the brain recognizes the 'Danger Zone' EARLIER next time (before the mistake happens). Transform remorse from regret into PRECISION—every error becomes a specialized alarm system for your future self.",
        "message": f"{user_name}, remorse is your brain's gift. You see exactly what went wrong—that's power. Don't wallow in guilt. Instead, weaponize the learning. Write the error, name the fix, create the rule. Next time, your brain will catch it before you make it. That's mastery building.",
        "motivational_line": "\"Remorse without action stays guilt. Remorse with a precise error log becomes a superpower—your brain learns to recognize danger patterns faster next time. Every corrected error sharpens your judgment. That's how experts think.\"",
        "task": "Write your Error Log right now: (1) What exactly went wrong? (Be specific—not 'I failed math' but 'I multiplied wrong because I misread the variable'). (2) Why did you miss it? (3) What's your EXACT countermeasure? Then write: 'Next time, I will [specific action that prevents this mistake].' That's your neural upgrade.",
        "reference": "Error-Based Learning Research | Anterior Cingulate Cortex & Error Detection | Metacognitive Regulation Studies | Neural Contrast Learning | Mistake Processing & Memory Consolidation | Expertise Development through Error Analysis",
        "tip": "Specificity is the entire game. Vague regret ('I need to study harder') teaches nothing. Precise error logs ('I didn't write down assumptions, leading to wrong interpretation') create neural guardians that protect you next time. One detailed error log is worth 100 generic apologies."
    }

def handle_sadness(user_name):
    """Strategy: Gentle Engagement | Technique: Interest-Based Learning"""
    return {
        "emotion": "Sadness",
        "strategy": "Gentle Engagement: Not 'forcing' study, but 'inviting' the brain back through things you actually like. Work WITH your low energy, not against it.",
        "technique": "Interest-Based Learning: Following the parts of a subject that feel 'cool' or 'fun' to YOU personally—the parts that naturally pull your attention.",
        "technique_explanation": "Sadness depletes dopamine, making normal study feel impossible. Rather than forcing intensity (which backfires), you follow interest, which naturally restores dopamine. Interest is intrinsically motivating—it doesn't require willpower. By following what genuinely engages you, you learn WHILE your brain recovers emotionally.",
        "simple_explanation": "You don't have energy right now. Don't force hard studying. Instead, watch ONE video about your topic that looks genuinely fun. Read the 'fun facts' section. Find one part that interests you. That's enough.",
        "why_it_works": "Sadness activates the default-mode network and depletes dopamine circuits. Forcing structured learning against low energy creates frustration and burnout. Interest-based learning takes a different path: following genuine curiosity activates the ventral tegmental area (dopamine-reward centers) WITHOUT requiring willpower. Brain imaging shows curiosity-driven learning triggers dopamine release similar to positive emotions, bypassing the depletion state. This is 'healing through learning'—you recover emotionally WHILE engaging intellectually. Research shows interest-based learning during low-energy states prevents complete shutdown and actually accelerates recovery.",
        "generic_task": "Put away the textbook. DON'T try to study normally. Instead: Watch ONE engaging video about your topic (YouTube, TED, documentary—whatever's cool). Read the 'Fun Facts' or 'History' section if available. Find ONE part of this topic that makes you genuinely say 'That's actually kind of cool.' That's the whole goal. No pressure to master or memorize. Just find the spark.",
        "research_goal": "Trigger Dopamine Release through genuine interest. Use Gentle Engagement to prevent complete mental shutdown and support emotional recovery. Move from 'Forced Study (impossible)' to 'Interest-Driven Discovery (healing)' so your brain heals while learning.",
        "message": f"{user_name}, your sadness is real, and your low energy is real. Don't force. Instead, find the parts of this topic that actually genuinely interest YOU. Watch, explore, discover. Your brain needs gentleness right now, and genuine interest provides healing + learning simultaneously. That's not weak—that's wisdom.",
        "motivational_line": "\"Sadness isn't failure—it's a signal to be gentler with yourself. There's wisdom in moving slowly. Some days demand deep work; some days invite gentle discovery. Interest is your guide when energy is low. Follow it, and learning and healing happen together.\"",
        "task": "Watch ONE video on your topic that looks genuinely fun to you. Read one 'Fun Facts' section or the history. Explore for 15 minutes max. Find ONE thing that makes you think 'Actually, that's kind of cool.' You don't need to study—just discover one spark. That's healing.",
        "reference": "Interest-Based Learning & Intrinsic Motivation Research | Dopamine & Curiosity-Driven Learning | Default Mode Network & Sadness | Ventral Tegmental Area & Reward Processing | Gentle Engagement in Depression Studies | Learning-Induced Recovery Research",
        "tip": "The magic: interest doesn't require willpower. It just works. Sadness + forcing = burnout. Sadness + genuine interest = recovery AND learning. Your brain will naturally pull toward what genuinely engages it. Let it. That's not distraction—that's healing."
    }

def handle_embarrassment(user_name):
    """Strategy: Private Mastery Building | Technique: Deliberate Practice in Safe Spaces"""
    return {
        "emotion": "Embarrassment",
        "strategy": "Private Mastery Building: Turning isolation into a secret weapon for high-speed growth. Privacy removes the 'social cost of failure,' allowing faster learning.",
        "technique": "Deliberate Practice (Safe Spaces): Practicing the hardest parts of a task where no one can see you fail—where mistakes are pure learning, not social threat.",
        "technique_explanation": "Embarrassment hijacks your learning circuits because failure in public = reputational threat. When you practice privately, failure becomes JUST information, not social catastrophe. This removes the amygdala's threat hijacking and lets your prefrontal cortex do what it's designed for: learning from errors.",
        "simple_explanation": "Close your door. You've been embarrassed about being bad at something. Practice it in private where no one can see you fail. Make 10 mistakes on purpose just to learn. That's where mastery builds in secret.",
        "why_it_works": "Embarrassment activates the dorsal anterior cingulate cortex (social pain centers) and the amygdala, which HIJACK cognitive resources. Your brain allocates attention to 'protecting reputation' instead of 'learning from mistakes.' Private practice removes social threat, freeing your brain to focus entirely on error detection and correction. Research shows learners in 'private failure' conditions show 2-3x faster error correction and neural consolidation compared to 'public failure' conditions. Additionally: Private practice enables 'productive struggle'—deliberate engagement with difficulty without the protective shutdown that social threat triggers. This is why Ericsson's deliberate practice emphasizes LOW-STAKES feedback loops: failure without consequences accelerates learning exponentially.",
        "generic_task": "Close your door completely. Work on THE specific thing you're 'bad at'—the thing that terrifies you publicly. Make 10 mistakes on PURPOSE just to see what happens. Practice out loud. Write messy notes you will throw away later. The goal: prove to yourself that private failure is SAFE and RICH with learning. Desensitize the embarrassment response through repeated 'safe' failure.",
        "research_goal": "Utilize Deliberate Practice (K. Anders Ericsson research). Use Privacy to lower the 'Social Cost' of failure, allowing for faster neural correction and consolidation. Transform embarrassment from 'threat trigger' to 'learning permission slip.'",
        "message": f"{user_name}, embarrassment is telling you something important: this matters to you. Honor that. But flip the script: use that privacy strategically. Close the door. Make mistakes where NO ONE sees. That's not hiding—that's high-speed mastery building. The best experts practice their hardest things privately, where failure is just feedback. Return publicly only when you're ready to dominate.",
        "motivational_line": "\"Champions don't practice in front of audiences. They practice alone, making all their mistakes privately, where each failure is pure information. Your embarrassment is permission to learn in private. Use it. Build in secret. Emerge unstoppable.\"",
        "task": "Close your door right now. Identify the ONE thing you're embarrassed about being bad at. Practice it out loud or write chaotic notes you'll trash later. Make mistakes deliberately. Do this 5-10 times. Prove to yourself: private failure = safe feedback = fast growth. Embarrassment transforms into confidence through private practice.",
        "reference": "Deliberate Practice by K. Anders Ericsson | Amygdala & Social Threat | Dorsal Anterior Cingulate & Social Pain | Error-Driven Learning in Safe vs Public Conditions | Performance Anxiety & Learning Research | Neural Consolidation & Low-Stakes Feedback",
        "tip": "The magic of private practice: your brain learns 2-3x faster when failure has NO social cost. Close the door. Make ALL your mistakes privately. Each private failure is a gift—it's information your brain absorbs without threat-induced shutdown. When you return publicly, you're not hiding anymore—you're dominating. That's the Ericsson secret."
    }

def handle_nervousness(user_name):
    """Strategy: Uncertainty Reduction | Technique: Brain Dump"""
    return {
        "emotion": "Nervousness",
        "strategy": "Uncertainty Reduction: Taking the 'Unknown' and making it 'Visible' so you can manage it. Nervous energy becomes organized action.",
        "technique": "The Brain Dump: Emptying your mind of every thought, fear, and fact in one fast, unfiltered session—getting the chaos OUT so your prefrontal cortex can work.",
        "technique_explanation": "Nervousness is uncertainty swirling in working memory, consuming cognitive resources. The Brain Dump externalizes ALL of it onto paper—facts, fears, questions, tasks, worries. This simple act of externalization literally clears working memory, freeing your prefrontal cortex to focus.",
        "simple_explanation": "Your mind is bouncing with worried thoughts. Write down EVERYTHING - all your fears, all your questions, all your tasks. Just dump it on paper for 5 minutes. Watch your nervous feeling disappear as your brain gets organized.",
        "why_it_works": "Nervousness activates working memory overload: your brain is juggling too many uncertain elements simultaneously. Research on externalization shows writing down thoughts reduces cognitive load by 30%+ and immediately lowers anxiety. Neurologically: when you externalize, you shift from internal rumination (anterior insula, amygdala) to externalizing/organizing (prefrontal cortex). The brain dump also reveals a crucial pattern: you know MORE than you think. The nervousness is from scattered thoughts, not from lack of knowledge. Once it's visible and organized, confidence naturally returns. Additionally: externalization activates pattern-recognition networks—you see connections and sequences you couldn't see while thoughts bounced internally.",
        "generic_task": "Set a 5-minute timer RIGHT NOW. Write down EVERYTHING: every fact you remember about the material, every question you're scared of, every task you still need to do, every edge case you're worried about. Don't organize it. Don't edit. Just DUMP it all out in 5 minutes. Quantity over quality. Get it all out.",
        "research_goal": "Reduce Mental Load by 30%. Use Externalization to clear your 'Working Memory' so your prefrontal cortex can actually focus on learning and problem-solving instead of managing uncertainty.",
        "message": f"{user_name}, your nervousness is just scattered thoughts bouncing around. That's not a knowledge problem—it's an organization problem. Dump it all on paper. Get it OUT. Watch your brain calm down immediately as working memory clears. You know more than you're afraid of.",
        "motivational_line": "\"Nervousness is potential wanting to organize itself. The brain dump is your valve—release the pressure, externalize the chaos, and watch clarity emerge. Your brain will thank you within seconds.\"",
        "task": "5-minute timer. Brain dump EVERYTHING: facts, fears, tasks, questions, worries, edge cases. No filter, no organization, just speed. Dump for 5 minutes straight. When done, read it back. You'll be shocked at: (1) how much you know, (2) how organized your thoughts become, (3) how nervousness melts.",
        "reference": "Externalization & Cognitive Load Research | Working Memory Capacity Studies | Anxiety & Writing Studies | Prefrontal Cortex vs Default Mode Activation | Pattern Recognition & Organized Information",
        "tip": "The entire game is externalization. The moment thoughts leave your head and hit paper, they're no longer threats—they're just information. Your brain can't organize thoughts while they're swimming internally. Brain dump them. Then organize. Nervousness → Clarity in 5 minutes. It's that simple."
    }

def handle_pain(user_name):
    """Strategy: Full Recovery Mode | Technique: Cognitive Rest"""
    return {
        "emotion": "Pain",
        "strategy": "Full Recovery Mode: Stopping all mental work to prevent long-term burnout. Pain is a STOP signal, not something to push through.",
        "technique": "Cognitive Rest: A total 'blackout' of study material—genuine disconnection—to let the brain's chemistry reset and avoid cascade burnout.",
        "technique_explanation": "Pain indicates system overload: cognitive, emotional, or physical. Rather than pushing through (which deepens burnout), you stop completely. This isn't weakness—it's the intelligent response to your brain communicating exhaustion.",
        "simple_explanation": "Your brain is exhausted and in pain. Stop everything. Close your laptop. Take 20 minutes of real rest - no screens, no multitasking, just breathing and disconnecting. Your brain needs recovery, not pushing through.",
        "why_it_works": "Pain signals HPA axis (hypothalamic-pituitary-adrenal) activation and elevated cortisol. Pushing through intensifies the stress response. Cognitive rest activates the parasympathetic nervous system, literally switching from 'fight-or-flight' to 'rest-and-digest.' Critically: your brain has a Glymphatic System (discovered 2013) that ONLY clears metabolic waste during deep rest and sleep. During wakefulness, especially under stress, waste accumulates in neural tissue. One 20+ minute truly disconnected break (no screens, no work-adjacent activity) activates glymphatic clearance—literally detoxifying your brain. Research shows this isn't laziness; it's required maintenance. Athletes know this. Champions know this. Your brain needs it too.",
        "generic_task": "Close the laptop completely. Move away from your desk. Take a 20-minute nap, a walk without your phone, or practice deep breathing. The critical rule: NO MULTITASKING. Don't check social media (that's still 'work' for your brain). Don't organize your notes. Don't plan the next task. Just: disconnect, rest, breathe. That's the entire protocol.",
        "research_goal": "Reset the Nervous System. Use Full Disconnection to lower cortisol levels and allow the brain's 'Glymphatic System' to clear out accumulated metabolic waste. Move from 'Burnout Cascade' (pain → forcing → more pain) to 'Recovery & Renewal' (honoring pain → genuine rest → sustainable performance).",
        "message": f"{user_name}, pain is your system's distress signal. This is WISDOM, not weakness. Your brain is asking for a break. Honor that. Close the laptop. Move away from your desk. Take 20 minutes of genuine rest—no screens, no thinking, just breathing. Your best work comes AFTER recovery, not despite pain. Rest now. Return stronger.",
        "motivational_line": "\"Champions rest. Athletes rest. Your brain rests. Pain isn't punishment—it's permission. Stop the intensity. Honor the signal. Deep rest now = sustainable magnificence later. Rest is where recovery happens.\"",
        "task": "Right now: Close your laptop. Move away from your desk or study space. Take a genuine 20+ minute break: nap, walk without phone, or deep breathing (5 min count to 4, hold 4, exhale 4). The rule: NO multitasking. No checking anything. Just rest. Your brain's glymphatic system activates during disconnection—it's real biological maintenance, not laziness.",
        "reference": "HPA Axis & Cortisol Research | Glymphatic System & Metabolic Waste Clearance | Parasympathetic vs Sympathetic Activation | Burnout Cascade Research | Recovery & Performance Studies | Stress Recovery & Sleep Debt Literature",
        "tip": "Pain has a message: 'Stop.' Listen to it. The moment you honor pain with genuine rest (not distraction), your nervous system switches from 'fight' to 'heal.' Your glymphatic system—your brain's cleaning crew—only works during deep rest. One real break resets everything. Pain → Rest → Return Unstoppable. That's the formula."
    }

# ==================== AMBIGUOUS EMOTIONS ====================
# Based on Learning Science & Cognitive Psychology Research

def handle_confusion(user_name):
    """Strategy: Productive Struggle & Precision | Technique: Metacognitive Gap Analysis"""
    return {
        "emotion": "Confusion",
        "strategy": "Productive Struggle & Precision: Staying in the 'Fog' with deliberate focus until you find the exact point where the light breaks through.",
        "technique": "Metacognitive Gap Analysis: Pinpointing the specific 'Missing Brick' in your wall of knowledge—the exact prerequisite or explanation you need.",
        "technique_explanation": "Confusion is not failure—it's your brain detecting a mismatch between current understanding and new information. Rather than avoiding it, you stay IN the confusion and analyze it precisely. This deliberate struggle activates deep learning mechanisms that easy, effortless learning never reaches.",
        "simple_explanation": "Don't give up on the confusion. Write down EXACTLY which part makes no sense. What's the prerequisite you need to understand first? Find that missing piece. That's where learning clicks in.",
        "why_it_works": "Confusion activates the anterior cingulate cortex (error-detection and conflict-resolution centers). Productive struggle—when you stay engaged despite confusion—builds stronger, more flexible neural networks than passive learning. Kapur's research shows students who struggle productively build 30%+ deeper conceptual understanding than students given immediate explanations. Critically: confusion only becomes productive if you analyze it precisely. Vague confusion ('I don't get it') is just frustration. Precise confusion ('The transition from equation A to B doesn't make sense because I'm not sure what the variable Y represents') triggers targeted learning. This precision converts struggle from random pain into surgical brain-building.",
        "generic_task": "When confused, DON'T say 'I don't get it.' Instead: Write down EXACTLY which sentence, step, or explanation makes no sense. Identify the PREREQUISITE—what do you need to know FIRST to understand this? Simplify the part you DO understand first, then build upward. This isn't about finding the answer fast; it's about finding the precision point where learning starts.",
        "research_goal": "Achieve Deep Conceptual Change. Use Productive Struggle to build stronger, more flexible neural connections—ones that transfer to new problems—than 'Easy Learning' (which builds fragile, memorized facts). Deep learning through confusion creates expertise; surface learning creates forgetfulness.",
        "message": f"{user_name}, you're confused—that's GOOD. You're at the learning edge. Don't retreat or guess. Instead, zoom in. Write down PRECISELY where confusion starts. What's the missing brick? What prerequisite do you need? Stay in the fog, find the exact point, and that's where breakthrough happens.",
        "motivational_line": "\"Confusion is the threshold of transformation. The best learners don't avoid confusion—they attack it with precision. 'I don't get it' is surrender. 'This specific step doesn't make sense because...' is mastery being born.\"",
        "task": "Write your confusion as a PRECISE QUESTION, not a complaint. Not 'I don't understand this' but 'I understand that X equals Y, but I don't understand why Z happens next.' Then identify the prerequisite: What do I need to know FIRST? Then find or build that foundational understanding. That single missing brick is your learning target.",
        "reference": "Productive Struggle by Manu Kapur | Cognitive Conflict & Deep Learning | Anterior Cingulate & Error Detection | Conceptual Change Theory | Learning Transfer & Abstract Knowledge",
        "tip": "Precision is everything. Vague confusion ('This is hard') keeps you stuck. Precise confusion ('I don't understand the logical jump from step 3 to 4 because step 2 mentioned X but step 4 seems to ignore it') creates laser-focused learning. Master precision, and you master confusion."
    }

def handle_curiosity(user_name):
    """Strategy: Exploratory Learning Mode | Technique: Interest-Driven Deep Exploration"""
    return {
        "emotion": "Curiosity",
        "strategy": "Exploratory Learning Mode: Turning the syllabus into a treasure map where every fact leads to a secret waiting to be discovered.",
        "technique": "Interest-Driven Deep Exploration: Allowing the mind to follow 'Rabbit Holes' to see how deep the topic goes—because depth emerges from genuine fascination.",
        "technique_explanation": "Curiosity is intrinsic motivation—the most powerful form of engagement. Rather than memorizing what you're told to memorize, you follow what genuinely intrigues you. Depth flows naturally because your brain is pulled forward by genuine interest, not pushed by obligation.",
        "simple_explanation": "Follow what fascinates you. If it's a person, research their teacher. If it's an idea, find where it's used in real life. Let your curiosity pull you into rabbit holes. That's where deeper understanding grows naturally.",
        "why_it_works": "Curiosity activates the ventral tegmental area (VTA) and nucleus accumbens, releasing dopamine and creating powerful intrinsic motivation. Research by Loewenstein shows curiosity-driven learning increases memory retention by 50%+ compared to goal-driven learning, because your brain is actively pulling information toward itself rather than passively receiving it. Exploratory learning also builds flexible understanding—you see connections that forced learning never discovers. Critically: curiosity-driven learning creates emotional engagement that sustains motivation far longer than external rewards ever could.",
        "generic_task": "Follow one 'Side Connection.' If you learn about a famous scientist, find out who their teacher was and what that teacher discovered. If you learn a formula, find out what real-world problem it was originally made to solve. If you learn a concept, build a 'Mini-Project' that uses this one specific idea. Let curiosity pull you deeper.",
        "research_goal": "Trigger the Information Gap (Loewenstein). Use Intrinsic Motivation to create 'Exponential Learning' where one idea naturally connects to ten more discoveries. One thread of genuine curiosity becomes a web of knowledge that stays with you forever.",
        "message": f"{user_name}, you feel curious—that's your brain's superpower signal. This intrinsic pull is 10x stronger than any external motivation. Follow it. Go deep. Curiosity doesn't lead you astray—it leads you to expertise through genuine engagement.",
        "motivational_line": "\"Curiosity is how experts are built. Every master in every field got there by following what fascinated them relentlessly. You have that pull. Don't ignore it—amplify it. That curiosity is your path to genius.\"",
        "task": "Follow one curiosity thread right now. Find one fascinating connection: if it's a person, trace their teacher or student. If it's an idea, find where it's applied in real life. If it's a field, explore one side direction that interests you. Spend 20+ minutes following genuine interest, not the syllabus.",
        "reference": "Curiosity & Information Gap Theory by George Loewenstein | Intrinsic vs Extrinsic Motivation | Dopamine & Exploratory Learning | Curiosity-Driven Memory Retention Studies | Expert Development through Interest-Driven Learning",
        "tip": "Curiosity creates exponential learning because your brain pulls knowledge toward itself. One thread of genuine interest connects to ten more naturally. This is how obsessive expertise develops—not through obligation, but through fascination. Let it flow."
    }

def handle_realization(user_name):
    """Strategy: Insight Consolidation & Application | Technique: Metacognitive Moment-Capture"""
    return {
        "emotion": "Realization",
        "strategy": "Insight Consolidation & Application: Freezing the 'AHA!' moment so it becomes permanent knowledge, not a fleeting flash that fades by tomorrow.",
        "technique": "Metacognitive Moment-Capture: Stopping everything immediately to document exactly how this new idea fits into your existing knowledge structure.",
        "technique_explanation": "Realization is a genuine understanding click—a moment when separate pieces suddenly connect into coherent structure. This moment has a prime consolidation window that closes quickly. You MUST capture it immediately through externalization (writing, explaining) and application (using it on new problems) while the neural networks are still hyperactive.",
        "simple_explanation": "You just had an 'aha' moment. Write it down RIGHT NOW. Explain it to someone. Apply it to a different problem immediately. This magic moment lasts only 60 seconds before fading. Capture it now or lose it forever.",
        "why_it_works": "Insight involves gamma-band synchronization (40+ Hz oscillations) across brain regions—particularly anterior insula, anterior cingulate, and prefrontal cortex. This synchronized firing creates a momentary window of heightened neural plasticity. Neuroimaging by Jung-Beeman shows that applying an insight within 5-10 seconds of the 'aha' creates 5x stronger memory consolidation than waiting even 30 seconds. This is because consolidation requires active retrieval and application. Explaining the insight to another person or applying it to a new problem locks the neural pattern permanently through reconsolidation.",
        "generic_task": "IMMEDIATELY: (1) Write down the insight in your own words—don't let it fade. (2) Explain it to someone else (a friend, the AI, yourself out loud)—articulation locks it permanently. (3) Apply this 'new rule' to a completely different problem RIGHT NOW to verify it works. This 3-step protocol uses the consolidation window.",
        "research_goal": "Utilize the Gamma-Burst of insight. Use Consolidation Research to move the discovery from 'Flash of Light' (conscious awareness) to 'Structural Mastery' (integrated into your knowledge network forever).",
        "message": f"{user_name}, you just experienced understanding CLICKING into place. That moment is GOLD. Your brain is in peak consolidation mode RIGHT NOW. Write it down. Explain it. Apply it to a new problem. Do this in the next 60 seconds before the window closes. This is where mastery gets locked in.",
        "motivational_line": "\"That 'click' you just felt? That's understanding being born in real-time. This is rare. Most people study their whole lives without really understanding. You just DID. Protect this moment. Capture it. Apply it. This is what real learning feels like.\"",
        "task": "Write the insight down IMMEDIATELY (don't edit, just capture). Explain it out loud to anyone (or to yourself) in 1-2 sentences. Then take a different problem or situation and apply this new understanding to it. Do all three steps in the next 60 seconds while consolidation is at peak.",
        "reference": "Insight & Aha Moments by Mark Jung-Beeman | Gamma-Band Synchronization & Insight | Metacognitive Consolidation Research | Reconsolidation & Active Retrieval | Neural Plasticity Windows in Learning",
        "tip": "The consolidation window is SHORT (30-60 seconds at peak). Write immediately. Explain immediately. Apply immediately. This 3-step protocol uses neuroplasticity science to lock insight into permanent knowledge. Speed matters here—this is the one moment where acting fast literally changes brain structure."
    }

def handle_surprise(user_name):
    """Strategy: Expectation Reset & Model Refinement | Technique: Novelty-Driven Attention"""
    return {
        "emotion": "Surprise",
        "strategy": "Expectation Reset & Model Refinement: Using the 'Shock' of new information to fix a broken understanding and build more accurate mental models.",
        "technique": "Novelty-Driven Attention: Focusing 100% on the 'Contradiction' until you understand why your old assumption was incomplete or wrong.",
        "technique_explanation": "Surprise means your prediction was violated—what happened contradicted what you expected. This prediction error is PURE GOLD for learning because it means your mental model is incomplete. Rather than dismissing the surprise, you zoom in and ask: 'Why did I expect something different? What did I misunderstand?' This deliberate attention to contradiction triggers deep model refinement.",
        "simple_explanation": "Something surprised you because your understanding was incomplete. That's good - you just found a gap. Write down what you expected vs what actually happened. Why was your old understanding wrong? Update it.",
        "why_it_works": "Surprise activates the orienting reflex (Sokolov)—your brain literally pauses and allocates full attention to novelty. This attention recruitment triggers increased dopamine in reward centers and enhanced activity in the anterior insula (error-detection). The prediction error—the gap between what you expected and what happened—becomes a powerful teaching signal. Research shows prediction errors create 3x stronger memory encoding than confirmatory information, because your brain is motivated to resolve the contradiction. Additionally: surprise cascades into curiosity (you want to understand WHY the expectation failed), which maintains engagement. This surprise→curiosity→investigation chain is how paradigm shifts happen.",
        "generic_task": "Don't ignore the surprise or gloss over it. Instead: (1) Ask 'What did I think was true before?' (2) Ask 'Why is this new information different from my expectation?' (3) Rewrite your summary/notes to include this new, surprising fact AND explain why your old understanding was incomplete. (4) Look for other places your old model might be wrong.",
        "research_goal": "Trigger the Orienting Response (Sokolov). Use the Prediction Error to force the brain to build a more accurate and advanced 'Mental Model.' Transform surprise from momentary shock into lasting conceptual change.",
        "message": f"{user_name}, something just contradicted your expectations—your brain is in peak learning mode right now. Don't let this surprise pass. Use it. Examine what you got wrong. Update your understanding. This contradiction is showing you where your knowledge needs to grow.",
        "motivational_line": "\"Surprise is the moment you realize you didn't understand as fully as you thought. That's not failure—it's the exact moment real learning happens. Most people avoid surprises. Champions investigate them and build better mental models from them.\"",
        "task": "Examine the surprise: What did you expect to happen? Why is what actually happened different? Rewrite your understanding to explain BOTH your old expectation AND this new information. Why was your old model incomplete? This contradiction is your learning signal.",
        "reference": "Expectation Violation & Learning by Sokolov | Prediction Error & Learning Research | Anterior Insula & Error Detection | Novelty-Driven Attention | Paradigm Shift & Contradiction Studies",
        "tip": "Prediction errors are your brain's teaching moments. When something surprises you, your brain is literally showing you where your model is wrong. Lean in, not away. Investigate the contradiction. Update your mental model. This is how knowledge evolves from naive to expert."
    }

def handle_desire(user_name):
    """Strategy: Goal-Directed Learning | Technique: Backward-Planning from Outcome"""
    return {
        "emotion": "Desire",
        "strategy": "Goal-Directed Learning: Using the 'End Result' as a magnetic force to pull you relentlessly through the hard work required to get there.",
        "technique": "Backward-Planning: Starting at the 'Dream' and walking backward until you reach a task you can do right now—making desire actionable.",
        "technique_explanation": "Desire—the feeling of wanting something real—is one of the most powerful motivators for sustained learning. Rather than letting desire distract you, you channel it by working backward from the goal. This creates a clear skill acquisition map with immediate actions, turning abstract desire into concrete learning steps.",
        "simple_explanation": "You want something real. Work backward from that goal. What 3 big skills do you need? Break skill #1 into 5 small steps. Do step 1 TODAY. Desire pulls you forward if the path is clear.",
        "why_it_works": "Desire activates the SEEKING system (Panksepp) and reward anticipation networks (ventral striatum, medial prefrontal cortex). This system maintains motivation over months and years—far longer than external rewards or penalties. When you link learning steps directly to a desired outcome, your brain treats each learning task as a step toward the reward, maintaining dopamine and sustained attention. Research shows goal-directed motivation increases learning persistence by 300%+ compared to generic study. Additionally: backward-planning transforms the abstract ('I want to be good at X') into concrete skill sequences, which reduces decision fatigue and keeps you moving forward.",
        "generic_task": "Visualize the exact skill or job or achievement you desire—be specific. List the 3 'Big Skills' needed to get there. Break the FIRST skill into 5 small, concrete steps you could learn/practice. Take the very first step TODAY, even if it's just 5-10 minutes. This backward-planning + immediate action converts desire into momentum.",
        "research_goal": "Trigger Reward Anticipation in the Mesolimbic pathway. Use the SEEKING system (Panksepp) to maintain long-term persistence through desire-linked learning. Transform fleeting motivation into sustained drive that carries you to mastery.",
        "message": f"{user_name}, you FEEL something you want—that's your superpower. Desire is the most sustainable motivator because it's yours, not external. Don't ignore it or try to suppress it. Instead, channel it. Define exactly what you want. Work backward to the skills you need. Then start learning those skills TODAY. This desire will pull you forward relentlessly.",
        "motivational_line": "\"Desire is clarity about what matters to YOU. That's rare and powerful. Most people drift without knowing what they want. You know. Now use that clarity to build the skills to get it. Every skill you master is one step closer. Let desire fuel your learning.\"",
        "task": "Define your desire with specificity: the exact role, skill, or achievement. Work backward: What 3 big skills do you need? Break skill #1 into 5 concrete steps. Take step 1 TODAY—even 5 minutes. This converts desire into action. The desire will sustain your effort for months if the pathway is clear.",
        "reference": "Goal-Directed Motivation by Jaak Panksepp | Reward Anticipation & Learning Research | SEEKING System & Sustained Motivation | Goal-Setting & Persistence Studies | Backward-Planning & Goal Achievement",
        "tip": "Desire is a gift—your brain is telling you what matters. Channel it by making the pathway crystal clear: end goal → big skills needed → concrete steps → action today. When the journey from here-to-there is visible, desire fuels relentless learning. This is how passionate mastery develops."
    }


# ==================== NEUTRAL EMOTIONS ====================
# Based on Cognitive Load Theory

def handle_neutral(user_name):
    """Strategy: Structured Learning | Technique: Cognitive Load Optimization"""
    return {
        "emotion": "Neutral",
        "strategy": "Structured Learning: Using logic and discipline to process information like an architect—building solid, systematic understanding without emotional override.",
        "technique": "Cognitive Load Optimization: Breaking information into perfect 'chunks' so the brain never gets overwhelmed and can consolidate effectively.",
        "technique_explanation": "When you're neutral—no anxiety, no excitement, no overwhelm—your mind is in peak processing state. There's no emotional noise consuming cognitive resources. You can allocate 100% of your working memory to actual learning. This is the moment to use structure methodically: break material into manageable chunks, use multiple learning techniques in sequence, and build understanding layer by layer.",
        "simple_explanation": "Your mind is clear and calm right now. Use it. Break material into small chunks. Study 25 min, then test yourself 10 min, repeat. Alternate methods: reading, problems, flashcards. Clean thinking plus structure equals deep learning.",
        "why_it_works": "Neutral emotion = optimal cognitive load state. When you're neutral, you're not fighting amygdala activation (fear), dopamine spikes (excitement), or default-mode rumination (sadness/anxiety). Your prefrontal cortex has full bandwidth for learning. Cognitive Load Theory (Sweller) shows that working memory has limited capacity (7±2 chunks). When emotions consume resources, capacity drops. In neutral state, you can use all available capacity. Additionally: structured, systematic learning in calm states creates durable memories because there's no emotional tainting of encoding. Neutral learning = clean encoding = transfer to new problems.",
        "generic_task": "Create a 90-minute Deep Work Block. Use Pomodoro Technique: 25 min focused study + 5 min break, repeated 3 times. In each pomodoro: Read/study 15 mins, then Active Recall 10 mins (test yourself without looking). Mix techniques: one pomodoro reading, next pomodoro problem-solving, next pomodoro flashcards. This alternation prevents fatigue and builds flexible memory.",
        "research_goal": "Achieve Germane Load (the good kind of mental effort). Use Structured Learning to build a solid, transferable foundation without emotional distractions. Let your uncluttered mind do what it does best: systematic understanding-building.",
        "message": f"{user_name}, your mind is calm and clear right now—that's your superpower window. No emotional override means 100% of your cognitive bandwidth is available for learning. Use it. Use structure. Use multiple techniques in sequence. This is when the brain builds the strongest, most transferable understanding.",
        "motivational_line": "\"Neutral might feel boring compared to excitement, but it's actually your greatest learning advantage. When emotion steps aside, pure learning capacity steps in. These quiet, systematic moments? This is where true mastery is built—methodically, layer by layer.\"",
        "task": "Create a 90-minute Deep Work Block right now: Pomodoro (25 min focus + 5 min break) × 3 = 90 min total. Pomodoro 1: Read/study material. Pomodoro 2: Active recall (test yourself). Pomodoro 3: Problem-solving or application. Mix techniques to prevent fatigue and build flexible understanding.",
        "reference": "Cognitive Load Theory by John Sweller | Working Memory Capacity Studies | Multi-Method Learning Research | Germane Load & Effective Learning | Structured Learning & Transfer Research",
        "tip": "Your neutral state is a gift—use structure to exploit it fully. Break material into chunks (Cognitive Load Theory). Alternate techniques (Pomodoro + Active Recall + Problem-Solving). This systematic approach builds understanding that TRANSFERS to new problems. When you're calm, systematic structure beats intensity every time."
    }


# ==================== STRATEGY DICTIONARY ====================
emotion_strategies = {
    # Positive Emotions
    "admiration": handle_admiration,
    "amusement": handle_amusement,
    "approval": handle_approval,
    "excitement": handle_excitement,
    "gratitude": handle_gratitude,
    "joy": handle_joy,
    "love": handle_love,
    "optimism": handle_optimism,
    "pride": handle_pride,
    "relief": handle_relief,
    
    # Negative Emotions
    "anger": handle_anger,
    "annoyance": handle_annoyance,
    "disappointment": handle_disappointment,
    "disapproval": handle_disapproval,
    "disgust": handle_disgust,
    "fear": handle_fear,
    "grief": handle_grief,
    "remorse": handle_remorse,
    "sadness": handle_sadness,
    "embarrassment": handle_embarrassment,
    "nervousness": handle_nervousness,
    "pain": handle_pain,
    
    # Ambiguous Emotions
    "confusion": handle_confusion,
    "curiosity": handle_curiosity,
    "realization": handle_realization,
    "surprise": handle_surprise,
    "desire": handle_desire,
    
    # Neutral Emotion
    "neutral": handle_neutral,
}

# ==================== FLASK ROUTES ====================

@app.route('/')
def home():
    if 'user_id' not in session:
        # Show landing page for non-logged-in users
        return render_template('landing.html')
    # If logged in, check phase to determine where to redirect
    return redirect(url_for('check_phase'))

@app.route('/check-phase')
def check_phase():
    """Smart route: Check if user completed Phase 1, redirect accordingly"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = sqlite3.connect(DATABASE_PATH)
    c = conn.cursor()
    
    # Check if user has completed Phase 1 (attempt_number = 1)
    c.execute('''SELECT COUNT(*) FROM quiz_attempts 
                 WHERE user_id = ? AND attempt_number = 1
                 LIMIT 1''', (user_id,))
    has_phase1 = c.fetchone()[0] > 0
    conn.close()
    
    if has_phase1:
        # User completed Phase 1 → Show dashboard
        return redirect(url_for('dashboard'))
    else:
        # New user → Show Phase 1 quiz
        return redirect(url_for('quiz'))

@app.route('/study-planner')
def study_planner():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('study-planner.html', username=session.get('username'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html', username=session.get('username'))

# ==================== SESSION MANAGEMENT ROUTES ====================

@app.route('/create-session', methods=['POST'])
def create_session():
    """Create a new learning session"""
    if 'user_id' not in session:
        return jsonify({"error": "Not logged in"}), 401
    
    from datetime import datetime
    data = request.json
    session_name = data.get('session_name', f"Session - {datetime.now().strftime('%b %d')}")
    
    conn = sqlite3.connect(DATABASE_PATH)
    c = conn.cursor()
    c.execute('INSERT INTO sessions (user_id, session_name) VALUES (?, ?)',
             (session['user_id'], session_name))
    conn.commit()
    session_id = c.lastrowid
    conn.close()
    
    session['current_session_id'] = session_id
    return jsonify({"success": True, "session_id": session_id})

@app.route('/get-session')
def get_session():
    """Get current active session"""
    if 'user_id' not in session:
        return jsonify({"error": "Not logged in"}), 401
    
    conn = sqlite3.connect(DATABASE_PATH)
    c = conn.cursor()
    
    # Get most recent active session
    c.execute('''SELECT id, session_name, created_at, last_quiz_at FROM sessions 
                 WHERE user_id = ? AND status = 'active' 
                 ORDER BY created_at DESC LIMIT 1''',
             (session['user_id'],))
    result = c.fetchone()
    conn.close()
    
    if result:
        return jsonify({
            "success": True,
            "session_id": result[0],
            "session_name": result[1],
            "created_at": result[2],
            "last_quiz_at": result[3]
        })
    return jsonify({"success": False, "message": "No active session"})

@app.route('/follow-up-quiz')
def follow_up_quiz():
    """Display follow-up questionnaire (Phase 2)"""
    try:
        if 'user_id' not in session:
            return redirect(url_for('login'))
        
        user_id = session['user_id']
        conn = sqlite3.connect(DATABASE_PATH)
        c = conn.cursor()
        
        # Get the current active session
        c.execute('''SELECT id FROM sessions WHERE user_id = ? AND status = 'active' 
                     ORDER BY created_at DESC LIMIT 1''', (user_id,))
        active_session = c.fetchone()
        session_id = active_session[0] if active_session else None
        
        if not session_id:
            # Create a new session if needed
            c.execute('''INSERT INTO sessions (user_id, session_name, status) 
                         VALUES (?, ?, 'active')''', (user_id, f"Session {datetime.now().strftime('%Y-%m-%d %H:%M')}"))
            session_id = c.lastrowid
            conn.commit()
        
        # Get count of all attempts for this session
        c.execute('''SELECT COUNT(*) FROM quiz_attempts WHERE session_id = ?''', (session_id,))
        attempt_count = c.fetchone()[0]
        next_attempt_number = attempt_count + 1
        
        # Create new quiz attempt
        c.execute('''INSERT INTO quiz_attempts (session_id, user_id, attempt_number, primary_emotion) 
                     VALUES (?, ?, ?, 'pending')''', (session_id, user_id, next_attempt_number))
        attempt_id = c.lastrowid
        
        conn.commit()
        conn.close()
        
        # Store attempt_id in session for reference during quiz
        session['current_quiz_attempt_id'] = attempt_id
        
        return render_template('follow-up-quiz.html', total_questions=len(QUIZ_QUESTIONS_PHASE2))
    
    except Exception as e:
        print(f"Error in follow_up_quiz: {str(e)}")
        return f"Error: {str(e)}", 500

@app.route('/get-followup-question/<int:question_id>')
def get_followup_question(question_id):
    """Get individual follow-up question"""
    if 'user_id' not in session:
        return jsonify({"error": "Not logged in"}), 401
    
    if 1 <= question_id <= len(QUIZ_QUESTIONS_PHASE2):
        q = QUIZ_QUESTIONS_PHASE2[question_id - 1]
        return jsonify({
            "id": q['id'],
            "text": q['text'],
            "options": q.get('options', []),
            "progress": f"Question {question_id} of {len(QUIZ_QUESTIONS_PHASE2)}"
        })
    return jsonify({"error": "Question not found"}), 404

@app.route('/submit-followup-answer', methods=['POST'])
def submit_followup_answer():
    """Submit follow-up quiz answer"""
    try:
        if 'user_id' not in session:
            return jsonify({"error": "Not logged in", "success": False}), 401
        
        data = request.json
        question_id = data.get('question_id')
        selected_option = data.get('selected_option', '')
        custom_text = data.get('custom_text', '')
        
        # Combine responses
        combined_response = f"{selected_option}. {custom_text}".strip()
        
        if not combined_response:
            return jsonify({"error": "Please select an option or write something", "success": False}), 400
        
        # Get attempt_id from session
        attempt_id = session.get('current_quiz_attempt_id')
        if not attempt_id:
            return jsonify({"error": "Quiz session not initialized. Please restart.", "success": False}), 400
        
        # Analyze with GoEmotions
        emotion_result = classifier(combined_response)
        if isinstance(emotion_result[0], list):
            emotion_result = emotion_result[0]
        
        top_emotion = emotion_result[0]['label'].lower() if emotion_result else 'neutral'
        top_score = emotion_result[0]['score'] if emotion_result else 0
        
        # Store response linked to current quiz attempt
        conn = sqlite3.connect(DATABASE_PATH)
        c = conn.cursor()
        c.execute('''INSERT INTO quiz_responses (user_id, quiz_attempt_id, question_id, response, emotion_detected, score) 
                     VALUES (?, ?, ?, ?, ?, ?)''',
                 (session['user_id'], attempt_id, question_id, combined_response, top_emotion, top_score))
        conn.commit()
        conn.close()
        
        return jsonify({"success": True, "emotion": top_emotion, "score": top_score})
    
    except Exception as e:
        print(f"Error in submit_followup_answer: {str(e)}")
        return jsonify({"error": f"Server error: {str(e)}", "success": False}), 500

@app.route('/complete-followup-quiz')
def complete_followup_quiz():
    """Complete follow-up quiz and show progress"""
    try:
        if 'user_id' not in session:
            return redirect(url_for('login'))
        
        attempt_id = session.get('current_quiz_attempt_id')
        user_id = session['user_id']
        
        if not attempt_id:
            return "Error: Quiz session not initialized", 400
        
        conn = sqlite3.connect(DATABASE_PATH)
        c = conn.cursor()
        
        # Get all responses for this quiz attempt
        c.execute('''SELECT response FROM quiz_responses 
                     WHERE user_id = ? AND quiz_attempt_id = ?
                     ORDER BY timestamp ASC''',
                 (user_id, attempt_id))
        
        responses = c.fetchall()
        combined_text = ' '.join([r[0] for r in responses]) if responses else "neutral"
        
        # Analyze overall mood
        overall_emotions = classifier(combined_text)
        if isinstance(overall_emotions[0], list):
            overall_emotions = overall_emotions[0]
        
        threshold = 0.1
        filtered_emotions = [e for e in overall_emotions if e['score'] >= threshold]
        filtered_emotions.sort(key=lambda x: x['score'], reverse=True)
        
        primary_emotion = filtered_emotions[0]['label'].lower() if filtered_emotions else 'neutral'
        
        # Update quiz attempt with primary emotion
        c.execute('''UPDATE quiz_attempts SET primary_emotion = ?, emotions_json = ? 
                     WHERE id = ?''',
                 (primary_emotion, str(filtered_emotions), attempt_id))
        
        # Get session_id from the quiz attempt
        c.execute('''SELECT session_id FROM quiz_attempts WHERE id = ?''', (attempt_id,))
        row = c.fetchone()
        session_id = row[0] if row else None
        
        if session_id:
            c.execute('''UPDATE sessions SET last_quiz_at = datetime('now') 
                         WHERE id = ?''', (session_id,))
        
        conn.commit()
        conn.close()
        
        return render_template('progress.html')
    
    except Exception as e:
        print(f"Error in complete_followup_quiz: {str(e)}")
        return f"Error: {str(e)}", 500

@app.route('/get-progress-data')
def get_progress_data():
    """Get progress chart data for all quiz attempts"""
    if 'user_id' not in session:
        return jsonify({"error": "Not logged in"}), 401
    
    user_id = session['user_id']
    
    conn = sqlite3.connect(DATABASE_PATH)
    c = conn.cursor()
    
    # Get all quiz attempts for this user, ordered by attempt
    c.execute('''SELECT attempt_number, primary_emotion, timestamp FROM quiz_attempts 
                 WHERE user_id = ?
                 ORDER BY timestamp ASC''',
             (user_id,))
    
    attempts = c.fetchall()
    conn.close()
    
    if not attempts:
        return jsonify({
            "success": False,
            "error": "No quiz attempts found"
        })
    
    return jsonify({
        "success": True,
        "progress": [
            {
                "attempt_number": a[0],
                "primary_emotion": a[1],
                "timestamp": a[2]
            } for a in attempts
        ]
    })

@app.route('/predict', methods=['POST'])
def predict():
    data = request.json
    user_text = data.get("text")
    user_name = data.get("user_name", "Student")
    
    # ==================== AI LOGIC ====================
    # Pipeline: Text → Tokenization → RoBERTa (Transformer) → Logits → Sigmoid Activation → Probabilities (all 28) → Emotion Labels
    
    all_results = classifier(user_text)  # Returns all 28 emotions with probabilities
    
    # Handle different return formats from classifier
    # When top_k=None, the pipeline returns a list of lists (one list per input)
    # We take the first list since we have only one input text
    if all_results and isinstance(all_results[0], list):
        all_results = all_results[0]
    
    # Filter emotions by confidence threshold (>= 0.1 = 10% confidence)
    threshold = 0.1
    filtered_emotions = [
        emotion for emotion in all_results 
        if isinstance(emotion, dict) and emotion.get('score', 0) >= threshold
    ]
    
    # Sort by confidence (highest first)
    filtered_emotions.sort(key=lambda x: x['score'], reverse=True)
    
    # ==================== STRATEGY LOGIC ====================
    # Apply emotion strategy handlers to each detected emotion
    
    emotion_responses = []
    
    # ==================== INTERACTIVE FEATURES ====================
    # Each emotion can trigger specific tools/modes
    interactive_features_map = {
        'admiration': {
            'timer_minutes': 50,
            'music_type': 'lofi',
            'music_url': 'https://open.spotify.com/embed/playlist/0VjIjW4GlUZAMYd2vXMwSE',
            'resource_links': [
                {'name': 'Google Scholar', 'icon': '🔍', 'url': 'https://scholar.google.com/', 'description': 'Find research papers'},
                {'name': 'TED Talks', 'icon': '🎤', 'url': 'https://www.ted.com/', 'description': 'Find inspiring talks'},
                {'name': 'GitHub', 'icon': '💻', 'url': 'https://github.com/explore', 'description': 'Explore code examples'},
                {'name': 'Project Showcase', 'icon': '🚀', 'url': 'https://www.producthunt.com/', 'description': 'Discover inspiring projects'}
            ]
        }
    }
    
    for emotion_data in filtered_emotions:
        emotion_label = emotion_data['label'].lower()
        confidence = emotion_data['score']
        
        # Look up handler in strategy dictionary
        handler = emotion_strategies.get(emotion_label, emotion_strategies["neutral"])
        response = handler(user_name)
        
        # Add confidence score to response
        response['confidence'] = round(confidence * 100, 1)  # Convert to percentage
        
        # Add interactive features if available for this emotion
        if emotion_label in interactive_features_map:
            response['interactive_features'] = interactive_features_map[emotion_label]
        
        emotion_responses.append(response)
    
    # Return comprehensive emotional profile
    return jsonify({
        "text_analyzed": user_text[:100] + "..." if len(user_text) > 100 else user_text,
        "total_emotions_detected": len(emotion_responses),
        "emotions": emotion_responses,
        "threshold_used": f"{threshold * 100}%",
        "model_used": "GoEmotions (RoBERTa-base with 28 emotion classes)"
    })


# ==================== EMOTION CORRECTION LAYER ====================
# Enhanced keyword-based correction for improved emotion detection accuracy
# This file uses expanded keywords for 13 emotions covering most academic scenarios

EMOTION_KEYWORDS = {
    # Academic-related emotions
    "remorse": [
        "cheat", "cheated", "cheating", "guilty", "terrible", "ashamed",
        "shouldn't", "shouldn't have", "shouldn't of", "regret", "regretful",
        "mistake", "made a mistake", "wrong", "i failed", "plagiarism",
        "dishonest", "dishonesty", "copied", "unfair advantage"
    ],
    
    "annoyance": [
        "annoying", "annoyed", "kill", "killing my", "texting", "notifications",
        "interrupting", "interrupted", "distraction", "distracting", "bothering",
        "annoyer", "pest", "nuisance", "ugh", "argh", "interruptions"
    ],
    
    "fear": [
        "afraid", "terrified", "scared", "panic", "worry", "worried", "anxious",
        "anxiety", "nervous", "dread", "frightened", "horrified", "terror",
        "fail", "failing", "won't make it", "can't do it", "too hard"
    ],
    
    "anger": [
        "angry", "mad", "furious", "hate", "hated", "rage", "infuriated",
        "outraged", "livid", "damn", "crap", "screw", "unfair", "unjust",
        "discriminated", "treated unfairly"
    ],
    
    "confusion": [
        "confuse", "confused", "confusing", "don't understand", "makes no sense",
        "lost", "unclear", "bewildered", "what", "huh", "don't get",
        "lost me there", "not clear", "unclear explanation"
    ],
    
    "disappointment": [
        "disappointed", "disappointing", "expected better", "let down", "letdown",
        "worse than", "not as good", "failed to", "didn't work", "hopeful but",
        "thought it would", "underwhelming", "fell short"
    ],
    
    "sadness": [
        "sad", "sadness", "depressed", "depression", "down", "gloomy", "unhappy",
        "miserable", "grief", "sorrowful", "blue", "moody", "heartbroken",
        "can't", "feel like giving up", "hopeless"
    ],
    
    "approval": [
        "great", "awesome", "excellent", "perfect", "love it", "amazing",
        "brilliant", "fantastic", "wonderful", "impressed", "well done",
        "proud", "proud of", "achievement", "success"
    ],
    
    "gratitude": [
        "thank", "thanks", "grateful", "appreciate", "appreciate you", "helped me",
        "so helpful", "grateful for", "thank you", "indebted", "blessed"
    ],
    
    "pride": [
        "proud", "achievement", "accomplished", "success", "succeeded", "finally",
        "finally got it", "nailed it", "aced it", "made it", "accomplished",
        "overcame", "learned", "master", "mastered"
    ],
    
    "realization": [
        "realize", "realized", "understand", "understand now", "oh i see",
        "aha", "now i get it", "finally see", "click", "get it now",
        "dawned on me", "it hit me", "finally understand"
    ],
    
    "nervousness": [
        "nervous", "jittery", "anxious", "tense", "uneasy", "uncomfortable",
        "shaky", "trembling", "heart racing", "worried", "can't focus",
        "butterflies", "fidgety"
    ],
    
    "neutral": [
        "okay", "alright", "fine", "whatever", "sure", "i guess", "if you say so",
        "understood", "got it", "noted"
    ]
}

def correct_emotion_detection(user_text, detected_emotions):
    """
    Apply expanded keyword-based correction to emotion detection results.
    Covers 13 emotions with comprehensive keywords for educational context.
    
    Fixes known model accuracy issues by detecting emotion-specific keywords
    and boosting correct emotions to top priority.
    """
    text_lower = user_text.lower()
    
    # Check each emotion's keywords
    for emotion, keywords in EMOTION_KEYWORDS.items():
        for keyword in keywords:
            if keyword in text_lower:
                # Found a matching keyword
                # Boost this emotion to top priority
                for i, emotion_dict in enumerate(detected_emotions):
                    if emotion_dict['label'].lower() == emotion:
                        emotion_dict['score'] = 0.9
                        detected_emotions.pop(i)
                        detected_emotions.insert(0, emotion_dict)
                        return detected_emotions
    
    # No keywords matched, return ordered by original scores
    return detected_emotions


# ==================== GEMINI COACHING ENDPOINT ====================

@app.route('/api/emotional-guidance', methods=['POST'])
def emotional_guidance():
    """
    Enhanced endpoint that:
    1. Detects emotion from user text using RoBERTa + correction layer
    2. Returns emotion strategy (deterministic, from handlers)
    3. Provides Gemini AI coaching (personalized)
    
    Usage:
    POST /api/emotional-guidance
    {
        "text": "I'm confused about recursion",
        "user_name": "Alex"
    }
    """
    
    import logging
    logger = logging.getLogger(__name__)
    
    if 'user_id' not in session:
        return jsonify({"error": "Not logged in"}), 401
    
    data = request.json
    user_text = data.get('text', '')
    user_name = data.get('user_name', session.get('username', 'Student'))
    
    logger.info(f"📨 /api/emotional-guidance called with message: {user_text[:50]}...")
    
    # Step 0: Detect emotion from user text
    logger.info(f"Step 0: Detecting emotion from text...")
    try:
        all_results = classifier(user_text)
        
        # Handle different return formats from classifier
        if all_results and isinstance(all_results[0], list):
            all_results = all_results[0]
        
        # Apply correction layer for known misclassifications
        all_results = correct_emotion_detection(user_text, all_results)
        
        # Get top emotion
        top_result = all_results[0] if all_results else {'label': 'neutral', 'score': 0.5}
        emotion = top_result['label'].lower()
        confidence = top_result['score']
        
        logger.info(f"Step 0: Detected emotion={emotion} (confidence={confidence:.2f}) ✅")
    except Exception as e:
        logger.error(f"Step 0: Emotion detection failed: {str(e)}, defaulting to neutral")
        emotion = 'neutral'
    
    # Validate emotion exists
    if emotion not in emotion_strategies:
        logger.warning(f"Unknown emotion '{emotion}', defaulting to neutral")
        emotion = 'neutral'
    
    try:
        # Step 1: Get emotion strategy (deterministic - guaranteed to work)
        logger.info(f"Step 1: Getting emotion strategy for {emotion}...")
        emotion_strategy = emotion_strategies[emotion](user_name)
        logger.info(f"Step 1: Done ✅")
        
        # Step 2: Get Gemini coaching (AI-personalized)
        logger.info(f"Step 2: Calling get_coaching_response()...")
        coaching = get_coaching_response(emotion_strategy, user_text, user_name)
        logger.info(f"Step 2: Done ✅ - Success: {coaching.get('success', 'N/A')}")
        
        # Step 3: Return comprehensive response with all three coaching sections
        return jsonify({
            "success": True,
            "emotion": emotion,
            "emotion_strategy": emotion_strategy,
            "gemini_coaching_summary": coaching.get('gemini_coaching_summary', ''),
            "gemini_coaching_bullets": coaching.get('gemini_coaching_bullets', []),
            "gemini_coaching_full": coaching.get('gemini_coaching_full', ''),
            "api_success": coaching['api_success'],
            "tokens_used": coaching.get('tokens_used', {})
        })
    
    except Exception as e:
        logger.error(f"❌ Error in emotional_guidance: {str(e)}", exc_info=True)
        # Fallback: Return emotion strategy even if Gemini fails
        try:
            emotion_strategy = emotion_strategies[emotion](user_name)
            return jsonify({
                "success": True,
                "emotion": emotion,
                "emotion_strategy": emotion_strategy,
                "gemini_coaching_summary": "",
                "gemini_coaching_bullets": [],
                "gemini_coaching_full": "",
                "error": f"Gemini API error: {str(e)}",
                "fallback": True
            })
        except Exception as e2:
            return jsonify({
                "success": False,
                "error": str(e2)
            }), 500


# ==================== STUDY PLANNER ROUTES ====================

def create_fallback_plan(goal, weeks, hours_per_week):
    """Create a detailed fallback plan when Gemini API fails"""
    plan_items = [
        {
            "day": "Monday",
            "time": "09:00-10:00",
            "action": f"Learn fundamentals of {goal}",
            "resource": "Online course or textbook",
            "duration": "60 min",
            "type": "learning"
        },
        {
            "day": "Tuesday",
            "time": "14:00-15:00",
            "action": f"Review {goal} concepts and take notes",
            "resource": "Video tutorials or articles",
            "duration": "60 min",
            "type": "learning"
        },
        {
            "day": "Wednesday",
            "time": "10:00-11:30",
            "action": f"Solve practice problems on {goal}",
            "resource": "Problem sets or online platform",
            "duration": "90 min",
            "type": "practice"
        },
        {
            "day": "Thursday",
            "time": "15:00-16:00",
            "action": f"Build a small project with {goal}",
            "resource": "GitHub or local project",
            "duration": "60 min",
            "type": "project"
        },
        {
            "day": "Friday",
            "time": "11:00-12:00",
            "action": f"Review and solidify understanding of {goal}",
            "resource": "Flashcards or summary notes",
            "duration": "60 min",
            "type": "practice"
        }
    ]
    
    # Create weeks
    plan_weeks = []
    for week_num in range(1, weeks + 1):
        topics = []
        for topic_idx in range(2):
            topics.append({
                "name": f"{goal} - Topic {topic_idx + 1}",
                "objective": f"Master aspect {topic_idx + 1} of {goal}",
                "total_hours": hours_per_week / 2,
                "schedule": plan_items,
                "learning_phase": "Monday - Wednesday",
                "practice_phase": "Wednesday - Friday",
                "mood_tips": [
                    "Start with easy concepts to build confidence",
                    "Take 15-minute breaks every 45 minutes",
                    "Celebrate completing each section",
                    "Connect learning to real-world examples",
                    "Ask questions when something is unclear"
                ]
            })
        plan_weeks.append({
            "week": week_num,
            "topics": topics
        })
    
    return {"plan": plan_weeks}

@app.route('/create-study-plan', methods=['POST'])
def create_study_plan():
    """Create a personalized study plan based on user input"""
    if 'user_id' not in session:
        return jsonify({"success": False, "error": "Not logged in"}), 401
    
    try:
        data = request.json
        goal = data.get('goal')
        difficulty = data.get('difficulty', 'intermediate')
        hours_per_week = data.get('hours_per_week', 10)
        weeks = data.get('weeks', 2)
        
        if not goal:
            return jsonify({"success": False, "error": "Goal is required"}), 400
        
        # Step 1: Save study plan to database
        conn = sqlite3.connect(DATABASE_PATH)
        c = conn.cursor()
        
        c.execute('''INSERT INTO study_plans 
                     (user_id, goal, difficulty, available_hours_per_week, duration_weeks) 
                     VALUES (?, ?, ?, ?, ?)''',
                 (session['user_id'], goal, difficulty, hours_per_week, weeks))
        plan_id = c.lastrowid
        conn.commit()
        conn.close()
        
        # Step 2: Get student's current mood/emotion
        user_id = session['user_id']
        conn_mood = sqlite3.connect(DATABASE_PATH)
        c_mood = conn_mood.cursor()
        c_mood.execute('SELECT primary_emotion FROM chat_history WHERE user_id = ? ORDER BY timestamp DESC LIMIT 1', (user_id,))
        mood_row = c_mood.fetchone()
        current_emotion = mood_row[0] if mood_row else "neutral"
        conn_mood.close()
        
        # Step 3: Generate study plan topics using Gemini (mood-aware)
        # Emotion-based guidance for plan structure
        emotion_guidance = {
            "anxiety": "Include shorter study sessions (45-60 min), more frequent breaks, and confidence-building foundational topics first. Emphasize safety and predictability.",
            "fear": "Start with easier topics to build confidence, then gradually increase difficulty. Include positive reinforcement and celebrate small wins.",
            "confusion": "Focus on foundational concepts first, explain core principles deeply, and provide clear learning progression with step-by-step guidance.",
            "sadness": "Include quick-win topics early to boost motivation, then gradually increase difficulty. Add encouraging checkpoints and motivational reminders.",
            "frustration": "Break topics into smaller chunks, provide clear learning objectives, include success indicators and progress tracking metrics.",
            "anger": "Provide structured, logical progression. Use facts and evidence-based learning. Allow for independent, self-paced study with clear milestones.",
            "motivation": "Include challenging topics, stretch goals, and advanced concepts. Provide opportunities for deep mastery and exploration.",
            "pride": "Build on current strengths, include advanced topics and leadership/mentoring opportunities. Include stretch challenges.",
            "confidence": "Balance confidence with growth opportunities. Include both mastery topics and new challenges."
        }
        
        emotion_note = emotion_guidance.get(current_emotion.lower(), "Create a balanced, practical study plan.")
        
        prompt = f"""You are an expert educational AI coach creating a HYPER-DETAILED, DAY-BY-DAY study plan.

USER CONTEXT:
- Goal: {goal}
- Current level: {difficulty}
- Available time: {hours_per_week} hours per week (spread across the week)
- Duration: {weeks} weeks
- Current emotional state: {current_emotion}

EMOTIONAL COACHING NOTE:
{emotion_note}

Generate ONLY a valid JSON response with this exact structure. NO markdown, NO code blocks, NO explanations:

{{
  "plan": [
    {{
      "week": 1,
      "topics": [
        {{
          "name": "Topic Name",
          "objective": "What students will learn",
          "total_hours": 5,
          "schedule": [
            {{"day": "Monday", "time": "09:00-09:30", "action": "Watch YouTube video about topic", "resource": "YouTube channel name", "duration": "30 min", "type": "learning"}},
            {{"day": "Monday", "time": "09:30-09:45", "action": "Take a break and review notes", "resource": "Your notebook", "duration": "15 min", "type": "break"}},
            {{"day": "Tuesday", "time": "14:00-15:00", "action": "Code along with tutorial", "resource": "Kaggle or GitHub resource", "duration": "60 min", "type": "practice"}},
            {{"day": "Wednesday", "time": "10:00-11:00", "action": "Solve 10 practice problems", "resource": "Khan Academy or LeetCode", "duration": "60 min", "type": "practice"}},
            {{"day": "Friday", "time": "15:00-17:00", "action": "Build mini-project applying concepts", "resource": "GitHub or personal project", "duration": "120 min", "type": "project"}}
          ],
          "learning_phase": "Monday to Wednesday morning",
          "practice_phase": "Wednesday afternoon to Friday",
          "mood_tips": ["Start with easier concepts", "Take breaks every 30 minutes", "Celebrate progress"]
        }}
      ]
    }}
  ]
}}

CRITICAL REQUIREMENTS:
1. Return ONLY valid JSON - no markdown, no code blocks, no extra text
2. Escape all quotes in string values with backslash
3. Use proper JSON formatting
4. Include specific resource names, not generic terms
5. Provide exact times (HH:MM-HH:MM format)
6. Include 3-5 schedule items per topic minimum
7. Clearly mark learning vs practice phases"""
        
        try:
            response = call_gemini_direct(prompt, temperature=0.5)
            import json
            
            logger.info(f"Gemini response received (length: {len(response)})")
            logger.debug(f"First 300 chars: {response[:300]}")
            
            # Clean up response (remove markdown code blocks)
            response_clean = response.strip()
            if response_clean.startswith("```json"):
                response_clean = response_clean[7:]
            if response_clean.startswith("```"):
                response_clean = response_clean[3:]
            if response_clean.endswith("```"):
                response_clean = response_clean[:-3]
            response_clean = response_clean.strip()
            
            # Try to parse the response
            plan_data = json.loads(response_clean)
            logger.info(f"✓ Plan JSON parsed successfully")
            
        except json.JSONDecodeError as json_err:
            logger.error(f"❌ JSON Parse Error: {str(json_err)}")
            logger.error(f"Raw response: {response[:500]}")
            # Fallback: Create a simple but detailed plan
            plan_data = create_fallback_plan(goal, weeks, hours_per_week)
            
        except Exception as other_err:
            err_str = str(other_err)
            # Check if it's quota exceeded error
            if "quota" in err_str.lower() or "429" in err_str:
                logger.error(f"❌ API QUOTA EXCEEDED: {err_str[:200]}")
                logger.warning("Free tier limit reached. Using fallback plan.")
            else:
                logger.error(f"❌ Unexpected Error: {str(other_err)}", exc_info=True)
            # Fallback: Create a simple but detailed plan
            plan_data = create_fallback_plan(goal, weeks, hours_per_week)
        
        # Step 4: Save topics to database
        conn = sqlite3.connect(DATABASE_PATH)
        c = conn.cursor()
        
        for week_data in plan_data.get('plan', []):
            week_num = week_data.get('week', 1)
            for topic_data in week_data.get('topics', []):
                # Handle both "total_hours" and "hours" field names
                hours = topic_data.get('total_hours') or topic_data.get('hours', 2)
                c.execute('''INSERT INTO study_plan_topics 
                             (plan_id, week_number, topic, hours_allocated) 
                             VALUES (?, ?, ?, ?)''',
                         (plan_id, week_num, topic_data.get('name'), hours))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            "success": True,
            "plan_id": plan_id,
            "goal": goal,
            "plan": plan_data
        })
    
    except Exception as e:
        print(f"Error creating study plan: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/get-study-plan')
def get_study_plan():
    """Get the latest study plan for current user"""
    if 'user_id' not in session:
        return jsonify({"success": False, "error": "Not logged in"}), 401
    
    try:
        user_id = session['user_id']
        conn = sqlite3.connect(DATABASE_PATH)
        c = conn.cursor()
        
        # Get latest study plan
        c.execute('''SELECT id, goal, difficulty, available_hours_per_week, duration_weeks, created_at 
                     FROM study_plans 
                     WHERE user_id = ? 
                     ORDER BY created_at DESC 
                     LIMIT 1''', (user_id,))
        plan = c.fetchone()
        
        if not plan:
            return jsonify({"success": False, "error": "No study plan found"}), 404
        
        plan_id, goal, difficulty, hours_per_week, weeks, created_at = plan
        
        # Get topics for this plan
        c.execute('''SELECT week_number, topic, hours_allocated, completion_percentage 
                     FROM study_plan_topics 
                     WHERE plan_id = ? 
                     ORDER BY week_number, id''', (plan_id,))
        topics = c.fetchall()
        conn.close()
        
        # Organize topics by week
        weeks_data = {}
        for week_num, topic, hours, completion in topics:
            if week_num not in weeks_data:
                weeks_data[week_num] = []
            weeks_data[week_num].append({
                "topic": topic,
                "hours": hours,
                "completion_percentage": completion
            })
        
        return jsonify({
            "success": True,
            "plan_id": plan_id,
            "goal": goal,
            "difficulty": difficulty,
            "hours_per_week": hours_per_week,
            "duration_weeks": weeks,
            "created_at": created_at,
            "weeks": weeks_data
        })
    
    except Exception as e:
        print(f"Error getting study plan: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, port=5000)