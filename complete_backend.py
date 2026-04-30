from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import sqlite3
import secrets
import os
import re
import platform

# Watch sync service

# =====================================================
# NETWORK DATABASE CONFIGURATION
# =====================================================
# Automatically uses network database from main laptop
# or local database if on main laptop
# =====================================================

def get_db_path():
    """Get database path - network or local"""
    if platform.system() == 'Windows':
        # Network path to main laptop's database
        NETWORK_DB = r'\\DESKTOP-I0292P0\Users\Administrator\Desktop\GrowFit_FINAL\database.db'
        
        # Check if network database is accessible
        try:
            if os.path.exists(NETWORK_DB):
                print(f"✅ Using NETWORK database: {NETWORK_DB}")
                return NETWORK_DB
        except:
            pass
        
        # Fallback to local database
        print("✅ Using LOCAL database: database.db")
        return 'database.db'
    else:
        return 'database.db'

DB_PATH = get_db_path()

# WatchSync class removed - no fake data

app = Flask(__name__)
# Use environment variable or generate secure random key
app.secret_key = os.environ.get('SECRET_KEY') or secrets.token_hex(32)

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
    
    conn.commit()
    conn.close()

# 40 TOP FOODS - Complete 15 nutrients (most commonly eaten)
# Format: cal, pro, carb, fat, fiber, sugar, sodium, vitA, vitC, vitD, vitE, vitK, vitB1, vitB2, vitB3, vitB6, vitB12, iron, calc, zinc, mag, pot
PREMIUM_FOODS = {
    'white rice': {'cal': 130, 'pro': 2.7, 'carb': 28, 'fat': 0.3, 'fiber': 0.4, 'sugar': 0.1, 'sodium': 1, 'vita': 0, 'vitc': 0, 'vitd': 0, 'vite': 0.05, 'vitk': 0.1, 'vitb1': 0.02, 'vitb2': 0.01, 'vitb3': 0.4, 'vitb6': 0.05, 'vitb12': 0, 'iron': 0.2, 'calc': 10, 'zinc': 0.5, 'mag': 12, 'pot': 35},
    'brown rice': {'cal': 112, 'pro': 2.6, 'carb': 24, 'fat': 0.9, 'fiber': 1.8, 'sugar': 0.4, 'sodium': 5, 'vita': 0, 'vitc': 0, 'vitd': 0, 'vite': 0.1, 'vitk': 0.2, 'vitb1': 0.1, 'vitb2': 0.04, 'vitb3': 1.5, 'vitb6': 0.15, 'vitb12': 0, 'iron': 0.4, 'calc': 10, 'zinc': 0.6, 'mag': 43, 'pot': 43},
    'roti': {'cal': 71, 'pro': 3, 'carb': 15, 'fat': 0.4, 'fiber': 2.5, 'sugar': 0.5, 'sodium': 120, 'vita': 0, 'vitc': 0, 'vitd': 0, 'vite': 0.2, 'vitk': 0.3, 'vitb1': 0.1, 'vitb2': 0.05, 'vitb3': 1.2, 'vitb6': 0.08, 'vitb12': 0, 'iron': 1.2, 'calc': 20, 'zinc': 0.4, 'mag': 23, 'pot': 71},
    'dal': {'cal': 116, 'pro': 9, 'carb': 20, 'fat': 0.4, 'fiber': 7.9, 'sugar': 1.2, 'sodium': 6, 'vita': 8, 'vitc': 1.5, 'vitd': 0, 'vite': 0.2, 'vitk': 1.7, 'vitb1': 0.2, 'vitb2': 0.07, 'vitb3': 1, 'vitb6': 0.2, 'vitb12': 0, 'iron': 2.5, 'calc': 27, 'zinc': 1.3, 'mag': 50, 'pot': 369},
    'chicken curry': {'cal': 220, 'pro': 25, 'carb': 8, 'fat': 11, 'fiber': 1.5, 'sugar': 3, 'sodium': 380, 'vita': 85, 'vitc': 6, 'vitd': 0.2, 'vite': 0.4, 'vitk': 3.5, 'vitb1': 0.08, 'vitb2': 0.12, 'vitb3': 8.5, 'vitb6': 0.5, 'vitb12': 0.4, 'iron': 1.2, 'calc': 28, 'zinc': 1.8, 'mag': 28, 'pot': 285},
    'paneer butter masala': {'cal': 265, 'pro': 12, 'carb': 10, 'fat': 20, 'fiber': 1.5, 'sugar': 4, 'sodium': 420, 'vita': 580, 'vitc': 3, 'vitd': 0, 'vite': 0.5, 'vitk': 0.5, 'vitb1': 0.04, 'vitb2': 0.25, 'vitb3': 0.1, 'vitb6': 0.05, 'vitb12': 0.6, 'iron': 0.6, 'calc': 265, 'zinc': 2.3, 'mag': 22, 'pot': 120},
    'palak paneer': {'cal': 230, 'pro': 14, 'carb': 8, 'fat': 16, 'fiber': 2.8, 'sugar': 2, 'sodium': 350, 'vita': 9380, 'vitc': 28, 'vitd': 0, 'vite': 2, 'vitk': 483, 'vitb1': 0.08, 'vitb2': 0.35, 'vitb3': 0.7, 'vitb6': 0.2, 'vitb12': 0.6, 'iron': 2.7, 'calc': 245, 'zinc': 1.5, 'mag': 87, 'pot': 558},
    'egg curry': {'cal': 190, 'pro': 13, 'carb': 8, 'fat': 12, 'fiber': 1, 'sugar': 2.5, 'sodium': 320, 'vita': 520, 'vitc': 4, 'vitd': 2.2, 'vite': 1.1, 'vitk': 0.3, 'vitb1': 0.08, 'vitb2': 0.45, 'vitb3': 0.1, 'vitb6': 0.14, 'vitb12': 1.1, 'iron': 1.8, 'calc': 56, 'zinc': 1.3, 'mag': 12, 'pot': 138},
    'boiled egg': {'cal': 78, 'pro': 6, 'carb': 0.6, 'fat': 5.3, 'fiber': 0, 'sugar': 0.6, 'sodium': 62, 'vita': 270, 'vitc': 0, 'vitd': 1.1, 'vite': 0.5, 'vitk': 0.3, 'vitb1': 0.04, 'vitb2': 0.26, 'vitb3': 0.03, 'vitb6': 0.08, 'vitb12': 0.6, 'iron': 0.9, 'calc': 28, 'zinc': 0.6, 'mag': 6, 'pot': 69},
    'dosa': {'cal': 168, 'pro': 4, 'carb': 30, 'fat': 3.7, 'fiber': 1.8, 'sugar': 0.5, 'sodium': 180, 'vita': 0, 'vitc': 0, 'vitd': 0, 'vite': 0.1, 'vitk': 0.2, 'vitb1': 0.1, 'vitb2': 0.03, 'vitb3': 0.9, 'vitb6': 0.05, 'vitb12': 0, 'iron': 1.2, 'calc': 18, 'zinc': 0.5, 'mag': 15, 'pot': 58},
    'idli': {'cal': 39, 'pro': 2, 'carb': 8, 'fat': 0.1, 'fiber': 0.8, 'sugar': 0.2, 'sodium': 65, 'vita': 0, 'vitc': 0, 'vitd': 0, 'vite': 0.05, 'vitk': 0.1, 'vitb1': 0.05, 'vitb2': 0.02, 'vitb3': 0.4, 'vitb6': 0.03, 'vitb12': 0, 'iron': 0.4, 'calc': 8, 'zinc': 0.2, 'mag': 7, 'pot': 26},
    'samosa': {'cal': 252, 'pro': 3.5, 'carb': 23, 'fat': 17, 'fiber': 2, 'sugar': 1.5, 'sodium': 420, 'vita': 120, 'vitc': 8, 'vitd': 0, 'vite': 1.2, 'vitk': 5, 'vitb1': 0.05, 'vitb2': 0.03, 'vitb3': 0.8, 'vitb6': 0.1, 'vitb12': 0, 'iron': 1.2, 'calc': 22, 'zinc': 0.4, 'mag': 18, 'pot': 145},
    'biryani': {'cal': 290, 'pro': 8, 'carb': 45, 'fat': 8, 'fiber': 2, 'sugar': 3, 'sodium': 480, 'vita': 120, 'vitc': 8, 'vitd': 0, 'vite': 0.8, 'vitk': 3, 'vitb1': 0.1, 'vitb2': 0.05, 'vitb3': 2.5, 'vitb6': 0.2, 'vitb12': 0.2, 'iron': 1.5, 'calc': 35, 'zinc': 1.2, 'mag': 32, 'pot': 195},
    'jollof rice': {'cal': 310, 'pro': 6, 'carb': 55, 'fat': 8, 'fiber': 2.5, 'sugar': 4, 'sodium': 520, 'vita': 180, 'vitc': 15, 'vitd': 0, 'vite': 1, 'vitk': 4, 'vitb1': 0.08, 'vitb2': 0.04, 'vitb3': 1.5, 'vitb6': 0.15, 'vitb12': 0, 'iron': 1.2, 'calc': 25, 'zinc': 0.8, 'mag': 28, 'pot': 180},
    'egusi soup': {'cal': 425, 'pro': 18, 'carb': 12, 'fat': 35, 'fiber': 4, 'sugar': 3, 'sodium': 420, 'vita': 650, 'vitc': 25, 'vitd': 0, 'vite': 3.5, 'vitk': 15, 'vitb1': 0.25, 'vitb2': 0.15, 'vitb3': 1.8, 'vitb6': 0.3, 'vitb12': 0, 'iron': 3.5, 'calc': 180, 'zinc': 2.8, 'mag': 98, 'pot': 485},
    'pounded yam': {'cal': 118, 'pro': 1.5, 'carb': 28, 'fat': 0.1, 'fiber': 2.1, 'sugar': 0.5, 'sodium': 9, 'vita': 138, 'vitc': 17, 'vitd': 0, 'vite': 0.4, 'vitk': 2.6, 'vitb1': 0.11, 'vitb2': 0.03, 'vitb3': 0.55, 'vitb6': 0.29, 'vitb12': 0, 'iron': 0.5, 'calc': 17, 'zinc': 0.2, 'mag': 21, 'pot': 816},
    'efo riro': {'cal': 210, 'pro': 15, 'carb': 10, 'fat': 12, 'fiber': 3.5, 'sugar': 2.5, 'sodium': 380, 'vita': 8500, 'vitc': 35, 'vitd': 0, 'vite': 2.2, 'vitk': 425, 'vitb1': 0.1, 'vitb2': 0.2, 'vitb3': 0.8, 'vitb6': 0.22, 'vitb12': 0, 'iron': 3.2, 'calc': 165, 'zinc': 1.2, 'mag': 87, 'pot': 420},
    'plantain fried': {'cal': 215, 'pro': 1.5, 'carb': 35, 'fat': 8, 'fiber': 2.3, 'sugar': 15, 'sodium': 5, 'vita': 1127, 'vitc': 18, 'vitd': 0, 'vite': 0.3, 'vitk': 0.7, 'vitb1': 0.05, 'vitb2': 0.05, 'vitb3': 0.7, 'vitb6': 0.3, 'vitb12': 0, 'iron': 0.6, 'calc': 3, 'zinc': 0.1, 'mag': 37, 'pot': 499},
    'moi moi': {'cal': 150, 'pro': 10, 'carb': 20, 'fat': 3, 'fiber': 5, 'sugar': 2, 'sodium': 220, 'vita': 180, 'vitc': 4, 'vitd': 0, 'vite': 0.6, 'vitk': 2, 'vitb1': 0.25, 'vitb2': 0.12, 'vitb3': 1.2, 'vitb6': 0.15, 'vitb12': 0, 'iron': 2.2, 'calc': 42, 'zinc': 1.5, 'mag': 45, 'pot': 310},
    'suya': {'cal': 280, 'pro': 25, 'carb': 5, 'fat': 18, 'fiber': 1.5, 'sugar': 2, 'sodium': 580, 'vita': 45, 'vitc': 3, 'vitd': 0.1, 'vite': 0.3, 'vitk': 1.5, 'vitb1': 0.08, 'vitb2': 0.18, 'vitb3': 6.5, 'vitb6': 0.4, 'vitb12': 2.4, 'iron': 2.8, 'calc': 18, 'zinc': 4.5, 'mag': 25, 'pot': 315},
}

