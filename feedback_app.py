from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import os

app = Flask(__name__)
app.secret_key = "interview_feedback_secret_2025"

# ====================================================
# ROUTE 0 — root redirects to /feedback automatically
#            so visiting 127.0.0.1:5000 works fine
# ====================================================
@app.route('/')
def index():
    return redirect(url_for('feedback'))

# ====================================================
# ROUTE 1 — show the feedback page
# ====================================================
@app.route('/feedback')
def feedback():
    return render_template('feedback.html')


# ====================================================
# ROUTE 2 — return ALL questions' feedback as JSON
# ====================================================
@app.route('/get_feedback')
def get_feedback():
    stored = session.get('all_feedback', None)
    if stored:
        return jsonify(stored)

    # Dummy data when no real data is saved yet
    dummy = {
        "1": {
            "q": "Explain your final year project.",
            "transcript": "My final year project focused on developing an IoT-based smart irrigation system. I used sensors to monitor soil moisture and automate the watering process for better efficiency.",
            "content": {
                "status": "Good",
                "strengths": ["Well-explained project goal", "Clear structure of the answer"],
                "improvements": ["Include more technical details", "Mention specific tools used"],
                "sample": "My project involved creating an IoT-based smart irrigation system using Arduino and soil moisture sensors. I implemented real-time monitoring with a mobile dashboard and achieved 35% water savings in field tests."
            },
            "facial": {
                "status": "Needs Improvement",
                "eye": 40, "expr": 75, "posture": 70, "engagement": 60,
                "suggestion": "Try to maintain better eye contact and stay focused on the camera."
            },
            "voice": {
                "status": "Excellent",
                "strengths": ["Clear pronunciation", "Confident tone"],
                "improvements": ["Reduce filler words", "Slow down speaking pace"],
                "filler": 55, "rate": 82
            }
        }
    }
    return jsonify(dummy)


# ====================================================
# ROUTE 3 — receive analysis results from your modules
# ====================================================
@app.route('/save_analysis', methods=['POST'])
def save_analysis():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data received"}), 400

    qnum = str(data.get("question_number", 1))
    all_feedback = session.get('all_feedback', {})

    ca = data.get('content_analysis', {})
    va = data.get('voice_analysis', {})
    fa = data.get('face_analysis', {})

    def score_to_status(score):
        if score >= 8: return "Excellent"
        if score >= 6: return "Good"
        return "Needs Improvement"

    def confidence_to_status(conf):
        if conf >= 75: return "Excellent"
        if conf >= 55: return "Good"
        return "Needs Improvement"

    def face_to_status(eye, posture, body):
        good_count = sum(1 for v in [eye, posture, body] if v == "Good")
        if good_count >= 3: return "Excellent"
        if good_count >= 2: return "Good"
        return "Needs Improvement"

    def quality_to_pct(q_str):
        mapping = {"Excellent": 92, "Good": 75, "Average": 55,
                   "Needs Improvement": 35, "Poor": 20}
        return mapping.get(str(q_str), 60)

    def rate_to_pct(wpm):
        if wpm is None: return 70
        wpm = float(wpm)
        if 130 <= wpm <= 160: return 90
        if 110 <= wpm < 130 or 160 < wpm <= 180: return 70
        if wpm < 110: return 45
        return 40

    def filler_to_pct(count):
        if count is None: return 70
        count = int(count)
        if count <= 2: return 92
        if count <= 5: return 78
        if count <= 9: return 58
        return 35

    content_score = ca.get('score', ca.get('overall_score', 6))
    conf_score    = va.get('confidence_score', 60)
    eye_str       = fa.get('eye_contact', 'Average')
    post_str      = fa.get('posture', 'Average')
    body_str      = fa.get('body_language', 'Average')

    sample = ca.get('sample_answer', '')
    if isinstance(sample, list):
        sample = '. '.join(sample)

    all_feedback[qnum] = {
        "q":          data.get('question_text', f"Question {qnum}"),
        "transcript": data.get('transcript', ''),
        "content": {
            "status":       score_to_status(content_score),
            "strengths":    ca.get('strengths', ['Good answer overall.']),
            "improvements": ca.get('improvements', ca.get('missing_elements', [])),
            "sample":       sample or ca.get('content_feedback', '')
        },
        "facial": {
            "status":     face_to_status(eye_str, post_str, body_str),
            "eye":        quality_to_pct(eye_str),
            "expr":       quality_to_pct(body_str),
            "posture":    quality_to_pct(post_str),
            "engagement": quality_to_pct(body_str),
            "suggestion": fa.get('feedback', 'Work on maintaining eye contact.')
        },
        "voice": {
            "status":       confidence_to_status(conf_score),
            "strengths":    va.get('strengths', ['Clear voice projection']),
            "improvements": va.get('improvements', ['Reduce filler words']),
            "filler":       filler_to_pct(va.get('filler_words')),
            "rate":         rate_to_pct(va.get('speaking_rate'))
        }
    }

    session['all_feedback'] = all_feedback
    session.modified = True
    return jsonify({"success": True, "saved_for_question": qnum})


# ====================================================
# ROUTE 4 — clear session
# ====================================================
@app.route('/clear_feedback', methods=['POST'])
def clear_feedback():
    session.pop('all_feedback', None)
    return jsonify({"success": True})


if __name__ == '__main__':
    print("\n" + "="*50)
    print("🚀  Interview Feedback Server")
    print("="*50)
    print("Feedback Page : http://localhost:5000/feedback")
    print("Get Feedback  : GET  http://localhost:5000/get_feedback")
    print("Save Analysis : POST http://localhost:5000/save_analysis")
    print("="*50 + "\n")
    app.run(debug=True, port=5000)
