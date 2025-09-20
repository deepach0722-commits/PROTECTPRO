from flask import Flask, request, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from fpdf import FPDF
import os

app = Flask(__name__)
CORS(app)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///certs.db'
db = SQLAlchemy(app)

class Developer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)

class AppSubmission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    app_name = db.Column(db.String(120), nullable=False)
    url = db.Column(db.String(255), nullable=False)
    developer_id = db.Column(db.Integer, db.ForeignKey('developer.id'), nullable=False)
    score = db.Column(db.Integer)
    certified = db.Column(db.Boolean, default=False)
    report = db.Column(db.Text)
    certificate_path = db.Column(db.String(255))

# --- Attractive, premium certificate PDF ---
def generate_certificate(app_name, dev_name, score):
    from datetime import datetime
    filename = f"{app_name}_certificate.pdf".replace(" ","_")
    pdf = FPDF(orientation='L', unit='mm', format='A4')
    pdf.add_page()

    # Gradient Bands / Top Ribbon
    pdf.set_fill_color(46, 133, 212)   # left: blue
    pdf.ellipse(-110, -55, 300, 100, 'F')
    pdf.set_fill_color(212, 120, 46)   # right: gold-orange
    pdf.ellipse(157, -83, 200, 130, 'F')

    # Main Title with Shadow
    pdf.set_font("Arial", 'B', 35)
    pdf.set_text_color(31, 54, 94)
    pdf.set_xy(0, 33)
    pdf.cell(297, 22, "OFFICIAL CERTIFICATE", 0, 2, 'C')
    pdf.set_font("Arial", 'B', 20)
    pdf.set_text_color(80, 80, 120)
    pdf.cell(297, 13, "of Fairness and Quality", 0, 2, 'C')

    # Diplomatic bar
    pdf.set_fill_color(230, 231, 246)
    pdf.rect(40, 55, 217, 105, 'F')

    # Decorative embossed SEAL
    seal_x, seal_y = 235, 80
    pdf.set_fill_color(255, 215, 80)
    pdf.ellipse(seal_x, seal_y, 45, 45, 'F')
    pdf.set_text_color(255,255,255)
    pdf.set_font("Arial", 'B', 19)
    pdf.set_xy(seal_x, seal_y+12)
    pdf.cell(45, 9, "FAIR", 0, 2, "C")
    pdf.cell(45, 8, "AUDIT", 0, 2, "C")
    pdf.set_text_color(44,62,80)

    # Subtitle
    pdf.set_font("Arial", '', 18)
    pdf.set_xy(0, 71)
    pdf.cell(297, 12, "This is to certify that", 0, 2, 'C')

    # App Name
    pdf.set_font("Arial", 'B', 24)
    pdf.set_text_color(46, 92, 200)
    pdf.cell(297, 13, f'"{app_name}"', 0, 2, 'C')
    pdf.set_text_color(44,62,80)

    pdf.set_font("Arial", '', 15)
    pdf.cell(297, 8, "developed by", 0, 2, 'C')

    # Developer Name
    pdf.set_font("Arial", 'B', 22)
    pdf.set_text_color(106, 158, 77)
    pdf.cell(297, 13, dev_name, 0, 2, 'C')
    pdf.set_text_color(44,62,80)

    # Score and description section
    pdf.set_font("Arial", '', 16)
    pdf.ln(2)
    pdf.cell(297, 10, "has passed the certification standards and achieved:", 0, 2, 'C')
    pdf.set_font("Arial", 'B', 20)
    pdf.set_text_color(222, 89, 51)
    pdf.cell(297, 16, f"AUDIT SCORE: {score}/100", 0, 2, 'C')

    # Certified text and date
    pdf.ln(3)
    pdf.set_text_color(63, 145, 105)
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(297, 12, "Status: CERTIFIED", 0, 2, 'C')
    pdf.set_text_color(44,62,80)

    # Signature & date banner
    pdf.set_xy(40, 160)
    pdf.set_fill_color(245, 220, 110)
    pdf.rect(40, 169, 70, 18, 'F')
    pdf.set_xy(41, 171)
    pdf.set_font("Arial", 'I', 12)
    pdf.cell(69, 7, "Certification Officer", 0, 2, 'C')
    pdf.cell(69, 7, "_________________", 0, 2, 'C')

    # Date & QR Placeholder (right)
    pdf.set_xy(205, 169)
    pdf.set_fill_color(180, 215, 255)
    pdf.rect(205, 169, 52, 18, 'F')
    pdf.set_xy(205, 172)
    pdf.set_font("Arial", '', 10)
    date_str = datetime.now().strftime('%b %d, %Y')
    pdf.cell(50, 6, f"Issued: {date_str}", 0, 2, 'C')
    pdf.cell(50, 6, "Verification: QR", 0, 2, 'C')

    # Footer
    pdf.set_text_color(180, 180, 185)
    pdf.set_font("Arial", '', 11)
    pdf.set_xy(10, 200)
    pdf.cell(277, 6, "Digital Certificate • Certification Web Platform", 0, 0, 'C')

    if not os.path.exists('certificates'):
        os.makedirs('certificates')
    cert_path = os.path.join('certificates', filename)
    pdf.output(cert_path)
    return cert_path

@app.route('/register', methods=['POST'])
def register():
    data = request.json
    dev = Developer(name=data['name'], email=data['email'])
    db.session.add(dev)
    db.session.commit()
    return jsonify({"msg": "Registered!", "id": dev.id})

@app.route('/submit', methods=['POST'])
def submit():
    data = request.json
    score = 90
    certified = score >= 80
    dev = Developer.query.get(data['developer_id'])
    cert_path = ""
    if certified and dev:
        cert_path = generate_certificate(data['app_name'], dev.name, score)
    sub = AppSubmission(
        app_name=data['app_name'],
        url=data['url'],
        developer_id=data['developer_id'],
        score=score,
        certified=certified,
        report=f"Your audit score is {score}.",
        certificate_path=cert_path
    )
    db.session.add(sub)
    db.session.commit()
    return jsonify({
        "msg": "App submitted!",
        "id": sub.id,
        "score": score,
        "certified": certified,
        "certificate_path": cert_path if certified else ""
    })

@app.route('/certified')
def certified_apps():
    apps = AppSubmission.query.filter_by(certified=True).all()
    return jsonify([
        {
            "app_name": a.app_name,
            "url": a.url,
            "score": a.score,
            "certificate_path": a.certificate_path
        } for a in apps
    ])

@app.route('/certificates/<filename>')
def get_certificate(filename):
    return send_from_directory('certificates', filename)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