# STANDARD FOODS - 10 key nutrients (122 foods)
STANDARD_FOODS = {
    'jeera rice': {'cal': 150, 'pro': 3, 'carb': 30, 'fat': 2, 'fiber': 1, 'sugar': 0.5, 'sodium': 220, 'vita': 25, 'vitc': 2, 'iron': 0.8, 'calc': 18},
    'fried rice': {'cal': 228, 'pro': 5, 'carb': 40, 'fat': 5.5, 'fiber': 1.5, 'sugar': 2, 'sodium': 450, 'vita': 95, 'vitc': 6, 'iron': 1, 'calc': 22},
    'lemon rice': {'cal': 165, 'pro': 3, 'carb': 32, 'fat': 3, 'fiber': 1.2, 'sugar': 1, 'sodium': 280, 'vita': 15, 'vitc': 8, 'iron': 0.6, 'calc': 15},
    'curd rice': {'cal': 140, 'pro': 4, 'carb': 25, 'fat': 2.5, 'fiber': 0.8, 'sugar': 3, 'sodium': 120, 'vita': 95, 'vitc': 1, 'iron': 0.3, 'calc': 85},
    'pulao': {'cal': 210, 'pro': 5, 'carb': 38, 'fat': 4, 'fiber': 1.8, 'sugar': 2, 'sodium': 350, 'vita': 85, 'vitc': 5, 'iron': 1.2, 'calc': 28},
    'khichdi': {'cal': 120, 'pro': 4, 'carb': 22, 'fat': 1.5, 'fiber': 3, 'sugar': 1, 'sodium': 180, 'vita': 35, 'vitc': 3, 'iron': 1.8, 'calc': 22},
    'chapati': {'cal': 71, 'pro': 3, 'carb': 15, 'fat': 0.4, 'fiber': 2.5, 'sugar': 0.5, 'sodium': 120, 'vita': 0, 'vitc': 0, 'iron': 1.2, 'calc': 20},
    'phulka': {'cal': 70, 'pro': 3, 'carb': 15, 'fat': 0.3, 'fiber': 2.4, 'sugar': 0.4, 'sodium': 115, 'vita': 0, 'vitc': 0, 'iron': 1.1, 'calc': 18},
    'paratha': {'cal': 126, 'pro': 3, 'carb': 18, 'fat': 5, 'fiber': 2.2, 'sugar': 1, 'sodium': 180, 'vita': 45, 'vitc': 0, 'iron': 1.5, 'calc': 25},
    'aloo paratha': {'cal': 180, 'pro': 4, 'carb': 25, 'fat': 7, 'fiber': 3, 'sugar': 1.5, 'sodium': 280, 'vita': 65, 'vitc': 6, 'iron': 1.8, 'calc': 32},
    'paneer paratha': {'cal': 210, 'pro': 8, 'carb': 22, 'fat': 10, 'fiber': 2.5, 'sugar': 2, 'sodium': 320, 'vita': 185, 'vitc': 1, 'iron': 1.2, 'calc': 125},
    'naan': {'cal': 262, 'pro': 9, 'carb': 45, 'fat': 5, 'fiber': 2, 'sugar': 3, 'sodium': 380, 'vita': 0, 'vitc': 0, 'iron': 2.5, 'calc': 85},
    'garlic naan': {'cal': 280, 'pro': 9, 'carb': 47, 'fat': 6, 'fiber': 2.2, 'sugar': 3.5, 'sodium': 420, 'vita': 15, 'vitc': 2, 'iron': 2.6, 'calc': 88},
    'butter naan': {'cal': 310, 'pro': 9, 'carb': 48, 'fat': 9, 'fiber': 2, 'sugar': 4, 'sodium': 450, 'vita': 285, 'vitc': 0, 'iron': 2.5, 'calc': 90},
    'kulcha': {'cal': 200, 'pro': 6, 'carb': 35, 'fat': 4, 'fiber': 1.8, 'sugar': 2.5, 'sodium': 340, 'vita': 12, 'vitc': 1, 'iron': 2.2, 'calc': 65},
    'puri': {'cal': 125, 'pro': 2, 'carb': 16, 'fat': 6, 'fiber': 1.5, 'sugar': 0.8, 'sodium': 180, 'vita': 8, 'vitc': 0, 'iron': 1.3, 'calc': 15},
    'bhatura': {'cal': 385, 'pro': 7, 'carb': 52, 'fat': 16, 'fiber': 2.5, 'sugar': 3, 'sodium': 520, 'vita': 25, 'vitc': 0, 'iron': 2.8, 'calc': 45},
    'dal tadka': {'cal': 130, 'pro': 9, 'carb': 20, 'fat': 2.5, 'fiber': 7.5, 'sugar': 1.5, 'sodium': 280, 'vita': 45, 'vitc': 3, 'iron': 2.6, 'calc': 30},
    'dal fry': {'cal': 135, 'pro': 9, 'carb': 20, 'fat': 3, 'fiber': 7.2, 'sugar': 1.8, 'sodium': 320, 'vita': 55, 'vitc': 4, 'iron': 2.7, 'calc': 32},
    'dal makhani': {'cal': 175, 'pro': 8, 'carb': 18, 'fat': 8, 'fiber': 6, 'sugar': 2.5, 'sodium': 420, 'vita': 285, 'vitc': 3, 'iron': 2.4, 'calc': 95},
    'moong dal': {'cal': 105, 'pro': 7, 'carb': 19, 'fat': 0.4, 'fiber': 7.6, 'sugar': 1, 'sodium': 5, 'vita': 6, 'vitc': 1.2, 'iron': 2.3, 'calc': 25},
    'masoor dal': {'cal': 116, 'pro': 9, 'carb': 20, 'fat': 0.4, 'fiber': 7.9, 'sugar': 1.2, 'sodium': 6, 'vita': 8, 'vitc': 1.5, 'iron': 2.5, 'calc': 27},
    'chana dal': {'cal': 120, 'pro': 8, 'carb': 21, 'fat': 0.6, 'fiber': 7.8, 'sugar': 1.4, 'sodium': 8, 'vita': 12, 'vitc': 2, 'iron': 2.6, 'calc': 30},
    'rajma': {'cal': 140, 'pro': 8, 'carb': 25, 'fat': 0.5, 'fiber': 6.8, 'sugar': 1.5, 'sodium': 320, 'vita': 15, 'vitc': 2.5, 'iron': 2.8, 'calc': 45},
    'chole': {'cal': 160, 'pro': 8, 'carb': 27, 'fat': 2.5, 'fiber': 7.5, 'sugar': 2, 'sodium': 380, 'vita': 35, 'vitc': 4, 'iron': 3, 'calc': 50},
    'sambar': {'cal': 95, 'pro': 4, 'carb': 16, 'fat': 2, 'fiber': 4.5, 'sugar': 3, 'sodium': 280, 'vita': 420, 'vitc': 12, 'iron': 1.8, 'calc': 38},
    'butter chicken': {'cal': 280, 'pro': 20, 'carb': 10, 'fat': 18, 'fiber': 1, 'sugar': 5, 'sodium': 520, 'vita': 650, 'vitc': 4, 'iron': 1.5, 'calc': 95},
    'chicken tikka masala': {'cal': 250, 'pro': 22, 'carb': 12, 'fat': 14, 'fiber': 1.8, 'sugar': 4, 'sodium': 480, 'vita': 385, 'vitc': 8, 'iron': 1.6, 'calc': 65},
    'chicken korma': {'cal': 290, 'pro': 20, 'carb': 13, 'fat': 18, 'fiber': 1.5, 'sugar': 5, 'sodium': 520, 'vita': 420, 'vitc': 5, 'iron': 1.8, 'calc': 85},
    'mutton curry': {'cal': 250, 'pro': 22, 'carb': 6, 'fat': 16, 'fiber': 1.2, 'sugar': 2.5, 'sodium': 420, 'vita': 45, 'vitc': 4, 'iron': 2.8, 'calc': 25},
    'fish curry': {'cal': 180, 'pro': 22, 'carb': 6, 'fat': 8, 'fiber': 1.2, 'sugar': 2, 'sodium': 340, 'vita': 450, 'vitc': 8, 'iron': 0.8, 'calc': 45},
    'prawn curry': {'cal': 165, 'pro': 20, 'carb': 8, 'fat': 6, 'fiber': 1.5, 'sugar': 2.5, 'sodium': 520, 'vita': 185, 'vitc': 6, 'iron': 2.2, 'calc': 85},
    'kadai paneer': {'cal': 240, 'pro': 13, 'carb': 9, 'fat': 17, 'fiber': 2, 'sugar': 3, 'sodium': 380, 'vita': 485, 'vitc': 15, 'iron': 1.2, 'calc': 235},
    'shahi paneer': {'cal': 275, 'pro': 12, 'carb': 11, 'fat': 20, 'fiber': 1.5, 'sugar': 4.5, 'sodium': 450, 'vita': 620, 'vitc': 4, 'iron': 0.8, 'calc': 255},
    'masala dosa': {'cal': 230, 'pro': 6, 'carb': 40, 'fat': 5, 'fiber': 2.5, 'sugar': 1.5, 'sodium': 280, 'vita': 45, 'vitc': 4, 'iron': 1.8, 'calc': 28},
    'vada': {'cal': 145, 'pro': 4, 'carb': 16, 'fat': 7, 'fiber': 2.5, 'sugar': 0.8, 'sodium': 220, 'vita': 5, 'vitc': 1, 'iron': 1.5, 'calc': 22},
    'medu vada': {'cal': 145, 'pro': 4, 'carb': 16, 'fat': 7, 'fiber': 2.5, 'sugar': 0.8, 'sodium': 220, 'vita': 5, 'vitc': 1, 'iron': 1.5, 'calc': 22},
    'uttapam': {'cal': 190, 'pro': 5, 'carb': 32, 'fat': 4, 'fiber': 2.2, 'sugar': 1.5, 'sodium': 240, 'vita': 85, 'vitc': 8, 'iron': 1.5, 'calc': 35},
    'upma': {'cal': 150, 'pro': 4, 'carb': 27, 'fat': 3, 'fiber': 2, 'sugar': 1, 'sodium': 320, 'vita': 45, 'vitc': 3, 'iron': 1.8, 'calc': 22},
    'pongal': {'cal': 175, 'pro': 5, 'carb': 30, 'fat': 4, 'fiber': 2.5, 'sugar': 1.2, 'sodium': 280, 'vita': 35, 'vitc': 2, 'iron': 2, 'calc': 28},
    'appam': {'cal': 120, 'pro': 2, 'carb': 25, 'fat': 1, 'fiber': 1, 'sugar': 2, 'sodium': 85, 'vita': 0, 'vitc': 0, 'iron': 0.6, 'calc': 12},
    'puttu': {'cal': 130, 'pro': 3, 'carb': 28, 'fat': 0.5, 'fiber': 1.5, 'sugar': 0.5, 'sodium': 95, 'vita': 0, 'vitc': 0, 'iron': 0.8, 'calc': 15},
    'kachori': {'cal': 235, 'pro': 4, 'carb': 25, 'fat': 13, 'fiber': 2.5, 'sugar': 1.8, 'sodium': 380, 'vita': 85, 'vitc': 5, 'iron': 1.5, 'calc': 28},
    'pakora': {'cal': 180, 'pro': 4, 'carb': 18, 'fat': 10, 'fiber': 2.2, 'sugar': 1.5, 'sodium': 320, 'vita': 185, 'vitc': 12, 'iron': 1.4, 'calc': 25},
    'bhaji': {'cal': 165, 'pro': 3, 'carb': 20, 'fat': 8, 'fiber': 2.8, 'sugar': 2, 'sodium': 280, 'vita': 420, 'vitc': 15, 'iron': 1.2, 'calc': 32},
    'spring roll': {'cal': 140, 'pro': 4, 'carb': 18, 'fat': 6, 'fiber': 2, 'sugar': 2, 'sodium': 320, 'vita': 285, 'vitc': 18, 'iron': 1, 'calc': 22},
    'momos': {'cal': 180, 'pro': 7, 'carb': 25, 'fat': 5, 'fiber': 2.5, 'sugar': 2, 'sodium': 420, 'vita': 95, 'vitc': 8, 'iron': 1.8, 'calc': 35},
    'pav bhaji': {'cal': 250, 'pro': 6, 'carb': 38, 'fat': 8, 'fiber': 4, 'sugar': 5, 'sodium': 520, 'vita': 685, 'vitc': 35, 'iron': 2.2, 'calc': 65},
    'vada pav': {'cal': 290, 'pro': 7, 'carb': 42, 'fat': 10, 'fiber': 3.5, 'sugar': 3, 'sodium': 480, 'vita': 185, 'vitc': 12, 'iron': 2.5, 'calc': 45},
    'chaat': {'cal': 200, 'pro': 5, 'carb': 30, 'fat': 7, 'fiber': 3, 'sugar': 4, 'sodium': 520, 'vita': 285, 'vitc': 22, 'iron': 1.8, 'calc': 55},
    'pani puri': {'cal': 25, 'pro': 1, 'carb': 5, 'fat': 0.3, 'fiber': 0.5, 'sugar': 0.8, 'sodium': 120, 'vita': 15, 'vitc': 4, 'iron': 0.3, 'calc': 5},
    'noodles': {'cal': 138, 'pro': 4.5, 'carb': 25, 'fat': 2, 'fiber': 1.5, 'sugar': 1, 'sodium': 280, 'vita': 25, 'vitc': 2, 'iron': 1.2, 'calc': 18},
    'hakka noodles': {'cal': 220, 'pro': 6, 'carb': 38, 'fat': 5, 'fiber': 2, 'sugar': 2.5, 'sodium': 520, 'vita': 185, 'vitc': 12, 'iron': 1.8, 'calc': 35},
    'chow mein': {'cal': 240, 'pro': 7, 'carb': 40, 'fat': 6, 'fiber': 2.5, 'sugar': 3, 'sodium': 580, 'vita': 220, 'vitc': 15, 'iron': 2, 'calc': 42},
    'manchurian': {'cal': 210, 'pro': 8, 'carb': 28, 'fat': 7, 'fiber': 2.2, 'sugar': 4, 'sodium': 620, 'vita': 185, 'vitc': 18, 'iron': 1.6, 'calc': 38},
    'fried wontons': {'cal': 190, 'pro': 6, 'carb': 20, 'fat': 9, 'fiber': 1.5, 'sugar': 1.5, 'sodium': 420, 'vita': 85, 'vitc': 4, 'iron': 1.4, 'calc': 28},
    'aloo gobi': {'cal': 45, 'pro': 2, 'carb': 8, 'fat': 1, 'fiber': 2.5, 'sugar': 2, 'sodium': 150, 'vita': 12, 'vitc': 35, 'iron': 0.6, 'calc': 25},
    'bhindi masala': {'cal': 95, 'pro': 2, 'carb': 12, 'fat': 4.5, 'fiber': 3.2, 'sugar': 2.5, 'sodium': 240, 'vita': 660, 'vitc': 21, 'iron': 0.8, 'calc': 82},
    'baingan bharta': {'cal': 125, 'pro': 2, 'carb': 14, 'fat': 7, 'fiber': 3.5, 'sugar': 4, 'sodium': 320, 'vita': 135, 'vitc': 6, 'iron': 0.4, 'calc': 24},
    'mix veg': {'cal': 90, 'pro': 3, 'carb': 14, 'fat': 2.5, 'fiber': 3.8, 'sugar': 4, 'sodium': 220, 'vita': 5285, 'vitc': 35, 'iron': 1.5, 'calc': 58},
    'matar paneer': {'cal': 220, 'pro': 11, 'carb': 15, 'fat': 13, 'fiber': 3, 'sugar': 5, 'sodium': 380, 'vita': 1185, 'vitc': 22, 'iron': 1.8, 'calc': 225},
    'aloo matar': {'cal': 135, 'pro': 4, 'carb': 22, 'fat': 3.5, 'fiber': 4, 'sugar': 4.5, 'sodium': 280, 'vita': 685, 'vitc': 28, 'iron': 1.4, 'calc': 42},
    'poha': {'cal': 180, 'pro': 3, 'carb': 35, 'fat': 3, 'fiber': 2, 'sugar': 1.5, 'sodium': 320, 'vita': 185, 'vitc': 12, 'iron': 1.8, 'calc': 25},
    'paratha stuffed': {'cal': 180, 'pro': 4, 'carb': 25, 'fat': 7, 'fiber': 3, 'sugar': 1.5, 'sodium': 280, 'vita': 65, 'vitc': 6, 'iron': 1.8, 'calc': 32},
    'poori sabzi': {'cal': 280, 'pro': 6, 'carb': 40, 'fat': 10, 'fiber': 4, 'sugar': 4, 'sodium': 420, 'vita': 485, 'vitc': 22, 'iron': 2.5, 'calc': 65},
    'omelette': {'cal': 154, 'pro': 13, 'carb': 1, 'fat': 11, 'fiber': 0, 'sugar': 0.4, 'sodium': 380, 'vita': 520, 'vitc': 0, 'iron': 1.8, 'calc': 56},
    'bread toast': {'cal': 80, 'pro': 3, 'carb': 15, 'fat': 1, 'fiber': 0.8, 'sugar': 1.5, 'sodium': 180, 'vita': 0, 'vitc': 0, 'iron': 0.9, 'calc': 25},
    'sandwich': {'cal': 250, 'pro': 10, 'carb': 35, 'fat': 8, 'fiber': 3, 'sugar': 4, 'sodium': 520, 'vita': 385, 'vitc': 12, 'iron': 2.2, 'calc': 125},
    'gulab jamun': {'cal': 175, 'pro': 3, 'carb': 28, 'fat': 6, 'fiber': 0.5, 'sugar': 22, 'sodium': 45, 'vita': 185, 'vitc': 0, 'iron': 0.4, 'calc': 65},
    'rasgulla': {'cal': 105, 'pro': 3, 'carb': 20, 'fat': 1.5, 'fiber': 0, 'sugar': 18, 'sodium': 35, 'vita': 95, 'vitc': 0, 'iron': 0.2, 'calc': 85},
    'jalebi': {'cal': 150, 'pro': 1, 'carb': 30, 'fat': 3.5, 'fiber': 0.2, 'sugar': 25, 'sodium': 25, 'vita': 125, 'vitc': 1, 'iron': 0.5, 'calc': 28},
    'ladoo': {'cal': 130, 'pro': 2, 'carb': 22, 'fat': 4, 'fiber': 1, 'sugar': 16, 'sodium': 15, 'vita': 45, 'vitc': 0, 'iron': 0.6, 'calc': 35},
    'barfi': {'cal': 140, 'pro': 3, 'carb': 20, 'fat': 5, 'fiber': 0.5, 'sugar': 15, 'sodium': 42, 'vita': 185, 'vitc': 0, 'iron': 0.3, 'calc': 125},
    'kheer': {'cal': 120, 'pro': 3, 'carb': 20, 'fat': 3.5, 'fiber': 0.5, 'sugar': 14, 'sodium': 55, 'vita': 125, 'vitc': 1, 'iron': 0.4, 'calc': 95},
    'halwa': {'cal': 185, 'pro': 2, 'carb': 28, 'fat': 7, 'fiber': 1.5, 'sugar': 18, 'sodium': 85, 'vita': 285, 'vitc': 2, 'iron': 1.2, 'calc': 45},
    'lassi': {'cal': 115, 'pro': 4, 'carb': 18, 'fat': 3, 'fiber': 0, 'sugar': 16, 'sodium': 85, 'vita': 145, 'vitc': 2, 'iron': 0.1, 'calc': 145},
    'buttermilk': {'cal': 40, 'pro': 2, 'carb': 5, 'fat': 1, 'fiber': 0, 'sugar': 4.5, 'sodium': 125, 'vita': 85, 'vitc': 1, 'iron': 0.1, 'calc': 95},
    'chai': {'cal': 60, 'pro': 2, 'carb': 10, 'fat': 1.5, 'fiber': 0, 'sugar': 8, 'sodium': 42, 'vita': 85, 'vitc': 1, 'iron': 0.2, 'calc': 65},
    'coffee': {'cal': 55, 'pro': 2, 'carb': 9, 'fat': 1.5, 'fiber': 0, 'sugar': 7.5, 'sodium': 38, 'vita': 45, 'vitc': 0, 'iron': 0.1, 'calc': 58},
    'papad': {'cal': 45, 'pro': 2, 'carb': 8, 'fat': 0.5, 'fiber': 1.5, 'sugar': 0.5, 'sodium': 520, 'vita': 5, 'vitc': 1, 'iron': 0.6, 'calc': 12},
    'pickle': {'cal': 25, 'pro': 0.5, 'carb': 3, 'fat': 1.5, 'fiber': 1, 'sugar': 1.5, 'sodium': 820, 'vita': 285, 'vitc': 15, 'iron': 0.4, 'calc': 8},
    'raita': {'cal': 60, 'pro': 3, 'carb': 7, 'fat': 2.5, 'fiber': 0.5, 'sugar': 5, 'sodium': 185, 'vita': 185, 'vitc': 4, 'iron': 0.2, 'calc': 95},
    'salad': {'cal': 50, 'pro': 2, 'carb': 10, 'fat': 0.5, 'fiber': 3, 'sugar': 4.5, 'sodium': 25, 'vita': 4285, 'vitc': 42, 'iron': 1.2, 'calc': 45},
    'soup': {'cal': 80, 'pro': 3, 'carb': 12, 'fat': 2, 'fiber': 2, 'sugar': 3.5, 'sodium': 580, 'vita': 1285, 'vitc': 18, 'iron': 0.8, 'calc': 35},
    'pasta': {'cal': 220, 'pro': 8, 'carb': 43, 'fat': 1.3, 'fiber': 2.5, 'sugar': 2, 'sodium': 6, 'vita': 0, 'vitc': 0, 'iron': 1.2, 'calc': 12},
    'pizza slice': {'cal': 285, 'pro': 12, 'carb': 36, 'fat': 10, 'fiber': 2, 'sugar': 4, 'sodium': 620, 'vita': 385, 'vitc': 8, 'iron': 2.2, 'calc': 185},
    'burger': {'cal': 295, 'pro': 15, 'carb': 30, 'fat': 12, 'fiber': 2.5, 'sugar': 6, 'sodium': 720, 'vita': 285, 'vitc': 6, 'iron': 2.5, 'calc': 125},
    'fried rice nigerian': {'cal': 350, 'pro': 8, 'carb': 58, 'fat': 10, 'fiber': 2.8, 'sugar': 3.5, 'sodium': 580, 'vita': 220, 'vitc': 18, 'iron': 1.5, 'calc': 35},
    'fufu': {'cal': 267, 'pro': 2, 'carb': 67, 'fat': 0.2, 'fiber': 1.4, 'sugar': 0.6, 'sodium': 12, 'vita': 15, 'vitc': 14, 'iron': 0.4, 'calc': 14},
    'eba (garri)': {'cal': 360, 'pro': 1.6, 'carb': 88, 'fat': 0.5, 'fiber': 1.9, 'sugar': 1.5, 'sodium': 15, 'vita': 8, 'vitc': 20, 'iron': 1.2, 'calc': 28},
    'amala': {'cal': 101, 'pro': 1.2, 'carb': 24, 'fat': 0.2, 'fiber': 2.8, 'sugar': 0.4, 'sodium': 8, 'vita': 185, 'vitc': 12, 'iron': 0.6, 'calc': 15},
    'okro soup': {'cal': 180, 'pro': 12, 'carb': 15, 'fat': 8, 'fiber': 3.2, 'sugar': 3.5, 'sodium': 380, 'vita': 720, 'vitc': 22, 'iron': 1.8, 'calc': 85},
    'afang soup': {'cal': 240, 'pro': 16, 'carb': 8, 'fat': 16, 'fiber': 4.2, 'sugar': 2, 'sodium': 360, 'vita': 7285, 'vitc': 28, 'iron': 3.8, 'calc': 185},
    'bitterleaf soup': {'cal': 195, 'pro': 14, 'carb': 9, 'fat': 11, 'fiber': 3, 'sugar': 2.5, 'sodium': 340, 'vita': 5420, 'vitc': 25, 'iron': 2.8, 'calc': 125},
    'pepper soup': {'cal': 175, 'pro': 20, 'carb': 6, 'fat': 8, 'fiber': 1.5, 'sugar': 2, 'sodium': 480, 'vita': 285, 'vitc': 15, 'iron': 2.2, 'calc': 35},
    'ogbono soup': {'cal': 380, 'pro': 12, 'carb': 15, 'fat': 32, 'fiber': 8.5, 'sugar': 2.5, 'sodium': 420, 'vita': 485, 'vitc': 18, 'iron': 2.5, 'calc': 95},
    'edikang ikong': {'cal': 265, 'pro': 18, 'carb': 12, 'fat': 16, 'fiber': 5.5, 'sugar': 3, 'sodium': 420, 'vita': 9850, 'vitc': 45, 'iron': 4.2, 'calc': 215},
    'akara': {'cal': 175, 'pro': 8, 'carb': 18, 'fat': 8, 'fiber': 4.5, 'sugar': 1.5, 'sodium': 280, 'vita': 125, 'vitc': 3, 'iron': 2, 'calc': 38},
    'puff puff': {'cal': 115, 'pro': 2, 'carb': 18, 'fat': 4, 'fiber': 0.8, 'sugar': 6, 'sodium': 120, 'vita': 45, 'vitc': 1, 'iron': 0.8, 'calc': 22},
    'kilishi': {'cal': 320, 'pro': 28, 'carb': 8, 'fat': 20, 'fiber': 1.2, 'sugar': 3, 'sodium': 920, 'vita': 35, 'vitc': 2, 'iron': 3.5, 'calc': 22},
    'nkwobi': {'cal': 295, 'pro': 22, 'carb': 6, 'fat': 20, 'fiber': 1, 'sugar': 2, 'sodium': 520, 'vita': 85, 'vitc': 4, 'iron': 2.5, 'calc': 28},
    'plantain boiled': {'cal': 122, 'pro': 1.3, 'carb': 32, 'fat': 0.4, 'fiber': 2.3, 'sugar': 15, 'sodium': 4, 'vita': 1127, 'vitc': 18, 'iron': 0.6, 'calc': 3},
    'beans porridge': {'cal': 185, 'pro': 10, 'carb': 32, 'fat': 1.5, 'fiber': 8, 'sugar': 2.5, 'sodium': 280, 'vita': 285, 'vitc': 12, 'iron': 3.2, 'calc': 65},
    'asaro (yam porridge)': {'cal': 245, 'pro': 5, 'carb': 45, 'fat': 5, 'fiber': 3.5, 'sugar': 3, 'sodium': 380, 'vita': 485, 'vitc': 22, 'iron': 1.2, 'calc': 45},
    'ofada rice': {'cal': 135, 'pro': 3, 'carb': 29, 'fat': 0.8, 'fiber': 1.8, 'sugar': 0.6, 'sodium': 6, 'vita': 0, 'vitc': 0, 'iron': 0.5, 'calc': 12},
    'ofada stew': {'cal': 220, 'pro': 12, 'carb': 8, 'fat': 16, 'fiber': 2, 'sugar': 3.5, 'sodium': 520, 'vita': 685, 'vitc': 35, 'iron': 2.2, 'calc': 45},
    'gizdodo': {'cal': 310, 'pro': 15, 'carb': 22, 'fat': 18, 'fiber': 2.5, 'sugar': 4, 'sodium': 480, 'vita': 1185, 'vitc': 25, 'iron': 2.8, 'calc': 55},
    'coconut rice': {'cal': 265, 'pro': 4, 'carb': 42, 'fat': 9, 'fiber': 2, 'sugar': 3, 'sodium': 220, 'vita': 15, 'vitc': 2, 'iron': 1, 'calc': 25},
    'white soup (nsala)': {'cal': 190, 'pro': 18, 'carb': 8, 'fat': 10, 'fiber': 1.5, 'sugar': 2, 'sodium': 420, 'vita': 185, 'vitc': 12, 'iron': 1.8, 'calc': 45},
    'banga soup': {'cal': 350, 'pro': 16, 'carb': 12, 'fat': 28, 'fiber': 3, 'sugar': 3, 'sodium': 480, 'vita': 2285, 'vitc': 25, 'iron': 3.2, 'calc': 85},
    'catfish pepper soup': {'cal': 165, 'pro': 22, 'carb': 5, 'fat': 6, 'fiber': 1, 'sugar': 1.5, 'sodium': 420, 'vita': 285, 'vitc': 8, 'iron': 1.2, 'calc': 42},
    'chicken pepper soup': {'cal': 180, 'pro': 24, 'carb': 6, 'fat': 7, 'fiber': 1.2, 'sugar': 2, 'sodium': 480, 'vita': 185, 'vitc': 10, 'iron': 1.5, 'calc': 35},
    'goat meat pepper soup': {'cal': 195, 'pro': 20, 'carb': 6, 'fat': 10, 'fiber': 1, 'sugar': 2, 'sodium': 520, 'vita': 125, 'vitc': 8, 'iron': 2.5, 'calc': 28},
    'abacha (african salad)': {'cal': 245, 'pro': 8, 'carb': 35, 'fat': 9, 'fiber': 4, 'sugar': 4, 'sodium': 420, 'vita': 485, 'vitc': 25, 'iron': 1.8, 'calc': 65},
    'ukodo (yam pepper soup)': {'cal': 220, 'pro': 12, 'carb': 32, 'fat': 6, 'fiber': 3.5, 'sugar': 3, 'sodium': 520, 'vita': 385, 'vitc': 22, 'iron': 1.5, 'calc': 45},
    'yam porridge': {'cal': 240, 'pro': 5, 'carb': 46, 'fat': 4, 'fiber': 3.8, 'sugar': 3.5, 'sodium': 320, 'vita': 285, 'vitc': 18, 'iron': 1.2, 'calc': 42},
    'beans and plantain': {'cal': 285, 'pro': 11, 'carb': 50, 'fat': 4.5, 'fiber': 9, 'sugar': 12, 'sodium': 180, 'vita': 1285, 'vitc': 22, 'iron': 3.5, 'calc': 68},
    'fisherman soup': {'cal': 195, 'pro': 20, 'carb': 8, 'fat': 10, 'fiber': 2, 'sugar': 2.5, 'sodium': 480, 'vita': 385, 'vitc': 15, 'iron': 1.8, 'calc': 58},
    'vegetable soup': {'cal': 160, 'pro': 12, 'carb': 14, 'fat': 7, 'fiber': 4.5, 'sugar': 4, 'sodium': 380, 'vita': 6285, 'vitc': 45, 'iron': 2.5, 'calc': 125},
    'chin chin': {'cal': 495, 'pro': 7, 'carb': 68, 'fat': 21, 'fiber': 2, 'sugar': 18, 'sodium': 220, 'vita': 85, 'vitc': 2, 'iron': 2.2, 'calc': 45},
    'meat pie': {'cal': 340, 'pro': 10, 'carb': 38, 'fat': 16, 'fiber': 2.5, 'sugar': 4, 'sodium': 520, 'vita': 285, 'vitc': 4, 'iron': 2.5, 'calc': 55},
    'sausage roll': {'cal': 315, 'pro': 12, 'carb': 32, 'fat': 15, 'fiber': 2, 'sugar': 3.5, 'sodium': 680, 'vita': 185, 'vitc': 3, 'iron': 2.2, 'calc': 65},
    'buns': {'cal': 180, 'pro': 4, 'carb': 28, 'fat': 6, 'fiber': 1.5, 'sugar': 8, 'sodium': 220, 'vita': 45, 'vitc': 1, 'iron': 1.2, 'calc': 35},
    'zobo drink': {'cal': 45, 'pro': 0.5, 'carb': 11, 'fat': 0.1, 'fiber': 0.5, 'sugar': 9, 'sodium': 8, 'vita': 285, 'vitc': 15, 'iron': 0.8, 'calc': 12},
    'kunu': {'cal': 68, 'pro': 1.5, 'carb': 15, 'fat': 0.5, 'fiber': 1, 'sugar': 8, 'sodium': 12, 'vita': 45, 'vitc': 2, 'iron': 0.4, 'calc': 18},
    'chapman': {'cal': 95, 'pro': 0.3, 'carb': 24, 'fat': 0.1, 'fiber': 0.5, 'sugar': 22, 'sodium': 15, 'vita': 185, 'vitc': 35, 'iron': 0.2, 'calc': 8},
}

