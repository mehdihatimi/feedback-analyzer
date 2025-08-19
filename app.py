from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from openai import OpenAI
import json
from collections import Counter

# Initialize Flask app
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///feedback.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize database and migration
db = SQLAlchemy(app)
migrate = Migrate(app, db)

# Initialize OpenAI client
client = OpenAI(api_key="enter your api key")  # Replace with your actual key

# Define Feedback model
class Feedback(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.Text, nullable=False)
    sentiment = db.Column(db.String(20))
    tone = db.Column(db.String(50))

# Analyze feedback using OpenAI
def analyze_feedback(text):
    prompt = f"Analyze the following feedback and return sentiment (positive, neutral, negative) and tone (e.g., angry, happy, frustrated, excited):\n\n{text}\n\nRespond in JSON format like {{'sentiment': '...', 'tone': '...'}}"

    response = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7
    )

    content = response.choices[0].message.content
    try:
        result = json.loads(content)
        return result.get('sentiment', 'unknown'), result.get('tone', 'unknown')
    except json.JSONDecodeError:
        return 'unknown', 'unknown'

# Home page with form
@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        text = request.form['feedback']
        sentiment, tone = analyze_feedback(text)
        new_feedback = Feedback(text=text, sentiment=sentiment, tone=tone)
        db.session.add(new_feedback)
        db.session.commit()
        return redirect(url_for('dashboard'))
    return render_template('index.html')

# Dashboard view
@app.route('/dashboard')
def dashboard():
    feedback_list = Feedback.query.all()
    sentiment_counts = Counter([f.sentiment for f in feedback_list])
    tone_counts = Counter([f.tone for f in feedback_list])
    return render_template('dashboard.html', feedback_list=feedback_list,
                           sentiment_counts=sentiment_counts, tone_counts=tone_counts)

# Search feedback
@app.route('/search')
def search():
    query = request.args.get('q', '')
    results = Feedback.query.filter(Feedback.text.contains(query)).all()
    return render_template('search.html', query=query, results=results)

# Delete feedback
@app.route('/delete/<int:id>')
def delete(id):
    feedback = Feedback.query.get_or_404(id)
    db.session.delete(feedback)
    db.session.commit()
    return redirect(url_for('dashboard'))

# Run the app
if __name__ == '__main__':
    app.run(debug=True)
