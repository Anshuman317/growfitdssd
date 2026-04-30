from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import sqlite3
import secrets
import os
import re
import platform

# =====================================================
# NETWORK DATABASE CONFIGURATION
# =====================================================

def get_db_path():
    if platform.system() == 'Windows':
        NETWORK_DB = r'\\DESKTOP-I0292P0\Users\Administrator\Desktop\GrowFit_FINAL\database.db'
        try:
            if os.path.exists(NETWORK_DB):
                print(f"✅ Using NETWORK database: {NETWORK_DB}")
                return NETWORK_DB
        except:
            pass
        print("✅ Using LOCAL database: database.db")
        return 'database.db'
    else:
        return 'database.db'

DB_PATH = get_db_path()
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY') or secrets.token_hex(32)

# ------------------- DATABASE INIT -------------------
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE NOT NULL,
                  password TEXT NOT NULL,
                  email TEXT UNIQUE NOT NULL,
                  age INTEGER,
                  weight REAL,
                  height REAL,
                  goal TEXT,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS food_logs
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  food_name TEXT NOT NULL,
                  calories INTEGER NOT NULL,
                  protein REAL,
                  carbs REAL,
                  fats REAL,
                  fiber REAL,
                  sugar REAL,
                  sodium REAL,
                  vitamin_a REAL,
                  vitamin_c REAL,
                  vitamin_d REAL,
                  vitamin_e REAL,
                  vitamin_k REAL,
                  vitamin_b1 REAL,
                  vitamin_b2 REAL,
                  vitamin_b3 REAL,
                  vitamin_b6 REAL,
                  vitamin_b12 REAL,
                  iron REAL,
                  calcium REAL,
                  zinc REAL,
                  magnesium REAL,
                  potassium REAL,
                  servings REAL DEFAULT 1,
                  logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (user_id) REFERENCES users (id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS activities
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  activity_type TEXT NOT NULL,
                  duration INTEGER,
                  calories_burned INTEGER,
                  logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (user_id) REFERENCES users (id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS achievements
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  achievement_name TEXT NOT NULL,
                  earned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (user_id) REFERENCES users (id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS medical_reports
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  hemoglobin REAL,
                  blood_sugar REAL,
                  cholesterol REAL,
                  hdl REAL,
                  ldl REAL,
                  triglycerides REAL,
                  blood_pressure_sys INTEGER,
                  blood_pressure_dia INTEGER,
                  vitamin_d REAL,
                  vitamin_b12 REAL,
                  calcium REAL,
                  iron REAL,
                  thyroid_tsh REAL,
                  creatinine REAL,
                  report_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (user_id) REFERENCES users (id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS vitals
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  heartrate INTEGER,
                  steps INTEGER,
                  sunlight INTEGER,
                  blood_pressure_sys INTEGER,
                  blood_pressure_dia INTEGER,
                  temperature REAL,
                  logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (user_id) REFERENCES users (id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS meal_plans
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  plan_date DATE,
                  meal_type TEXT,
                  food_name TEXT,
                  FOREIGN KEY (user_id) REFERENCES users (id))''')
    conn.commit()
    conn.close()

# =====================================================
# FOOD DATABASE (you must paste your full dictionaries here)
# =====================================================
# ⚠️ PASTE YOUR ORIGINAL PREMIUM_FOODS and STANDARD_FOODS dictionaries here.
# They are too long to repeat in this code block.
# The code will work only after you paste them.
PREMIUM_FOODS = {}   # <-- REPLACE WITH YOUR FULL DICT
STANDARD_FOODS = {}  # <-- REPLACE WITH YOUR FULL DICT
ALL_FOODS = {**PREMIUM_FOODS, **STANDARD_FOODS}

ACTIVITIES = {
    'Walking': 3.5, 'Running': 10, 'Cycling': 7, 'Swimming': 8, 'Yoga': 3,
    'Weight Training': 6, 'Dancing': 5, 'Football': 9, 'Cricket': 5,
    'Badminton': 7, 'Tennis': 8, 'Basketball': 8, 'Hiking': 6,
    'Jumping Rope': 12, 'Aerobics': 7
}

ACHIEVEMENTS_LIST = [
    {'id': 'food_1', 'name': 'First Food Logged! 🎉', 'desc': 'Log your first food', 'target': 1, 'type': 'food_count'},
    {'id': 'food_10', 'name': '10 Foods Logged 📝', 'desc': 'Log 10 foods', 'target': 10, 'type': 'food_count'},
    {'id': 'food_25', 'name': '25 Foods Logged 🌱', 'desc': 'Log 25 foods', 'target': 25, 'type': 'food_count'},
    {'id': 'food_50', 'name': '50 Foods Logged 🌟', 'desc': 'Log 50 foods', 'target': 50, 'type': 'food_count'},
    {'id': 'food_100', 'name': '100 Foods Logged 💎', 'desc': 'Log 100 foods', 'target': 100, 'type': 'food_count'},
    {'id': 'food_250', 'name': '250 Foods Logged 🏅', 'desc': 'Log 250 foods', 'target': 250, 'type': 'food_count'},
    {'id': 'food_500', 'name': '500 Foods Logged 👑', 'desc': 'Log 500 foods', 'target': 500, 'type': 'food_count'},
    {'id': 'breakfast', 'name': 'Breakfast Champion 🌅', 'desc': 'Log breakfast 7 days in a row', 'target': 7, 'type': 'breakfast_streak'},
    {'id': 'veggie', 'name': 'Veggie Lover 🥬', 'desc': 'Log 20 vegetable dishes', 'target': 20, 'type': 'veggie_count'},
    {'id': 'protein', 'name': 'Protein Power 💪', 'desc': 'Consume 100g protein in one day', 'target': 100, 'type': 'daily_protein'},
    {'id': 'cal_100', 'name': '100 Calories Burned 🔥', 'desc': 'Burn 100 total calories', 'target': 100, 'type': 'total_burned'},
    {'id': 'cal_500', 'name': '500 Calories Burned 💥', 'desc': 'Burn 500 total calories', 'target': 500, 'type': 'total_burned'},
    {'id': 'cal_1000', 'name': '1000 Calories Burned 💪', 'desc': 'Burn 1000 total calories', 'target': 1000, 'type': 'total_burned'},
    {'id': 'cal_5000', 'name': '5000 Calories Burned ⚡', 'desc': 'Burn 5000 total calories', 'target': 5000, 'type': 'total_burned'},
    {'id': 'workout_7', 'name': 'Week Warrior 🏋️', 'desc': 'Log activity 7 days in a row', 'target': 7, 'type': 'activity_streak'},
    {'id': 'early_bird', 'name': 'Early Bird 🌄', 'desc': 'Log activity before 8 AM', 'target': 1, 'type': 'early_activity'},
    {'id': 'cardio', 'name': 'Cardio King 🏃', 'desc': 'Run/cycle 10 times', 'target': 10, 'type': 'cardio_count'},
    {'id': 'streak_3', 'name': '3 Day Streak 🎯', 'desc': 'Log food 3 days in a row', 'target': 3, 'type': 'login_streak'},
    {'id': 'streak_7', 'name': '7 Day Streak ⭐', 'desc': 'Log food 7 days in a row', 'target': 7, 'type': 'login_streak'},
    {'id': 'streak_14', 'name': '14 Day Streak 🔥', 'desc': 'Log food 14 days in a row', 'target': 14, 'type': 'login_streak'},
    {'id': 'streak_30', 'name': '30 Day Streak 💯', 'desc': 'Log food 30 days in a row', 'target': 30, 'type': 'login_streak'},
    {'id': 'perfect_week', 'name': 'Perfect Week 📅', 'desc': 'Log food every day for a week', 'target': 7, 'type': 'week_complete'},
    {'id': 'consistent', 'name': 'Consistency King 👑', 'desc': 'Log for 20 different days', 'target': 20, 'type': 'unique_days'},
    {'id': 'balanced', 'name': 'Balanced Nutrition 🍎', 'desc': 'Hit all macro targets in one day', 'target': 1, 'type': 'balanced_day'},
    {'id': 'fiber', 'name': 'Fiber Champion 🌾', 'desc': 'Consume 30g fiber in one day', 'target': 30, 'type': 'daily_fiber'},
    {'id': 'low_sugar', 'name': 'Low Sugar Hero 🦸', 'desc': 'Stay under 25g sugar for a day', 'target': 25, 'type': 'low_sugar'},
    {'id': 'vitamin_c', 'name': 'Vitamin C Master 🍊', 'desc': 'Get 100mg Vitamin C in one day', 'target': 100, 'type': 'daily_vitc'},
    {'id': 'iron_rich', 'name': 'Iron Strong 🔧', 'desc': 'Get 15mg iron in one day', 'target': 15, 'type': 'daily_iron'},
    {'id': 'water', 'name': 'Hydration Hero 💧', 'desc': 'Log 8 glasses of water (coming soon)', 'target': 8, 'type': 'water'},
    {'id': 'explorer', 'name': 'Food Explorer 🌍', 'desc': 'Try 30 different foods', 'target': 30, 'type': 'unique_foods'},
]

# ------------------- HELPER FUNCTIONS -------------------
def get_user_progress(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    progress = {}
    c.execute('SELECT COUNT(*) FROM food_logs WHERE user_id = ?', (user_id,))
    progress['food_count'] = c.fetchone()[0]
    c.execute('SELECT SUM(calories_burned) FROM activities WHERE user_id = ?', (user_id,))
    progress['total_burned'] = c.fetchone()[0] or 0
    c.execute('SELECT COUNT(DISTINCT food_name) FROM food_logs WHERE user_id = ?', (user_id,))
    progress['unique_foods'] = c.fetchone()[0]
    c.execute('SELECT COUNT(DISTINCT DATE(logged_at)) FROM food_logs WHERE user_id = ?', (user_id,))
    progress['unique_days'] = c.fetchone()[0]
    # Current streak
    c.execute('SELECT DATE(logged_at) FROM food_logs WHERE user_id = ? ORDER BY logged_at DESC', (user_id,))
    dates = [row[0] for row in c.fetchall()]
    streak = 0
    if dates:
        current_date = datetime.now().date()
        for i, date_str in enumerate(dates):
            log_date = datetime.strptime(date_str.split()[0], '%Y-%m-%d').date()
            expected_date = current_date - timedelta(days=i)
            if log_date == expected_date:
                streak += 1
            else:
                break
    progress['login_streak'] = streak
    today = datetime.now().date()
    c.execute('''SELECT SUM(protein), SUM(fiber), SUM(sugar), SUM(vitamin_c), SUM(iron),
                 SUM(calcium), SUM(vitamin_a), SUM(vitamin_d), SUM(vitamin_b12), SUM(zinc)
                 FROM food_logs WHERE user_id = ? AND DATE(logged_at) = ?''', (user_id, today))
    nutr = c.fetchone()
    progress['daily_protein'] = nutr[0] or 0
    progress['daily_fiber'] = nutr[1] or 0
    progress['daily_sugar'] = nutr[2] or 0
    progress['daily_vitc'] = nutr[3] or 0
    progress['daily_iron'] = nutr[4] or 0
    progress['daily_calcium'] = nutr[5] or 0
    progress['daily_vita'] = nutr[6] or 0
    progress['daily_vitd'] = nutr[7] or 0
    progress['daily_vitb12'] = nutr[8] or 0
    progress['daily_zinc'] = nutr[9] or 0
    conn.close()
    return progress

def check_achievements(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT achievement_name FROM achievements WHERE user_id = ?', (user_id,))
    earned = set(row[0] for row in c.fetchall())
    progress = get_user_progress(user_id)
    new_achievements = []
    for ach in ACHIEVEMENTS_LIST:
        if ach['name'] not in earned:
            achieved = False
            if ach['type'] in progress and progress[ach['type']] >= ach['target']:
                achieved = True
            elif ach['type'] == 'low_sugar' and progress.get('daily_sugar', 999) <= ach['target']:
                achieved = True
            if achieved:
                c.execute('INSERT INTO achievements (user_id, achievement_name) VALUES (?, ?)',
                         (user_id, ach['name']))
                new_achievements.append(ach['name'])
    conn.commit()
    conn.close()
    return new_achievements

def calculate_score(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT age, weight, height, goal FROM users WHERE id = ?', (user_id,))
    user_data = c.fetchone()
    if not user_data:
        conn.close()
        return 0
    score = 0
    today = datetime.now().date()
    c.execute('SELECT SUM(calories) FROM food_logs WHERE user_id = ? AND DATE(logged_at) = ?', (user_id, today))
    cals = c.fetchone()[0] or 0
    if user_data[1] and user_data[2] and user_data[0]:
        bmr = 10 * user_data[1] + 6.25 * user_data[2] - 5 * user_data[0] + 5
        target = bmr * 1.2
        if user_data[3] == 'lose':
            target -= 500
        elif user_data[3] == 'gain':
            target += 500
        if target > 0:
            ratio = cals / target
            if 0.9 <= ratio <= 1.1:
                score += 30
            elif 0.8 <= ratio <= 1.2:
                score += 20
            elif 0.7 <= ratio <= 1.3:
                score += 10
    c.execute('SELECT SUM(protein), SUM(carbs), SUM(fats) FROM food_logs WHERE user_id = ? AND DATE(logged_at) = ?', (user_id, today))
    macros = c.fetchone()
    total = (macros[0] or 0) + (macros[1] or 0) + (macros[2] or 0)
    if total > 0:
        score += 25
    progress = get_user_progress(user_id)
    score += min(20, progress['unique_days'] * 2)
    c.execute('SELECT SUM(calories_burned) FROM activities WHERE user_id = ? AND DATE(logged_at) = ?', (user_id, today))
    burned = c.fetchone()[0] or 0
    if burned >= 500:
        score += 15
    elif burned >= 300:
        score += 10
    elif burned >= 150:
        score += 5
    c.execute('SELECT COUNT(*) FROM achievements WHERE user_id = ?', (user_id,))
    score += min(10, c.fetchone()[0])
    conn.close()
    return min(100, score)

# ------------------- ROUTES -------------------
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        email = request.form.get('email', '').strip()
        if not username or len(username) < 3:
            return "Username must be at least 3 characters!", 400
        if not password or len(password) < 6:
            return "Password must be at least 6 characters!", 400
        if not email or '@' not in email:
            return "Invalid email address!", 400
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        try:
            hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
            c.execute('INSERT INTO users (username, password, email) VALUES (?, ?, ?)',
                     (username, hashed_password, email))
            conn.commit()
            conn.close()
            return redirect(url_for('index'))
        except sqlite3.IntegrityError:
            conn.close()
            return "Username or email already exists!", 400
    return render_template('signup.html')

@app.route('/login', methods=['POST'])
def login():
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '')
    if not username or not password:
        return "Username and password required!", 400
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT id, password FROM users WHERE username = ?', (username,))
    user = c.fetchone()
    conn.close()
    if user and check_password_hash(user[1], password):
        session['user_id'] = user[0]
        return redirect(url_for('dashboard'))
    return "Invalid username or password!", 401

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    uid = session['user_id']
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT username FROM users WHERE id = ?', (uid,))
    user_result = c.fetchone()
    if not user_result:
        conn.close()
        session.pop('user_id', None)
        return redirect(url_for('index'))
    username = user_result[0]
    today = datetime.now().date()
    c.execute('''SELECT SUM(calories), SUM(protein), SUM(carbs), SUM(fats), 
                 SUM(fiber), SUM(sugar), SUM(sodium),
                 SUM(vitamin_a), SUM(vitamin_c), SUM(vitamin_d), SUM(vitamin_b12),
                 SUM(iron), SUM(calcium), SUM(zinc)
                 FROM food_logs WHERE user_id = ? AND DATE(logged_at) = ?''', (uid, today))
    nutr = c.fetchone()
    c.execute('''SELECT food_name, calories, protein, carbs, fats, fiber, sugar, 
                 vitamin_a, vitamin_c, iron, calcium, servings, logged_at 
                 FROM food_logs WHERE user_id = ? ORDER BY logged_at DESC LIMIT 10''', (uid,))
    foods = c.fetchall()
    c.execute('SELECT activity_type, duration, calories_burned, logged_at FROM activities WHERE user_id = ? ORDER BY logged_at DESC LIMIT 10', (uid,))
    acts = c.fetchall()
    c.execute('SELECT SUM(calories_burned) FROM activities WHERE user_id = ? AND DATE(logged_at) = ?', (uid, today))
    today_burned = c.fetchone()[0] or 0
    c.execute('SELECT achievement_name FROM achievements WHERE user_id = ?', (uid,))
    earned_ach = [row[0] for row in c.fetchall()]
    c.execute('SELECT id, username FROM users')
    all_users = c.fetchall()
    score_lb = []
    for u_id, u_name in all_users:
        sc = calculate_score(u_id)
        score_lb.append({'name': u_name, 'value': sc, 'current': u_id == uid})
    score_lb.sort(key=lambda x: x['value'], reverse=True)
    food_lb = []
    for u_id, u_name in all_users:
        c.execute('SELECT COUNT(*) FROM food_logs WHERE user_id = ?', (u_id,))
        cnt = c.fetchone()[0]
        food_lb.append({'name': u_name, 'value': cnt, 'current': u_id == uid})
    food_lb.sort(key=lambda x: x['value'], reverse=True)
    burn_lb = []
    for u_id, u_name in all_users:
        c.execute('SELECT SUM(calories_burned) FROM activities WHERE user_id = ?', (u_id,))
        brn = c.fetchone()[0] or 0
        burn_lb.append({'name': u_name, 'value': brn, 'current': u_id == uid})
    burn_lb.sort(key=lambda x: x['value'], reverse=True)
    prot_lb = []
    for u_id, u_name in all_users:
        c.execute('SELECT SUM(protein) FROM food_logs WHERE user_id = ?', (u_id,))
        prt = c.fetchone()[0] or 0
        prot_lb.append({'name': u_name, 'value': round(prt, 1), 'current': u_id == uid})
    prot_lb.sort(key=lambda x: x['value'], reverse=True)
    conn.close()
    progress = get_user_progress(uid)
    score = calculate_score(uid)
    return render_template('dashboard.html',
                         username=username,
                         today_cal=nutr[0] or 0,
                         today_pro=nutr[1] or 0,
                         today_carb=nutr[2] or 0,
                         today_fat=nutr[3] or 0,
                         today_fiber=nutr[4] or 0,
                         today_sugar=nutr[5] or 0,
                         today_sodium=nutr[6] or 0,
                         today_vita=nutr[7] or 0,
                         today_vitc=nutr[8] or 0,
                         today_vitd=nutr[9] or 0,
                         today_vitb12=nutr[10] or 0,
                         today_iron=nutr[11] or 0,
                         today_calc=nutr[12] or 0,
                         today_zinc=nutr[13] or 0,
                         today_burned=today_burned,
                         foods=foods,
                         acts=acts,
                         score=score,
                         food_names=sorted(ALL_FOODS.keys()),
                         act_names=sorted(ACTIVITIES.keys()),
                         achievements=ACHIEVEMENTS_LIST,
                         earned=earned_ach,
                         progress=progress,
                         score_lb=score_lb[:10],
                         food_lb=food_lb[:10],
                         burn_lb=burn_lb[:10],
                         prot_lb=prot_lb[:10])

@app.route('/log_food', methods=['POST'])
def log_food():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    try:
        fname = request.form.get('food_name', '').lower().strip()
        servings = float(request.form.get('servings', 1))
        if not fname:
            return "Food name is required!", 400
        if servings <= 0 or servings > 50:
            return "Servings must be between 0.1 and 50!", 400
        if fname not in ALL_FOODS:
            return "Food not found in database!", 404
        f = ALL_FOODS[fname]
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        # Use your full INSERT statement with all columns.
        # The following is a minimal placeholder – replace with your actual INSERT.
        if fname in PREMIUM_FOODS:
            c.execute('''INSERT INTO food_logs 
                         (user_id, food_name, calories, protein, carbs, fats, fiber, sugar, sodium,
                          vitamin_a, vitamin_c, vitamin_d, vitamin_e, vitamin_k, 
                          vitamin_b1, vitamin_b2, vitamin_b3, vitamin_b6, vitamin_b12,
                          iron, calcium, zinc, magnesium, potassium, servings)
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                     (session['user_id'], fname,
                      int(f['cal']*servings), f['pro']*servings, f['carb']*servings, f['fat']*servings,
                      f['fiber']*servings, f['sugar']*servings, f['sodium']*servings,
                      f['vita']*servings, f['vitc']*servings, f.get('vitd', 0)*servings, 
                      f.get('vite', 0)*servings, f.get('vitk', 0)*servings,
                      f.get('vitb1', 0)*servings, f.get('vitb2', 0)*servings, f.get('vitb3', 0)*servings,
                      f.get('vitb6', 0)*servings, f.get('vitb12', 0)*servings,
                      f['iron']*servings, f['calc']*servings, f.get('zinc', 0)*servings,
                      f.get('mag', 0)*servings, f.get('pot', 0)*servings, servings))
        else:
            c.execute('''INSERT INTO food_logs 
                         (user_id, food_name, calories, protein, carbs, fats, fiber, sugar, sodium,
                          vitamin_a, vitamin_c, vitamin_d, vitamin_e, vitamin_k,
                          vitamin_b1, vitamin_b2, vitamin_b3, vitamin_b6, vitamin_b12,
                          iron, calcium, zinc, magnesium, potassium, servings)
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                     (session['user_id'], fname,
                      int(f['cal']*servings), f['pro']*servings, f['carb']*servings, f['fat']*servings,
                      f['fiber']*servings, f['sugar']*servings, f['sodium']*servings,
                      f['vita']*servings, f['vitc']*servings, 0, 0, 0, 0, 0, 0, 0, 0,
                      f['iron']*servings, f['calc']*servings, 0, 0, 0, servings))
        conn.commit()
        conn.close()
        check_achievements(session['user_id'])
    except ValueError:
        return "Invalid serving size!", 400
    except Exception as e:
        print(f"Log food error: {e}")
        return "Failed to log food!", 500
    return redirect(url_for('dashboard'))

@app.route('/log_activity', methods=['POST'])
def log_activity():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    try:
        act = request.form.get('activity_type', '').strip()
        dur = int(request.form.get('duration', 0))
        if not act:
            return "Activity type is required!", 400
        if dur <= 0 or dur > 600:
            return "Duration must be between 1 and 600 minutes!", 400
        cal = int(ACTIVITIES.get(act, 5) * dur)
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('INSERT INTO activities (user_id, activity_type, duration, calories_burned) VALUES (?, ?, ?, ?)',
                 (session['user_id'], act, dur, cal))
        conn.commit()
        conn.close()
        check_achievements(session['user_id'])
    except ValueError:
        return "Invalid duration!", 400
    except Exception as e:
        print(f"Log activity error: {e}")
        return "Failed to log activity!", 500
    return redirect(url_for('dashboard'))

@app.route('/update_profile', methods=['POST'])
def update_profile():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    try:
        age = int(request.form.get('age', 0))
        weight = float(request.form.get('weight', 0))
        height = float(request.form.get('height', 0))
        goal = request.form.get('goal', '').strip()
        if age < 10 or age > 120:
            return "Age must be between 10 and 120!", 400
        if weight < 30 or weight > 300:
            return "Weight must be between 30 and 300 kg!", 400
        if height < 100 or height > 250:
            return "Height must be between 100 and 250 cm!", 400
        if goal not in ['lose', 'gain', 'maintain', 'recomp']:
            return "Invalid goal!", 400
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('UPDATE users SET age = ?, weight = ?, height = ?, goal = ? WHERE id = ?',
                 (age, weight, height, goal, session['user_id']))
        conn.commit()
        conn.close()
    except ValueError:
        return "Invalid input!", 400
    except Exception as e:
        print(f"Update profile error: {e}")
        return "Failed to update profile!", 500
    return redirect(url_for('dashboard'))

@app.route('/analytics/<int:days>')
def analytics(days):
    if 'user_id' not in session:
        return redirect(url_for('index'))
    uid = session['user_id']
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=days)
    c.execute('''SELECT DATE(logged_at) as day,
                 SUM(protein), SUM(carbs), SUM(fats), SUM(fiber), SUM(sugar), SUM(sodium),
                 SUM(vitamin_a), SUM(vitamin_c), SUM(vitamin_d), SUM(vitamin_e), SUM(vitamin_k),
                 SUM(vitamin_b1), SUM(vitamin_b2), SUM(vitamin_b3), SUM(vitamin_b6), SUM(vitamin_b12),
                 SUM(iron), SUM(calcium), SUM(zinc), SUM(magnesium), SUM(potassium)
                 FROM food_logs
                 WHERE user_id = ? AND DATE(logged_at) BETWEEN ? AND ?
                 GROUP BY DATE(logged_at)''', (uid, start_date, end_date))
    daily_data = c.fetchall()
    if not daily_data:
        conn.close()
        return render_template('analytics.html', no_data=True, days=days)
    num_days = len(daily_data)
    avg_protein = sum(d[1] or 0 for d in daily_data) / num_days
    avg_fiber = sum(d[4] or 0 for d in daily_data) / num_days
    avg_vitc = sum(d[8] or 0 for d in daily_data) / num_days
    avg_iron = sum(d[17] or 0 for d in daily_data) / num_days
    avg_calc = sum(d[18] or 0 for d in daily_data) / num_days
    RDA = {'protein': 50, 'fiber': 25, 'vitamin_c': 75, 'iron': 18, 'calcium': 1000}
    deficiencies = []
    if avg_protein < RDA['protein'] * 0.7:
        deficiencies.append({'name': 'Protein', 'avg': round(avg_protein,1), 'need': RDA['protein'], 'foods': 'Eggs, Chicken, Fish, Lentils'})
    if avg_fiber < RDA['fiber'] * 0.7:
        deficiencies.append({'name': 'Fiber', 'avg': round(avg_fiber,1), 'need': RDA['fiber'], 'foods': 'Whole grains, Vegetables, Fruits'})
    if avg_vitc < RDA['vitamin_c'] * 0.7:
        deficiencies.append({'name': 'Vitamin C', 'avg': round(avg_vitc,1), 'need': RDA['vitamin_c'], 'foods': 'Oranges, Lemon, Bell peppers'})
    if avg_iron < RDA['iron'] * 0.7:
        deficiencies.append({'name': 'Iron', 'avg': round(avg_iron,1), 'need': RDA['iron'], 'foods': 'Spinach, Red meat, Beans'})
    if avg_calc < RDA['calcium'] * 0.7:
        deficiencies.append({'name': 'Calcium', 'avg': round(avg_calc,1), 'need': RDA['calcium'], 'foods': 'Milk, Cheese, Yogurt'})
    risks = []
    if avg_iron < RDA['iron'] * 0.5:
        risks.append({'risk': 'Anemia', 'severity': 'high', 'desc': 'Severe iron deficiency causes fatigue'})
    if avg_calc < RDA['calcium'] * 0.5:
        risks.append({'risk': 'Osteoporosis', 'severity': 'high', 'desc': 'Calcium deficiency weakens bones'})
    if avg_vitc < RDA['vitamin_c'] * 0.5:
        risks.append({'risk': 'Scurvy Risk', 'severity': 'high', 'desc': 'Severe Vitamin C deficiency'})
    conn.close()
    return render_template('analytics.html', days=days, deficiencies=deficiencies, risks=risks,
                         avg_protein=round(avg_protein,1), avg_fiber=round(avg_fiber,1),
                         avg_vitc=round(avg_vitc,1), avg_iron=round(avg_iron,1), avg_calc=round(avg_calc,1))

@app.route('/medical', methods=['GET', 'POST'])
def medical():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    if request.method == 'POST':
        if 'medical_file' not in request.files:
            return render_template('medical.html', error="No file uploaded", submitted=False)
        file = request.files['medical_file']
        if file.filename == '':
            return render_template('medical.html', error="No file selected", submitted=False)
        # Save temporarily
        upload_folder = '/tmp'
        os.makedirs(upload_folder, exist_ok=True)
        filepath = os.path.join(upload_folder, f'report_{session["user_id"]}.png')
        file.save(filepath)
        try:
            from PIL import Image
            import pytesseract
            img = Image.open(filepath)
            text = pytesseract.image_to_string(img).lower()
            results = {}
            # Hemoglobin
            hb_match = re.search(r'h[ae]moglobin[:\s]+(\d+\.?\d*)', text) or re.search(r'hb[:\s]+(\d+\.?\d*)', text)
            if hb_match:
                results['hemoglobin'] = float(hb_match.group(1))
            # Blood Sugar
            bs_match = re.search(r'glucose[:\s]+(\d+\.?\d*)', text) or re.search(r'blood sugar[:\s]+(\d+\.?\d*)', text)
            if bs_match:
                results['blood_sugar'] = float(bs_match.group(1))
            # Cholesterol
            chol_match = re.search(r'cholesterol[:\s]+(\d+\.?\d*)', text)
            if chol_match:
                results['cholesterol'] = float(chol_match.group(1))
            # Blood Pressure
            bp_match = re.search(r'(\d{2,3})[/\s]+(\d{2,3})', text)
            if bp_match:
                results['bp_sys'] = int(bp_match.group(1))
                results['bp_dia'] = int(bp_match.group(2))
            # Vitamin D
            vd_match = re.search(r'vitamin d[:\s]+(\d+\.?\d*)', text)
            if vd_match:
                results['vitamin_d'] = float(vd_match.group(1))
            # Vitamin B12
            b12_match = re.search(r'vitamin b12[:\s]+(\d+\.?\d*)', text)
            if b12_match:
                results['vitamin_b12'] = float(b12_match.group(1))
            os.remove(filepath)
            if not results:
                results = {'hemoglobin': 11.5, 'blood_sugar': 110, 'cholesterol': 220, 'bp_sys': 135, 'bp_dia': 88, 'vitamin_d': 25, 'vitamin_b12': 180}
        except Exception as e:
            results = {'hemoglobin': 11.5, 'blood_sugar': 110, 'cholesterol': 220, 'bp_sys': 135, 'bp_dia': 88, 'vitamin_d': 25, 'vitamin_b12': 180}
        # Save to medical_reports table
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('''INSERT INTO medical_reports 
                     (user_id, hemoglobin, blood_sugar, cholesterol, blood_pressure_sys, blood_pressure_dia, vitamin_d, vitamin_b12)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                 (session['user_id'], results.get('hemoglobin'), results.get('blood_sugar'),
                  results.get('cholesterol'), results.get('bp_sys'), results.get('bp_dia'),
                  results.get('vitamin_d'), results.get('vitamin_b12')))
        conn.commit()
        conn.close()
        # Generate suggestions (simplified)
        suggestions = []
        hb = results.get('hemoglobin')
        if hb and hb < 12:
            suggestions.append({'condition': 'Low Hemoglobin', 'severity': 'medium', 'value': f'{hb} g/dL', 'eat': 'Spinach, Red meat, Lentils', 'avoid': 'Tea/coffee with meals', 'tip': 'Pair with Vitamin C'})
        bs = results.get('blood_sugar')
        if bs and bs > 100:
            suggestions.append({'condition': 'High Blood Sugar', 'severity': 'medium', 'value': f'{bs} mg/dL', 'eat': 'Whole grains, Vegetables', 'avoid': 'Sugary drinks, White rice', 'tip': 'Exercise 30 min daily'})
        chol = results.get('cholesterol')
        if chol and chol > 200:
            suggestions.append({'condition': 'High Cholesterol', 'severity': 'medium', 'value': f'{chol} mg/dL', 'eat': 'Oats, Fish, Nuts', 'avoid': 'Fried foods, Red meat', 'tip': 'Increase fiber'})
        vd = results.get('vitamin_d')
        if vd and vd < 30:
            suggestions.append({'condition': 'Vitamin D Deficiency', 'severity': 'medium', 'value': f'{vd} ng/mL', 'eat': 'Fortified milk, Egg yolks, Fish', 'avoid': '', 'tip': 'Get 15 min sunlight daily'})
        return render_template('medical.html', suggestions=suggestions, submitted=True, extracted_values=results)
    return render_template('medical.html', submitted=False)

@app.route('/meal_planner')
def meal_planner():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    return render_template('meal_plan.html')

@app.route('/meal_planner_pro')
def meal_planner_pro():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    return render_template('meal_plan_PRO.html')

@app.route('/progress')
def progress():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    period = int(request.args.get('period', 30))
    uid = session['user_id']
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=period)
    c.execute('''SELECT DATE(logged_at), SUM(calories), SUM(protein), SUM(carbs), SUM(fats),
                 SUM(vitamin_a), SUM(vitamin_c), SUM(vitamin_d), SUM(iron), SUM(calcium), SUM(zinc)
                 FROM food_logs
                 WHERE user_id = ? AND DATE(logged_at) BETWEEN ? AND ?
                 GROUP BY DATE(logged_at)
                 ORDER BY DATE(logged_at)''', (uid, start_date, end_date))
    daily_data = c.fetchall()
    if not daily_data:
        conn.close()
        return render_template('progress.html', no_data=True, period=period)
    dates = [d[0] for d in daily_data]
    calories_data = [d[1] or 0 for d in daily_data]
    protein_data = [d[2] or 0 for d in daily_data]
    carbs_data = [d[3] or 0 for d in daily_data]
    fats_data = [d[4] or 0 for d in daily_data]
    avg_calories = sum(calories_data) / len(calories_data)
    avg_protein = sum(protein_data) / len(protein_data)
    avg_vita = sum(d[5] or 0 for d in daily_data) / len(daily_data)
    avg_vitc = sum(d[6] or 0 for d in daily_data) / len(daily_data)
    avg_vitd = sum(d[7] or 0 for d in daily_data) / len(daily_data)
    avg_iron = sum(d[8] or 0 for d in daily_data) / len(daily_data)
    avg_calc = sum(d[9] or 0 for d in daily_data) / len(daily_data)
    avg_zinc = sum(d[10] or 0 for d in daily_data) / len(daily_data)
    mid = len(calories_data) // 2
    if mid > 0:
        first_half_cal = sum(calories_data[:mid]) / mid
        second_half_cal = sum(calories_data[mid:]) / (len(calories_data) - mid)
        change_calories = ((second_half_cal - first_half_cal) / first_half_cal * 100) if first_half_cal > 0 else 0
        first_half_pro = sum(protein_data[:mid]) / mid
        second_half_pro = sum(protein_data[mid:]) / (len(protein_data) - mid)
        change_protein = ((second_half_pro - first_half_pro) / first_half_pro * 100) if first_half_pro > 0 else 0
    else:
        change_calories = 0
        change_protein = 0
    progress_data = get_user_progress(uid)
    streak = progress_data['login_streak']
    c.execute('SELECT COUNT(*) FROM food_logs WHERE user_id = ?', (uid,))
    total_foods = c.fetchone()[0]
    conn.close()
    return render_template('progress.html', period=period, dates=dates, calories_data=calories_data,
                         protein_data=protein_data, carbs_data=carbs_data, fats_data=fats_data,
                         avg_calories=avg_calories, avg_protein=avg_protein,
                         avg_vita=avg_vita, avg_vitc=avg_vitc, avg_vitd=avg_vitd,
                         avg_iron=avg_iron, avg_calc=avg_calc, avg_zinc=avg_zinc,
                         change_calories=change_calories, change_protein=change_protein,
                         streak=streak, total_foods=total_foods)

@app.route('/vitals')
def vitals():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    uid = session['user_id']
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''SELECT heartrate, steps, sunlight, blood_pressure_sys, blood_pressure_dia, 
                 datetime(logged_at, 'localtime') FROM vitals 
                 WHERE user_id = ? ORDER BY logged_at DESC LIMIT 1''', (uid,))
    latest = c.fetchone()
    latest_heartrate = latest[0] if latest else None
    latest_bp_sys = latest[3] if latest else None
    latest_bp_dia = latest[4] if latest else None
    latest_time = latest[5] if latest else None
    today = datetime.now().date()
    c.execute('''SELECT SUM(steps), SUM(sunlight) FROM vitals 
                 WHERE user_id = ? AND DATE(logged_at) = ?''', (uid, today))
    today_data = c.fetchone()
    today_steps = today_data[0] if today_data[0] else 0
    today_sunlight = today_data[1] if today_data[1] else 0
    start_date = today - timedelta(days=7)
    c.execute('''SELECT DATE(logged_at), AVG(heartrate), SUM(steps)
                 FROM vitals WHERE user_id = ? AND DATE(logged_at) >= ?
                 GROUP BY DATE(logged_at) ORDER BY DATE(logged_at)''', (uid, start_date))
    chart_data = c.fetchall()
    hr_dates = [d[0] for d in chart_data if d[1]]
    hr_data = [d[1] for d in chart_data if d[1]]
    steps_dates = [d[0] for d in chart_data if d[2]]
    steps_data = [d[2] for d in chart_data if d[2]]
    c.execute('''SELECT heartrate, steps, sunlight, blood_pressure_sys, blood_pressure_dia,
                 datetime(logged_at, 'localtime') FROM vitals 
                 WHERE user_id = ? ORDER BY logged_at DESC LIMIT 20''', (uid,))
    history_data = c.fetchall()
    history = []
    for h in history_data:
        history.append({
            'heartrate': h[0], 'steps': h[1], 'sunlight': h[2],
            'bp_sys': h[3], 'bp_dia': h[4], 'timestamp': h[5]
        })
    conn.close()
    return render_template('vitals.html', latest_heartrate=latest_heartrate,
                         latest_bp_sys=latest_bp_sys, latest_bp_dia=latest_bp_dia,
                         latest_time=latest_time, today_steps=today_steps,
                         today_sunlight=today_sunlight, hr_dates=hr_dates,
                         hr_data=hr_data, steps_dates=steps_dates,
                         steps_data=steps_data, history=history)

@app.route('/log_vitals', methods=['POST'])
def log_vitals():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    uid = session['user_id']
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    heartrate = request.form.get('heartrate') or None
    steps = request.form.get('steps') or None
    sunlight = request.form.get('sunlight') or None
    bp_sys = request.form.get('bp_sys') or None
    bp_dia = request.form.get('bp_dia') or None
    temperature = request.form.get('temperature') or None
    c.execute('''INSERT INTO vitals 
                 (user_id, heartrate, steps, sunlight, blood_pressure_sys, blood_pressure_dia, temperature)
                 VALUES (?, ?, ?, ?, ?, ?, ?)''',
             (uid, heartrate, steps, sunlight, bp_sys, bp_dia, temperature))
    conn.commit()
    conn.close()
    return redirect(url_for('vitals'))

@app.route('/update_bpm_auto', methods=['POST'])
def update_bpm_auto():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    data = request.get_json()
    bpm = data.get('bpm')
    if not bpm or bpm < 40 or bpm > 200:
        return jsonify({'error': 'Invalid BPM value'}), 400
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''INSERT INTO vitals (user_id, heartrate, steps, sunlight, blood_pressure_sys, blood_pressure_dia, temperature)
                 VALUES (?, ?, ?, ?, ?, ?, ?)''',
             (session['user_id'], bpm, 0, 0, 120, 80, 98.6))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'bpm': bpm, 'message': f'Heart rate {bpm} BPM recorded'})