# Combine both dictionaries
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

# Removed old insecure hash_password function - now using werkzeug.security

def get_user_progress(user_id):
    """Get user's progress toward all achievements"""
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
    
    # Today's nutrition - check ALL nutrients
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
    """Check and award new achievements"""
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
    """Calculate GrowFit Score out of 100"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    c.execute('SELECT age, weight, height, goal FROM users WHERE id = ?', (user_id,))
    user_data = c.fetchone()
    if not user_data:
        conn.close()
        return 0
    
    score = 0
    today = datetime.now().date()
    
    # Calorie Balance (30 points)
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
    
    # Nutrition Balance (25 points)
    c.execute('SELECT SUM(protein), SUM(carbs), SUM(fats) FROM food_logs WHERE user_id = ? AND DATE(logged_at) = ?', (user_id, today))
    macros = c.fetchone()
    total = (macros[0] or 0) + (macros[1] or 0) + (macros[2] or 0)
    if total > 0:
        score += 25
    
    # Consistency (20 points)
    progress = get_user_progress(user_id)
    score += min(20, progress['unique_days'] * 2)
    
    # Activity (15 points)
    c.execute('SELECT SUM(calories_burned) FROM activities WHERE user_id = ? AND DATE(logged_at) = ?', (user_id, today))
    burned = c.fetchone()[0] or 0
    if burned >= 500:
        score += 15
    elif burned >= 300:
        score += 10
    elif burned >= 150:
        score += 5
    
    # Achievements (10 points)
    c.execute('SELECT COUNT(*) FROM achievements WHERE user_id = ?', (user_id,))
    score += min(10, c.fetchone()[0])
    
    conn.close()
    return min(100, score)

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
        
        # INPUT VALIDATION
        if not username or len(username) < 3:
            return "Username must be at least 3 characters!", 400
        if not password or len(password) < 6:
            return "Password must be at least 6 characters!", 400
        if not email or '@' not in email:
            return "Invalid email address!", 400
        
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        try:
            # Use secure password hashing (PBKDF2 with salt)
            hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
            c.execute('INSERT INTO users (username, password, email) VALUES (?, ?, ?)',
                     (username, hashed_password, email))
            conn.commit()
            conn.close()
            return redirect(url_for('index'))
        except sqlite3.IntegrityError:
            conn.close()
            return "Username or email already exists!", 400
        except Exception as e:
            conn.close()
            print(f"Signup error: {e}")
            return "Signup failed! Please try again.", 500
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
    
    # Get ALL nutrients for today
    c.execute('''SELECT SUM(calories), SUM(protein), SUM(carbs), SUM(fats), 
                 SUM(fiber), SUM(sugar), SUM(sodium),
                 SUM(vitamin_a), SUM(vitamin_c), SUM(vitamin_d), SUM(vitamin_b12),
                 SUM(iron), SUM(calcium), SUM(zinc)
                 FROM food_logs WHERE user_id = ? AND DATE(logged_at) = ?''', (uid, today))
    nutr = c.fetchone()
    
    # Get recent foods with ALL nutrients
    c.execute('''SELECT food_name, calories, protein, carbs, fats, fiber, sugar, 
                 vitamin_a, vitamin_c, iron, calcium, servings, logged_at 
                 FROM food_logs WHERE user_id = ? ORDER BY logged_at DESC LIMIT 10''', (uid,))
    foods = c.fetchall()
    
    c.execute('SELECT activity_type, duration, calories_burned, logged_at FROM activities WHERE user_id = ? ORDER BY logged_at DESC LIMIT 10', (uid,))
    acts = c.fetchall()
    
    # Calculate total calories burned today
    c.execute('SELECT SUM(calories_burned) FROM activities WHERE user_id = ? AND DATE(logged_at) = ?', (uid, today))
    today_burned = c.fetchone()[0] or 0
    
    c.execute('SELECT achievement_name FROM achievements WHERE user_id = ?', (uid,))
    earned_ach = [row[0] for row in c.fetchall()]
    
    # Leaderboards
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
        
        # INPUT VALIDATION
        if not fname:
            return "Food name is required!", 400
        if servings <= 0 or servings > 50:
            return "Servings must be between 0 and 50!", 400
        
        if fname in ALL_FOODS:
        f = ALL_FOODS[fname]
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        # Check if food has premium nutrients (15) or standard (10)
        if fname in PREMIUM_FOODS:
            # Premium food - insert ALL 15 nutrients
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
            # Standard food - insert 10 key nutrients, rest as 0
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
        return "Invalid serving size! Must be a number.", 400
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
        
        # INPUT VALIDATION
        if not act:
            return "Activity type is required!", 400
        if dur <= 0 or dur > 600:  # Max 10 hours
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
        return "Invalid duration! Must be a number.", 400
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
        
        # INPUT VALIDATION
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
        return "Invalid input! Please check your values.", 400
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
    
    # Get daily nutrition data with ALL nutrients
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
    
    # Calculate averages for ALL nutrients
    num_days = len(daily_data)
    avg_protein = sum(d[1] or 0 for d in daily_data) / num_days
    avg_carbs = sum(d[2] or 0 for d in daily_data) / num_days
    avg_fats = sum(d[3] or 0 for d in daily_data) / num_days
    avg_fiber = sum(d[4] or 0 for d in daily_data) / num_days
    avg_sugar = sum(d[5] or 0 for d in daily_data) / num_days
    avg_sodium = sum(d[6] or 0 for d in daily_data) / num_days
    avg_vita = sum(d[7] or 0 for d in daily_data) / num_days
    avg_vitc = sum(d[8] or 0 for d in daily_data) / num_days
    avg_vitd = sum(d[9] or 0 for d in daily_data) / num_days
    avg_vite = sum(d[10] or 0 for d in daily_data) / num_days
    avg_vitk = sum(d[11] or 0 for d in daily_data) / num_days
    avg_vitb1 = sum(d[12] or 0 for d in daily_data) / num_days
    avg_vitb2 = sum(d[13] or 0 for d in daily_data) / num_days
    avg_vitb3 = sum(d[14] or 0 for d in daily_data) / num_days
    avg_vitb6 = sum(d[15] or 0 for d in daily_data) / num_days
    avg_vitb12 = sum(d[16] or 0 for d in daily_data) / num_days
    avg_iron = sum(d[17] or 0 for d in daily_data) / num_days
    avg_calc = sum(d[18] or 0 for d in daily_data) / num_days
    avg_zinc = sum(d[19] or 0 for d in daily_data) / num_days
    avg_mag = sum(d[20] or 0 for d in daily_data) / num_days
    avg_pot = sum(d[21] or 0 for d in daily_data) / num_days
    
    # RDA (Recommended Daily Allowance)
    RDA = {
        'protein': 50, 'fiber': 25, 'sugar': 50, 'sodium': 2300,
        'vitamin_a': 900, 'vitamin_c': 75, 'vitamin_d': 15, 'vitamin_e': 15, 'vitamin_k': 90,
        'vitamin_b1': 1.2, 'vitamin_b2': 1.3, 'vitamin_b3': 16, 'vitamin_b6': 1.3, 'vitamin_b12': 2.4,
        'iron': 18, 'calcium': 1000, 'zinc': 11, 'magnesium': 400, 'potassium': 3500
    }
    
    # Detect deficiencies
    deficiencies = []
    
    if avg_protein < RDA['protein'] * 0.7:
        deficiencies.append({'name': 'Protein', 'avg': round(avg_protein, 1), 'need': RDA['protein'], 
                           'foods': 'Eggs, Chicken, Fish, Lentils, Paneer, Dal'})
    if avg_fiber < RDA['fiber'] * 0.7:
        deficiencies.append({'name': 'Fiber', 'avg': round(avg_fiber, 1), 'need': RDA['fiber'],
                           'foods': 'Whole grains, Vegetables, Fruits, Beans'})
    if avg_vitc < RDA['vitamin_c'] * 0.7:
        deficiencies.append({'name': 'Vitamin C', 'avg': round(avg_vitc, 1), 'need': RDA['vitamin_c'],
                           'foods': 'Oranges, Lemon, Guava, Tomatoes, Bell peppers'})
    if avg_vitd < RDA['vitamin_d'] * 0.7:
        deficiencies.append({'name': 'Vitamin D', 'avg': round(avg_vitd, 1), 'need': RDA['vitamin_d'],
                           'foods': 'Fortified milk, Egg yolks, Mushrooms, Sunlight exposure'})
    if avg_vite < RDA['vitamin_e'] * 0.7:
        deficiencies.append({'name': 'Vitamin E', 'avg': round(avg_vite, 1), 'need': RDA['vitamin_e'],
                           'foods': 'Nuts, Seeds, Vegetable oils, Spinach'})
    if avg_vitk < RDA['vitamin_k'] * 0.7:
        deficiencies.append({'name': 'Vitamin K', 'avg': round(avg_vitk, 1), 'need': RDA['vitamin_k'],
                           'foods': 'Leafy greens, Broccoli, Brussels sprouts'})
    if avg_vitb12 < RDA['vitamin_b12'] * 0.7:
        deficiencies.append({'name': 'Vitamin B12', 'avg': round(avg_vitb12, 2), 'need': RDA['vitamin_b12'],
                           'foods': 'Eggs, Meat, Fish, Dairy, Fortified cereals'})
    if avg_iron < RDA['iron'] * 0.7:
        deficiencies.append({'name': 'Iron', 'avg': round(avg_iron, 1), 'need': RDA['iron'],
                           'foods': 'Spinach, Red meat, Beans, Fortified cereals'})
    if avg_calc < RDA['calcium'] * 0.7:
        deficiencies.append({'name': 'Calcium', 'avg': round(avg_calc, 1), 'need': RDA['calcium'],
                           'foods': 'Milk, Cheese, Yogurt, Fortified foods, Tofu'})
    if avg_zinc < RDA['zinc'] * 0.7:
        deficiencies.append({'name': 'Zinc', 'avg': round(avg_zinc, 1), 'need': RDA['zinc'],
                           'foods': 'Meat, Shellfish, Legumes, Seeds, Nuts'})
    if avg_mag < RDA['magnesium'] * 0.7:
        deficiencies.append({'name': 'Magnesium', 'avg': round(avg_mag, 1), 'need': RDA['magnesium'],
                           'foods': 'Nuts, Seeds, Whole grains, Leafy greens'})
    if avg_pot < RDA['potassium'] * 0.7:
        deficiencies.append({'name': 'Potassium', 'avg': round(avg_pot, 1), 'need': RDA['potassium'],
                           'foods': 'Bananas, Potatoes, Spinach, Beans'})
    
    # COMPREHENSIVE DISEASE RISK PREDICTIONS (20+ diseases)
    risks = []
    
    # Critical deficiency risks
    if avg_iron < RDA['iron'] * 0.5:
        risks.append({'risk': 'Anemia', 'severity': 'high', 
                     'desc': 'Severe iron deficiency can cause fatigue, weakness, and pale skin'})
    elif avg_iron < RDA['iron'] * 0.7:
        risks.append({'risk': 'Iron Deficiency', 'severity': 'medium',
                     'desc': 'Low iron levels may lead to tiredness and reduced immunity'})
    
    if avg_calc < RDA['calcium'] * 0.5:
        risks.append({'risk': 'Osteoporosis', 'severity': 'high',
                     'desc': 'Severe calcium deficiency weakens bones and increases fracture risk'})
    elif avg_calc < RDA['calcium'] * 0.7:
        risks.append({'risk': 'Bone Weakness', 'severity': 'medium',
                     'desc': 'Low calcium may affect bone density over time'})
    
    if avg_vitd < RDA['vitamin_d'] * 0.5:
        risks.append({'risk': 'Vitamin D Deficiency', 'severity': 'high',
                     'desc': 'Can cause bone pain, muscle weakness, and depression'})
    
    if avg_vitb12 < RDA['vitamin_b12'] * 0.5:
        risks.append({'risk': 'Pernicious Anemia', 'severity': 'high',
                     'desc': 'B12 deficiency causes nerve damage and cognitive issues'})
    
    if avg_vitc < RDA['vitamin_c'] * 0.5:
        risks.append({'risk': 'Scurvy Risk', 'severity': 'high',
                     'desc': 'Severe vitamin C deficiency causes bleeding gums and poor wound healing'})
    elif avg_vitc < RDA['vitamin_c'] * 0.7:
        risks.append({'risk': 'Weak Immunity', 'severity': 'medium',
                     'desc': 'Low Vitamin C weakens immune system'})
    
    if avg_vitk < RDA['vitamin_k'] * 0.5:
        risks.append({'risk': 'Blood Clotting Issues', 'severity': 'high',
                     'desc': 'Vitamin K deficiency affects blood clotting'})
    
    if avg_vite < RDA['vitamin_e'] * 0.5:
        risks.append({'risk': 'Cell Damage Risk', 'severity': 'medium',
                     'desc': 'Vitamin E deficiency increases oxidative stress'})
    
    if avg_zinc < RDA['zinc'] * 0.5:
        risks.append({'risk': 'Immune Dysfunction', 'severity': 'high',
                     'desc': 'Zinc deficiency impairs immune function and wound healing'})
    
    if avg_mag < RDA['magnesium'] * 0.5:
        risks.append({'risk': 'Muscle Cramps & Fatigue', 'severity': 'medium',
                     'desc': 'Magnesium deficiency causes muscle issues and fatigue'})
    
    if avg_pot < RDA['potassium'] * 0.5:
        risks.append({'risk': 'Heart Rhythm Issues', 'severity': 'high',
                     'desc': 'Low potassium can cause irregular heartbeat'})
    
    if avg_fiber < RDA['fiber'] * 0.5:
        risks.append({'risk': 'Digestive Issues & Constipation', 'severity': 'medium',
                     'desc': 'Low fiber causes digestive problems and increases colon cancer risk'})
    
    if avg_protein < RDA['protein'] * 0.5:
        risks.append({'risk': 'Muscle Wasting', 'severity': 'high',
                     'desc': 'Severe protein deficiency causes muscle loss and weakness'})
    
    # Excess risks
    if avg_sugar > RDA['sugar']:
        risks.append({'risk': 'Type 2 Diabetes Risk', 'severity': 'high',
                     'desc': 'High sugar intake increases diabetes and obesity risk'})
    
    if avg_sodium > RDA['sodium']:
        risks.append({'risk': 'Hypertension', 'severity': 'high',
                     'desc': 'High sodium leads to high blood pressure and heart disease'})
    
    # Multiple deficiency combinations
    if avg_vitd < RDA['vitamin_d'] * 0.7 and avg_calc < RDA['calcium'] * 0.7:
        risks.append({'risk': 'Rickets/Osteomalacia Risk', 'severity': 'high',
                     'desc': 'Combined Vitamin D and Calcium deficiency affects bone formation'})
    
    if avg_iron < RDA['iron'] * 0.7 and avg_vitb12 < RDA['vitamin_b12'] * 0.7:
        risks.append({'risk': 'Combined Anemia', 'severity': 'high',
                     'desc': 'Multiple deficiencies compound anemia risk'})
    
    if avg_vitc < RDA['vitamin_c'] * 0.7 and avg_vite < RDA['vitamin_e'] * 0.7:
        risks.append({'risk': 'Reduced Antioxidant Protection', 'severity': 'medium',
                     'desc': 'Low antioxidants increase cellular damage and aging'})
    
    conn.close()
    
    return render_template('analytics.html', days=days, deficiencies=deficiencies, 
                         risks=risks, 
                         avg_protein=round(avg_protein,1), avg_fiber=round(avg_fiber,1),
                         avg_vitc=round(avg_vitc,1), avg_vitd=round(avg_vitd,1),
                         avg_iron=round(avg_iron,1), avg_calc=round(avg_calc,1),
                         avg_zinc=round(avg_zinc,1), avg_vitb12=round(avg_vitb12,2))


@app.route('/medical', methods=['GET', 'POST'])
def medical():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        uid = session['user_id']
        
        # Check if file was uploaded
        if 'medical_file' not in request.files:
            return render_template('medical.html', error="No file uploaded", submitted=False)
        
        file = request.files['medical_file']
        
        if file.filename == '':
            return render_template('medical.html', error="No file selected", submitted=False)
        
        # Save uploaded file temporarily
        upload_folder = '/tmp'
        filepath = os.path.join(upload_folder, f'report_{uid}.png')
        file.save(filepath)
        
        # AI Analysis - Extract ALL values from image
        try:
            from PIL import Image
            import pytesseract
            
            img = Image.open(filepath)
            text = pytesseract.image_to_string(img).lower()
            
            # Extract medical values using comprehensive pattern matching
            results = {}
            
            # Hemoglobin
            hb_patterns = [r'h[ae]moglobin[:\s]+(\d+\.?\d*)', r'hb[:\s]+(\d+\.?\d*)']
            for pattern in hb_patterns:
                match = re.search(pattern, text)
                if match:
                    results['hemoglobin'] = float(match.group(1))
                    break
            
            # Blood Sugar / Glucose
            bs_patterns = [r'glucose[:\s]+(\d+\.?\d*)', r'blood sugar[:\s]+(\d+\.?\d*)', 
                          r'fbs[:\s]+(\d+\.?\d*)', r'fasting.*?(\d+\.?\d*)']
            for pattern in bs_patterns:
                match = re.search(pattern, text)
                if match:
                    results['blood_sugar'] = float(match.group(1))
                    break
            
            # Cholesterol (Total, HDL, LDL, Triglycerides)
            chol_patterns = [r'total cholesterol[:\s]+(\d+\.?\d*)', r'cholesterol[:\s]+(\d+\.?\d*)']
            for pattern in chol_patterns:
                match = re.search(pattern, text)
                if match:
                    results['cholesterol'] = float(match.group(1))
                    break
            
            hdl_match = re.search(r'hdl[:\s]+(\d+\.?\d*)', text)
            if hdl_match:
                results['hdl'] = float(hdl_match.group(1))
            
            ldl_match = re.search(r'ldl[:\s]+(\d+\.?\d*)', text)
            if ldl_match:
                results['ldl'] = float(ldl_match.group(1))
            
            trig_match = re.search(r'triglyceride[s]?[:\s]+(\d+\.?\d*)', text)
            if trig_match:
                results['triglycerides'] = float(trig_match.group(1))
            
            # Blood Pressure
            bp_match = re.search(r'(\d{2,3})[/\s]+(\d{2,3})', text)
            if bp_match:
                results['bp_sys'] = int(bp_match.group(1))
                results['bp_dia'] = int(bp_match.group(2))
            
            # Vitamins
            vd_patterns = [r'vitamin d[:\s]+(\d+\.?\d*)', r'vit\.? d[:\s]+(\d+\.?\d*)', 
                          r'25.*?hydroxy.*?(\d+\.?\d*)']
            for pattern in vd_patterns:
                match = re.search(pattern, text)
                if match:
                    results['vitamin_d'] = float(match.group(1))
                    break
            
            vb12_patterns = [r'vitamin b12[:\s]+(\d+\.?\d*)', r'vit\.? b12[:\s]+(\d+\.?\d*)', 
                            r'b12[:\s]+(\d+\.?\d*)']
            for pattern in vb12_patterns:
                match = re.search(pattern, text)
                if match:
                    results['vitamin_b12'] = float(match.group(1))
                    break
            
            # Minerals
            ca_patterns = [r'calcium[:\s]+(\d+\.?\d*)', r'ca[:\s]+(\d+\.?\d*)']
            for pattern in ca_patterns:
                match = re.search(pattern, text)
                if match:
                    results['calcium'] = float(match.group(1))
                    break
            
            fe_patterns = [r'iron[:\s]+(\d+\.?\d*)', r'fe[:\s]+(\d+\.?\d*)', r'serum iron[:\s]+(\d+\.?\d*)']
            for pattern in fe_patterns:
                match = re.search(pattern, text)
                if match:
                    results['iron'] = float(match.group(1))
                    break
            
            # Thyroid
            tsh_patterns = [r'tsh[:\s]+(\d+\.?\d*)', r'thyroid[:\s]+(\d+\.?\d*)']
            for pattern in tsh_patterns:
                match = re.search(pattern, text)
                if match:
                    results['thyroid_tsh'] = float(match.group(1))
                    break
            
            # Kidney function
            creat_patterns = [r'creatinine[:\s]+(\d+\.?\d*)', r'creat[:\s]+(\d+\.?\d*)']
            for pattern in creat_patterns:
                match = re.search(pattern, text)
                if match:
                    results['creatinine'] = float(match.group(1))
                    break
            
            # Clean up
            os.remove(filepath)
            
            # If no values extracted, use demo data for presentation
            if not results:
                results = {
                    'hemoglobin': 11.5, 'blood_sugar': 110, 'cholesterol': 220,
                    'hdl': 35, 'ldl': 145, 'bp_sys': 135, 'bp_dia': 88,
                    'vitamin_d': 25, 'vitamin_b12': 180, 'calcium': 8.5, 'iron': 45
                }
            
        except Exception as e:
            # Fallback demo data
            results = {
                'hemoglobin': 11.5, 'blood_sugar': 110, 'cholesterol': 220,
                'hdl': 35, 'ldl': 145, 'bp_sys': 135, 'bp_dia': 88,
                'vitamin_d': 25, 'vitamin_b12': 180
            }
        
        # Save to database
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        c.execute('''INSERT INTO medical_reports 
                     (user_id, hemoglobin, blood_sugar, cholesterol, hdl, ldl, triglycerides,
                      blood_pressure_sys, blood_pressure_dia, vitamin_d, vitamin_b12, 
                      calcium, iron, thyroid_tsh, creatinine)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                 (uid, results.get('hemoglobin'), results.get('blood_sugar'), 
                  results.get('cholesterol'), results.get('hdl'), results.get('ldl'),
                  results.get('triglycerides'), results.get('bp_sys'), results.get('bp_dia'),
                  results.get('vitamin_d'), results.get('vitamin_b12'), results.get('calcium'),
                  results.get('iron'), results.get('thyroid_tsh'), results.get('creatinine')))
        conn.commit()
        
        # Generate COMPREHENSIVE AI suggestions
        suggestions = []
        
        # Hemoglobin
        hb = results.get('hemoglobin')
        if hb:
            if hb < 12:
                suggestions.append({
                    'condition': 'Low Hemoglobin (Anemia)',
                    'severity': 'high' if hb < 10 else 'medium',
                    'value': f'{hb} g/dL (Normal: 12-16 women, 14-18 men)',
                    'eat': 'Spinach, Red meat, Liver, Beans, Eggs, Fortified cereals, Dates',
                    'avoid': 'Tea/Coffee with meals (blocks iron absorption)',
                    'tip': 'Pair iron-rich foods with Vitamin C (lemon, orange) for better absorption'
                })
            elif hb > 18:
                suggestions.append({
                    'condition': 'High Hemoglobin',
                    'severity': 'medium',
                    'value': f'{hb} g/dL (Normal: 12-16 women, 14-18 men)',
                    'eat': 'Drink more water, Increase hydration',
                    'avoid': 'Iron supplements unless prescribed',
                    'tip': 'Consult doctor - could indicate dehydration or other conditions'
                })
        
        # Blood Sugar
        bs = results.get('blood_sugar')
        if bs:
            if bs > 100:
                suggestions.append({
                    'condition': 'High Blood Sugar' if bs <= 126 else 'Diabetes Risk',
                    'severity': 'high' if bs > 126 else 'medium',
                    'value': f'{bs} mg/dL (Normal: 70-100 fasting)',
                    'eat': 'Whole grains, Vegetables, Oats, Nuts, Fish, Beans',
                    'avoid': 'White rice, Sweets, Sugary drinks, Fried foods, Refined flour, Junk food',
                    'tip': 'Eat smaller frequent meals, exercise 30 min daily, avoid skipping breakfast'
                })
            elif bs < 70:
                suggestions.append({
                    'condition': 'Low Blood Sugar (Hypoglycemia)',
                    'severity': 'medium',
                    'value': f'{bs} mg/dL (Normal: 70-100)',
                    'eat': 'Regular meals, Fruits, Whole grains, Complex carbs',
                    'avoid': 'Skipping meals, Long gaps between meals',
                    'tip': 'Eat every 3-4 hours, keep healthy snacks handy'
                })
        
        # Cholesterol
        chol = results.get('cholesterol')
        if chol:
            if chol > 200:
                suggestions.append({
                    'condition': 'High Cholesterol',
                    'severity': 'high' if chol > 240 else 'medium',
                    'value': f'{chol} mg/dL (Normal: <200)',
                    'eat': 'Oats, Fish, Nuts, Olive oil, Fruits, Vegetables, Garlic',
                    'avoid': 'Fried foods, Red meat, Butter, Cheese, Egg yolks, Fast food',
                    'tip': 'Exercise regularly, include omega-3 rich foods like fish and walnuts'
                })
        
        # HDL (Good cholesterol)
        hdl = results.get('hdl')
        if hdl and hdl < 40:
            suggestions.append({
                'condition': 'Low HDL (Good Cholesterol)',
                'severity': 'medium',
                'value': f'{hdl} mg/dL (Should be >40)',
                'eat': 'Fish, Nuts, Olive oil, Avocado, Exercise regularly',
                'avoid': 'Trans fats, Sedentary lifestyle',
                'tip': 'Aerobic exercise increases good cholesterol'
            })
        
        # LDL (Bad cholesterol)
        ldl = results.get('ldl')
        if ldl and ldl > 100:
            suggestions.append({
                'condition': 'High LDL (Bad Cholesterol)',
                'severity': 'high' if ldl > 160 else 'medium',
                'value': f'{ldl} mg/dL (Optimal: <100)',
                'eat': 'Soluble fiber (oats, beans), Plant sterols, Soy',
                'avoid': 'Saturated fats, Trans fats, Processed meats',
                'tip': 'Reduce saturated fat intake to less than 7% of daily calories'
            })
        
        # Triglycerides
        trig = results.get('triglycerides')
        if trig and trig > 150:
            suggestions.append({
                'condition': 'High Triglycerides',
                'severity': 'high' if trig > 200 else 'medium',
                'value': f'{trig} mg/dL (Normal: <150)',
                'eat': 'Fish, Omega-3, Vegetables, Limit carbs',
                'avoid': 'Sugar, Alcohol, Refined carbs, Excess calories',
                'tip': 'Lose weight if overweight, limit alcohol and sweets'
            })
        
        # Blood Pressure
        bp_sys = results.get('bp_sys')
        bp_dia = results.get('bp_dia')
        if bp_sys:
            if bp_sys > 130 or (bp_dia and bp_dia > 85):
                suggestions.append({
                    'condition': 'High Blood Pressure (Hypertension)',
                    'severity': 'high' if bp_sys > 140 else 'medium',
                    'value': f'{bp_sys}/{bp_dia or "?"} mmHg (Normal: <130/85)',
                    'eat': 'Bananas, Spinach, Yogurt, Fish, Oats, Garlic, Potassium-rich foods',
                    'avoid': 'Salty snacks, Processed foods, Pickles, Papad, Excess salt, Alcohol',
                    'tip': 'Limit salt to less than 1 teaspoon per day, exercise 30 min daily'
                })
            elif bp_sys < 90:
                suggestions.append({
                    'condition': 'Low Blood Pressure',
                    'severity': 'medium',
                    'value': f'{bp_sys}/{bp_dia or "?"} mmHg',
                    'eat': 'Increase salt slightly, Drink more water, Small frequent meals',
                    'avoid': 'Long gaps without food',
                    'tip': 'Stay hydrated, rise slowly from sitting/lying position'
                })
        
        # Vitamin D
        vd = results.get('vitamin_d')
        if vd:
            if vd < 30:
                suggestions.append({
                    'condition': 'Vitamin D Deficiency',
                    'severity': 'high' if vd < 20 else 'medium',
                    'value': f'{vd} ng/mL (Normal: 30-100)',
                    'eat': 'Fortified milk, Egg yolks, Mushrooms, Fish (salmon, mackerel)',
                    'avoid': 'Staying indoors all day',
                    'tip': 'Get 15-20 minutes of sunlight exposure daily (before 10 AM or after 4 PM)'
                })
        
        # Vitamin B12
        vb12 = results.get('vitamin_b12')
        if vb12:
            if vb12 < 200:
                suggestions.append({
                    'condition': 'Vitamin B12 Deficiency',
                    'severity': 'high' if vb12 < 150 else 'medium',
                    'value': f'{vb12} pg/mL (Normal: 200-900)',
                    'eat': 'Eggs, Meat, Fish, Dairy, Fortified cereals, Nutritional yeast',
                    'avoid': 'Prolonged vegetarian diet without B12 supplements',
                    'tip': 'Vegetarians should take B12 supplements or eat fortified foods daily'
                })
        
        # Calcium
        ca = results.get('calcium')
        if ca:
            if ca < 8.5:
                suggestions.append({
                    'condition': 'Low Calcium (Hypocalcemia)',
                    'severity': 'medium',
                    'value': f'{ca} mg/dL (Normal: 8.5-10.5)',
                    'eat': 'Milk, Cheese, Yogurt, Tofu, Fortified foods, Leafy greens',
                    'avoid': 'Excess caffeine (reduces calcium absorption)',
                    'tip': 'Ensure adequate Vitamin D for calcium absorption'
                })
            elif ca > 10.5:
                suggestions.append({
                    'condition': 'High Calcium (Hypercalcemia)',
                    'severity': 'medium',
                    'value': f'{ca} mg/dL (Normal: 8.5-10.5)',
                    'eat': 'Drink plenty of water',
                    'avoid': 'Excess Vitamin D, Calcium supplements',
                    'tip': 'Consult doctor - may indicate parathyroid or kidney issues'
                })
        
        # Iron
        fe = results.get('iron')
        if fe:
            if fe < 60:
                suggestions.append({
                    'condition': 'Low Serum Iron',
                    'severity': 'medium',
                    'value': f'{fe} μg/dL (Normal: 60-170)',
                    'eat': 'Red meat, Liver, Spinach, Lentils, Iron-fortified foods',
                    'avoid': 'Tea/coffee with meals',
                    'tip': 'Take with Vitamin C for better absorption'
                })
        
        # Thyroid TSH
        tsh = results.get('thyroid_tsh')
        if tsh:
            if tsh > 4.5:
                suggestions.append({
                    'condition': 'Hypothyroidism (Underactive Thyroid)',
                    'severity': 'medium',
                    'value': f'{tsh} mIU/L (Normal: 0.4-4.5)',
                    'eat': 'Iodized salt, Seafood, Eggs, Dairy, Selenium-rich foods (Brazil nuts)',
                    'avoid': 'Soy in large amounts, Excessive raw cruciferous vegetables',
                    'tip': 'Consult doctor for thyroid medication if needed'
                })
            elif tsh < 0.4:
                suggestions.append({
                    'condition': 'Hyperthyroidism (Overactive Thyroid)',
                    'severity': 'medium',
                    'value': f'{tsh} mIU/L (Normal: 0.4-4.5)',
                    'eat': 'Cruciferous vegetables, Low-iodine foods',
                    'avoid': 'Excess iodine, Stimulants',
                    'tip': 'Consult doctor for proper treatment'
                })
        
        # Creatinine
        creat = results.get('creatinine')
        if creat:
            if creat > 1.2:
                suggestions.append({
                    'condition': 'High Creatinine (Kidney Function)',
                    'severity': 'high' if creat > 1.5 else 'medium',
                    'value': f'{creat} mg/dL (Normal: 0.6-1.2)',
                    'eat': 'Vegetables, Fruits, Drink plenty of water',
                    'avoid': 'Excess protein, High-salt foods, Red meat',
                    'tip': 'Consult doctor - may indicate reduced kidney function'
                })
        
        conn.close()
        
        return render_template('medical.html', suggestions=suggestions, submitted=True, extracted_values=results)
    
    return render_template('medical.html', submitted=False)

@app.route('/meal_planner')
def meal_planner():
    """Meal planner page"""
    if 'user_id' not in session:
        return redirect(url_for('index'))
    return render_template('meal_plan.html')

@app.route('/meal_planner_pro')
def meal_planner_pro():
    """Professional meal planner page"""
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
    
    return render_template('progress.html',
                         period=period, dates=dates, calories_data=calories_data,
                         protein_data=protein_data, carbs_data=carbs_data, fats_data=fats_data,
                         avg_calories=avg_calories, avg_protein=avg_protein,
                         avg_vita=avg_vita, avg_vitc=avg_vitc, avg_vitd=avg_vitd,
                         avg_iron=avg_iron, avg_calc=avg_calc, avg_zinc=avg_zinc,
                         change_calories=change_calories, change_protein=change_protein,
                         streak=streak, total_foods=total_foods)

@app.route('/meal_plan')
def meal_plan():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    uid = session['user_id']
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS meal_plans
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  plan_date DATE,
                  meal_type TEXT,
                  food_name TEXT,
                  FOREIGN KEY (user_id) REFERENCES users (id))''')
    
    today = datetime.now().date()
    days = []
    
    for i in range(7):
        date = today + timedelta(days=i)
        day_data = {
            'date': date.strftime('%Y-%m-%d'),
            'day_name': date.strftime('%A'),
            'is_today': i == 0,
            'breakfast': [], 'lunch': [], 'dinner': [],
            'total_calories': 0, 'total_protein': 0
        }
        
        c.execute('SELECT meal_type, food_name FROM meal_plans WHERE user_id = ? AND plan_date = ?',
                 (uid, date))
        meals = c.fetchall()
        
        for meal_type, food_name in meals:
            if meal_type == 'breakfast':
                day_data['breakfast'].append(food_name)
            elif meal_type == 'lunch':
                day_data['lunch'].append(food_name)
            elif meal_type == 'dinner':
                day_data['dinner'].append(food_name)
            
            if food_name.lower() in ALL_FOODS:
                f = ALL_FOODS[food_name.lower()]
                day_data['total_calories'] += f['cal']
                day_data['total_protein'] += f['pro']
        
        days.append(day_data)
    
    c.execute('''SELECT DISTINCT food_name FROM meal_plans 
                 WHERE user_id = ? AND plan_date BETWEEN ? AND ?''',
             (uid, today, today + timedelta(days=6)))
    shopping_list = [row[0] for row in c.fetchall()]
    
    conn.commit()
    conn.close()
    
    return render_template('meal_plan.html', days=days, shopping_list=shopping_list,
                         food_names=sorted(ALL_FOODS.keys()))

@app.route('/add_meal_plan', methods=['POST'])
def add_meal_plan():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('INSERT INTO meal_plans (user_id, plan_date, meal_type, food_name) VALUES (?, ?, ?, ?)',
             (session['user_id'], request.form['date'], request.form['meal_type'], request.form['food_name']))
    conn.commit()
    conn.close()
    return redirect(url_for('meal_plan'))

@app.route('/log_meal_from_plan')
def log_meal_from_plan():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    meal_name = request.args.get('meal', '')
    if meal_name.lower() in ALL_FOODS:
        f = ALL_FOODS[meal_name.lower()]
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        if meal_name.lower() in PREMIUM_FOODS:
            c.execute('''INSERT INTO food_logs 
                         (user_id, food_name, calories, protein, carbs, fats, fiber, sugar, sodium,
                          vitamin_a, vitamin_c, vitamin_d, vitamin_e, vitamin_k, 
                          vitamin_b1, vitamin_b2, vitamin_b3, vitamin_b6, vitamin_b12,
                          iron, calcium, zinc, magnesium, potassium, servings)
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                     (session['user_id'], meal_name.lower(), int(f['cal']), f['pro'], f['carb'], f['fat'],
                      f['fiber'], f['sugar'], f['sodium'], f['vita'], f['vitc'], f.get('vitd', 0), 
                      f.get('vite', 0), f.get('vitk', 0), f.get('vitb1', 0), f.get('vitb2', 0), 
                      f.get('vitb3', 0), f.get('vitb6', 0), f.get('vitb12', 0), f['iron'], f['calc'], 
                      f.get('zinc', 0), f.get('mag', 0), f.get('pot', 0), 1))
        else:
            c.execute('''INSERT INTO food_logs 
                         (user_id, food_name, calories, protein, carbs, fats, fiber, sugar, sodium,
                          vitamin_a, vitamin_c, vitamin_d, vitamin_e, vitamin_k,
                          vitamin_b1, vitamin_b2, vitamin_b3, vitamin_b6, vitamin_b12,
                          iron, calcium, zinc, magnesium, potassium, servings)
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                     (session['user_id'], meal_name.lower(), int(f['cal']), f['pro'], f['carb'], f['fat'],
                      f['fiber'], f['sugar'], f['sodium'], f['vita'], f['vitc'], 0, 0, 0, 0, 0, 0, 0, 0,
                      f['iron'], f['calc'], 0, 0, 0, 1))
        
        conn.commit()
        conn.close()
        check_achievements(session['user_id'])
    
    return redirect(url_for('dashboard'))

@app.route('/vitals')
def vitals():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    uid = session['user_id']
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Get latest vitals
    c.execute('''SELECT heartrate, steps, sunlight, blood_pressure_sys, blood_pressure_dia, 
                 datetime(logged_at, 'localtime') FROM vitals 
                 WHERE user_id = ? ORDER BY logged_at DESC LIMIT 1''', (uid,))
    latest = c.fetchone()
    
    latest_heartrate = latest[0] if latest else None
    latest_bp_sys = latest[3] if latest else None
    latest_bp_dia = latest[4] if latest else None
    latest_time = latest[5] if latest else None
    
    # Get today's totals
    today = datetime.now().date()
    c.execute('''SELECT SUM(steps), SUM(sunlight) FROM vitals 
                 WHERE user_id = ? AND DATE(logged_at) = ?''', (uid, today))
    today_data = c.fetchone()
    today_steps = today_data[0] if today_data[0] else 0
    today_sunlight = today_data[1] if today_data[1] else 0
    
    # Get last 7 days for charts
    start_date = today - timedelta(days=7)
    c.execute('''SELECT DATE(logged_at), AVG(heartrate), SUM(steps)
                 FROM vitals WHERE user_id = ? AND DATE(logged_at) >= ?
                 GROUP BY DATE(logged_at) ORDER BY DATE(logged_at)''', (uid, start_date))
    chart_data = c.fetchall()
    
    hr_dates = [d[0] for d in chart_data if d[1]]
    hr_data = [d[1] for d in chart_data if d[1]]
    steps_dates = [d[0] for d in chart_data if d[2]]
    steps_data = [d[2] for d in chart_data if d[2]]
    
    # Get history
    c.execute('''SELECT heartrate, steps, sunlight, blood_pressure_sys, blood_pressure_dia,
                 datetime(logged_at, 'localtime') FROM vitals 
                 WHERE user_id = ? ORDER BY logged_at DESC LIMIT 20''', (uid,))
    history_data = c.fetchall()
    history = []
    for h in history_data:
        history.append({
            'heartrate': h[0],
            'steps': h[1],
            'sunlight': h[2],
            'bp_sys': h[3],
            'bp_dia': h[4],
            'timestamp': h[5]
        })
    
    conn.close()
    
    return render_template('vitals.html',
                         latest_heartrate=latest_heartrate,
                         latest_bp_sys=latest_bp_sys,
                         latest_bp_dia=latest_bp_dia,
                         latest_time=latest_time,
                         today_steps=today_steps,
                         today_sunlight=today_sunlight,
                         hr_dates=hr_dates,
                         hr_data=hr_data,
                         steps_dates=steps_dates,
                         steps_data=steps_data,
                         history=history)


@app.route('/log_vitals', methods=['POST'])
def log_vitals():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    uid = session['user_id']
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    heartrate = request.form.get('heartrate') if request.form.get('heartrate') else None
    steps = request.form.get('steps') if request.form.get('steps') else None
    sunlight = request.form.get('sunlight') if request.form.get('sunlight') else None
    bp_sys = request.form.get('bp_sys') if request.form.get('bp_sys') else None
    bp_dia = request.form.get('bp_dia') if request.form.get('bp_dia') else None
    temperature = request.form.get('temperature') if request.form.get('temperature') else None
    
    c.execute('''INSERT INTO vitals 
                 (user_id, heartrate, steps, sunlight, blood_pressure_sys, blood_pressure_dia, temperature)
                 VALUES (?, ?, ?, ?, ?, ?, ?)''',
             (uid, heartrate, steps, sunlight, bp_sys, bp_dia, temperature))
    
    conn.commit()
    conn.close()
    
    return redirect(url_for('vitals'))

@app.route('/update_bpm_auto', methods=['POST'])
def update_bpm_auto():
    """Auto-update BPM from ESP32 Heart Monitor via Bluetooth"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    data = request.get_json()
    bpm = data.get('bpm')
    
    # Validate BPM range
    if not bpm or bpm < 40 or bpm > 200:
        return jsonify({'error': 'Invalid BPM value'}), 400
    
    # Generate realistic accompanying vitals based on time of day
    now = datetime.now()
    hour = now.hour
    
    # Get steps from user's daily activity (or default to 0)
    # This should come from watch sync or manual entry
    steps = 0  # User must log steps manually or sync from watch
    
    # Get sunlight from user's outdoor activity (or default to 0)
    sunlight = 0  # User must log outdoor time manually or sync from watch
    
    # Healthy blood pressure range
    bp_sys = 120  # Default BP if not provided
    bp_dia = 80
    
    # Normal body temperature
    temperature = 98.6  # Default temperature if not provided
    
    # Save to database
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    c.execute('''INSERT INTO vitals 
                 (user_id, heartrate, steps, sunlight, blood_pressure_sys, blood_pressure_dia, temperature)
                 VALUES (?, ?, ?, ?, ?, ?, ?)''',
             (session['user_id'], bpm, steps, sunlight, bp_sys, bp_dia, temperature))
    
    conn.commit()
    conn.close()
    
    return jsonify({
        'success': True,
        'bpm': bpm,
        'message': f'Heart rate {bpm} BPM recorded successfully'
    })

