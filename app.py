import random
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, session, redirect, url_for
import os

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # Change this to a random string

# Steel defects database
STEEL_DEFECTS = {
    "Roll Marks": "depression in the strip that repeats.",
    "Bruise": "repetitive roll mark.",
    "wavy edge": "when the edge of the strip is longer than the center of the strip.",
    "corrosion pits": "small cavities that may be scattered across the surface.",
    "Center buckle": "when the strip has a series of waves in the center of it.",
    "Coated over scratches": "raised, perfectly straight lines in the coates, parallel to the rolling direction.",
    "Coil breaks": "lines or creases transverse to the rolling direction across the width of the steel.",
    "Coil set": "when the strip retains curvature after uncoiling.",
    "Edge burr": "raised edge or small piece of material that is still attatched to the edge of the strip.",
    "Flared edge": "when the edge of the outer wraps of a coil are curved out away from the eye.",
    "Friction digs": "series of relatively short scratches that vary in frequency and severity, often will have a tail following.",
    "Gouges": "series of relatively short scratches, usually deeper than handling or mechanical scratches.",
    "Lost trim": "when a portion of the coil has a mill edge, rather than a slit edge, usually only occurs for a few laps.",
    "Quarter buckle": "shape defect where the srip has a series of waves near one side of it.",
    "Reverse coil set": "when the strip is warped in the rolling direction, opposite of the shape induced by the coil.",
    "Scratches": "thin, straight defects, parallel to the rolling direction.",
    "White rust": "chalky substances that forms on the surface of the steel.",
    "Bare spots": "when the coating does not adhere to the strip causing a.",
}

ALTERNATIVE_ANSWERS = {
    "Edge burr": ["burr", "burred edge"],
}

def init_database():
    """Initialize the database if it doesn't exist"""
    conn = sqlite3.connect('steel_defects_quiz.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name TEXT NOT NULL,
            score INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            percentage REAL NOT NULL,
            date_taken TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def save_user_score(user_name, score, total_questions):
    """Save the user's score to the database"""
    percentage = (score / total_questions) * 100
    date_taken = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    conn = sqlite3.connect('steel_defects_quiz.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO quiz_results (user_name, score, total_questions, percentage, date_taken)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_name, score, total_questions, percentage, date_taken))
    conn.commit()
    conn.close()

def get_user_history(user_name):
    """Retrieve all quiz attempts for a specific user"""
    conn = sqlite3.connect('steel_defects_quiz.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT score, total_questions, percentage, date_taken 
        FROM quiz_results 
        WHERE user_name = ? 
        ORDER BY date_taken DESC
    ''', (user_name,))
    results = cursor.fetchall()
    conn.close()
    return results

def check_answer(user_answer, correct_answer):
    """Check if the user's answer is correct"""
    is_correct = user_answer.lower() == correct_answer.lower()
    
    if not is_correct and correct_answer in ALTERNATIVE_ANSWERS:
        is_correct = user_answer.lower() in [alt.lower() for alt in ALTERNATIVE_ANSWERS[correct_answer]]
    
    return is_correct

@app.route('/')
def index():
    """Home page"""
    return render_template('index.html')

@app.route('/start_quiz', methods=['POST'])
def start_quiz():
    """Start a new quiz"""
    user_name = request.form.get('user_name', '').strip()
    
    if not user_name:
        return redirect(url_for('index'))
    
    # Create shuffled question list
    questions_list = list(STEEL_DEFECTS.items())
    random.shuffle(questions_list)
    
    # Store in session
    session['user_name'] = user_name
    session['questions'] = questions_list
    session['current_question'] = 0
    session['score'] = 0
    
    return redirect(url_for('quiz'))

@app.route('/quiz')
def quiz():
    """Display quiz question"""
    if 'user_name' not in session:
        return redirect(url_for('index'))
    
    current_q = session.get('current_question', 0)
    questions = session.get('questions', [])
    total_questions = len(questions)
    
    if current_q >= total_questions:
        return redirect(url_for('results'))
    
    defect_name, definition = questions[current_q]
    
    return render_template('quiz.html', 
                         definition=definition,
                         question_num=current_q + 1,
                         total_questions=total_questions)

@app.route('/submit_answer', methods=['POST'])
def submit_answer():
    """Submit an answer and move to next question"""
    user_answer = request.form.get('answer', '').strip()
    
    if 'user_name' not in session:
        return redirect(url_for('index'))
    
    questions = session.get('questions', [])
    current_q = session.get('current_question', 0)
    
    if current_q < len(questions):
        defect_name, _ = questions[current_q]
        
        if check_answer(user_answer, defect_name):
            session['score'] = session.get('score', 0) + 1
            feedback = f"✓ Correct! The answer is {defect_name}."
        else:
            feedback = f"✗ Incorrect. The correct answer is {defect_name}."
    else:
        feedback = "Quiz complete!"
    
    session['current_question'] = current_q + 1
    session.modified = True
    
    return redirect(url_for('quiz', feedback=feedback))

@app.route('/results')
def results():
    """Display quiz results"""
    if 'user_name' not in session:
        return redirect(url_for('index'))
    
    user_name = session['user_name']
    score = session.get('score', 0)
    total_questions = len(session.get('questions', []))
    percentage = (score / total_questions * 100) if total_questions > 0 else 0
    
    # Save to database
    save_user_score(user_name, score, total_questions)
    
    # Get user history
    history = get_user_history(user_name)
    
    # Clear session
    session.clear()
    
    return render_template('results.html',
                         user_name=user_name,
                         score=score,
                         total_questions=total_questions,
                         percentage=percentage,
                         history=history)

if __name__ == '__main__':
    init_database()
    app.run(debug=True, host='0.0.0.0', port=8000)