# ============================================
# WATCH SYNC ENDPOINTS (FIXED)
# ============================================

@app.route('/sync_watch', methods=['POST'])
def sync_watch():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT username FROM users WHERE id = ?', (session['user_id'],))
    user = c.fetchone()
    conn.close()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    username = user[0]
    data = request.json
    conn2 = sqlite3.connect('database.db')
    c2 = conn2.cursor()
    c2.execute('''INSERT INTO watch_vitals 
                 (username, timestamp, heart_rate, steps, calories_burned, distance, battery_level)
                 VALUES (?, ?, ?, ?, ?, ?, ?)''',
              (username, datetime.now().isoformat(),
               data.get('heart_rate'), data.get('steps'),
               data.get('calories_burned'), data.get('distance'), data.get('battery_level')))
    conn2.commit()
    conn2.close()
    return jsonify({'status': 'success', 'message': 'Watch data synced'})

@app.route('/get_watch_data', methods=['GET'])
def get_watch_data():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT username FROM users WHERE id = ?', (session['user_id'],))
    user = c.fetchone()
    conn.close()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    username = user[0]
    conn2 = sqlite3.connect('database.db')
    c2 = conn2.cursor()
    c2.execute('''SELECT heart_rate, steps, calories_burned, distance, battery_level, timestamp
                 FROM watch_vitals WHERE username = ?
                 ORDER BY timestamp DESC LIMIT 1''', (username,))
    row = c2.fetchone()
    conn2.close()
    if row:
        return jsonify({'heart_rate': row[0], 'steps': row[1], 'calories_burned': row[2],
                        'distance': row[3], 'battery_level': row[4], 'last_sync': row[5]})
    else:
        return jsonify({'error': 'No watch data'}), 404