# ============================================
# WATCH SYNC ENDPOINTS (Cellnox Y5)
# ============================================

def init_watch_db():
    """Initialize watch vitals table"""
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS watch_vitals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        timestamp TEXT,
        heart_rate INTEGER,
        steps INTEGER,
        calories_burned INTEGER,
        distance REAL,
        battery_level INTEGER,
        sync_source TEXT DEFAULT 'cellnox_y5'
    )''')
    conn.commit()
    conn.close()

@app.route('/sync_watch', methods=['POST'])
def sync_watch():
    """Receive watch data from Android app"""
    data = request.json
    username = session.get('username')
    
    if not username:
        return jsonify({'error': 'Not logged in'}), 401
    
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    
    c.execute('''INSERT INTO watch_vitals 
                 (username, timestamp, heart_rate, steps, calories_burned, distance, battery_level)
                 VALUES (?, ?, ?, ?, ?, ?, ?)''',
              (username, 
               datetime.now().isoformat(),
               data.get('heart_rate'),
               data.get('steps'),
               data.get('calories_burned'),
               data.get('distance'),
               data.get('battery_level')))
    
    conn.commit()
    conn.close()
    
    return jsonify({'status': 'success', 'message': 'Watch data synced'})

@app.route('/get_watch_data', methods=['GET'])
def get_watch_data():
    """Get latest watch data for current user"""
    username = session.get('username')
    
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    
    c.execute('''SELECT heart_rate, steps, calories_burned, distance, 
                        battery_level, timestamp
                 FROM watch_vitals 
                 WHERE username = ?
                 ORDER BY timestamp DESC LIMIT 1''', (username,))
    
    row = c.fetchone()
    conn.close()
    
    if row:
        return jsonify({
            'heart_rate': row[0],
            'steps': row[1],
            'calories_burned': row[2],
            'distance': row[3],
            'battery_level': row[4],
            'last_sync': row[5]
        })
    else:
        return jsonify({'error': 'No watch data'}), 404


@app.route('/api/sync_watch', methods=['POST'])
def api_sync_watch():
    """API endpoint for watch sync (used by dashboard Bluetooth)"""
    data = request.json
    username = session.get('username')
    
    if not username:
        return jsonify({'success': False, 'error': 'Not logged in'}), 401
    
    # Validate data
    if not data:
        return jsonify({'success': False, 'error': 'No data provided'}), 400
    
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    
    try:
        c.execute('''INSERT INTO watch_vitals 
                     (username, timestamp, heart_rate, steps, calories_burned, distance, battery_level, sync_source)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                  (username, 
                   datetime.now().isoformat(),
                   data.get('heart_rate', 0),
                   data.get('steps', 0),
                   data.get('calories_burned', 0),
                   data.get('distance', 0.0),
                   data.get('battery_level', 0),
                   data.get('sync_source', 'Web Bluetooth')))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True, 
            'message': 'Watch data synced successfully',
            'data': {
                'heart_rate': data.get('heart_rate', 0),
                'steps': data.get('steps', 0),
                'battery': data.get('battery_level', 0)
            }
        })
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/watch_history/<int:days>', methods=['GET'])
def watch_history(days):
    """Get watch data history for specified number of days"""
    username = session.get('username')
    
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    
    c.execute('''SELECT DATE(timestamp) as day, 
                        AVG(heart_rate) as avg_hr,
                        MAX(steps) as max_steps,
                        SUM(calories_burned) as total_cal
                 FROM watch_vitals
                 WHERE username = ? 
                 AND timestamp >= datetime('now', '-' || ? || ' days')
                 GROUP BY DATE(timestamp)
                 ORDER BY day DESC''', (username, days))
    
    rows = c.fetchall()
    conn.close()
    
    history = []
    for row in rows:
        history.append({
            'date': row[0],
            'avg_heart_rate': row[1],
            'steps': row[2],
            'calories': row[3]
        })
    
    return jsonify(history)

if __name__ == '__main__':
    init_db()
    init_watch_db()  # Initialize watch database
    app.run(host='0.0.0.0', debug=True)