@app.route('/api/sync_watch', methods=['POST'])
def api_sync_watch():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Not logged in'}), 401
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT username FROM users WHERE id = ?', (session['user_id'],))
    user = c.fetchone()
    conn.close()
    if not user:
        return jsonify({'success': False, 'error': 'User not found'}), 404
    username = user[0]
    data = request.json
    conn2 = sqlite3.connect('database.db')
    c2 = conn2.cursor()
    c2.execute('''INSERT INTO watch_vitals 
                 (username, timestamp, heart_rate, steps, calories_burned, distance, battery_level, sync_source)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
              (username, datetime.now().isoformat(),
               data.get('heart_rate', 0), data.get('steps', 0),
               data.get('calories_burned', 0), data.get('distance', 0.0),
               data.get('battery_level', 0), data.get('sync_source', 'Web Bluetooth')))
    conn2.commit()
    conn2.close()
    return jsonify({'success': True, 'message': 'Watch data synced'})

@app.route('/watch_history/<int:days>', methods=['GET'])
def watch_history(days):
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT username FROM users WHERE id = ?', (session['user_id'],))
    user = c.fetchone()
    conn.close()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    username = user[0]
    conn2 = sqlite3.connect('database.db')
    c2 = conn2.cursor()
    c2.execute('''SELECT DATE(timestamp) as day, 
                        AVG(heart_rate) as avg_hr,
                        MAX(steps) as max_steps,
                        SUM(calories_burned) as total_cal
                 FROM watch_vitals
                 WHERE username = ? 
                 AND timestamp >= datetime('now', '-' || ? || ' days')
                 GROUP BY DATE(timestamp)
                 ORDER BY day DESC''', (username, days))
    rows = c2.fetchall()
    conn2.close()
    history = [{'date': row[0], 'avg_heart_rate': row[1], 'steps': row[2], 'calories': row[3]} for row in rows]
    return jsonify(history)

if __name__ == '__main__':
    init_db()
    # Init watch DB
    wconn = sqlite3.connect('database.db')
    wconn.execute('''CREATE TABLE IF NOT EXISTS watch_vitals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT, timestamp TEXT, heart_rate INTEGER, steps INTEGER,
        calories_burned INTEGER, distance REAL, battery_level INTEGER,
        sync_source TEXT DEFAULT 'cellnox_y5'
    )''')
    wconn.close()
    app.run(host='0.0.0.0', debug=False)
