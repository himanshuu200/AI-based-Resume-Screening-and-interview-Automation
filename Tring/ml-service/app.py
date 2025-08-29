from flask import Flask, request, jsonify
from flask_cors import CORS
from PyPDF2 import PdfReader
from docx import Document
import os
import sqlite3
import re
import json
import requests
from dotenv import load_dotenv

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Load environment variables
load_dotenv()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

if not OPENROUTER_API_KEY:
    print("WARNING: OPENROUTER_API_KEY environment variable not set!")
    print("Please set your OpenRouter API key as an environment variable:")
    print("export OPENROUTER_API_KEY='your_actual_api_key_here'")

# Initialize SQLite database
def init_db():
    with sqlite3.connect('resumes.db') as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS resumes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                name TEXT,
                email TEXT,
                skills TEXT,
                extracted_text TEXT,
                ai_summary TEXT,
                upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()

init_db()

def extract_text_from_pdf(file_path):
    """Extract text from a PDF file."""
    try:
        with open(file_path, 'rb') as f:
            pdf_reader = PdfReader(f)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text()
        return text
    except Exception as e:
        print(f"Error extracting PDF text: {e}")
        return ""

def extract_text_from_docx(file_path):
    """Extract text from a DOCX file."""
    try:
        doc = Document(file_path)
        text = "\n".join([para.text for para in doc.paragraphs])
        return text
    except Exception as e:
        print(f"Error extracting DOCX text: {e}")
        return ""

def process_text(text):
    """Process the extracted text to extract structured data."""
    processed_data = {
        'skills': extract_skills(text),
        'name': extract_name(text),
        'email': extract_email(text)
    }
    return processed_data

def extract_skills(text):
    """Extract skills from the text."""
    skills_keywords = [
        'Python', 'Java', 'JavaScript', 'C++', 'C#', 'PHP', 'Ruby', 'Go', 'Swift', 'Kotlin',
        'Machine Learning', 'Deep Learning', 'NLP', 'SQL', 'NoSQL', 'React', 'Angular',
        'Vue.js', 'Node.js', 'Django', 'Flask', 'Spring', 'Hibernate', 'AWS', 'Azure',
        'Docker', 'Kubernetes', 'Git', 'Linux', 'TensorFlow', 'PyTorch', 'HTML', 'CSS',
        'MongoDB', 'PostgreSQL', 'Redis', 'GraphQL', 'REST API', 'Microservices'
    ]
    found_skills = []
    text_lower = text.lower()

    for skill in skills_keywords:
        if skill.lower() in text_lower:
            found_skills.append(skill)

    return found_skills

def extract_name(text):
    """Extract the candidate's name from the text."""
    lines = text.split('\n')
    for i, line in enumerate(lines[:5]):
        line = line.strip()
        if line and len(line.split()) >= 2 and len(line.split()) <= 4:
            words = line.split()
            if all(word.replace('.', '').isalpha() for word in words):
                return line
    return "Unknown"

def extract_email(text):
    """Extract email from the text using regex."""
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    emails = re.findall(email_pattern, text)
    return emails[0] if emails else "Not found"

def generate_ai_summary(text, role="default"):
    """Generate a context-aware summary using OpenRouter AI."""
    if not text.strip():
        return {
            "executive_summary": "No text content available for analysis.",
            "key_qualifications": [],
            "strengths": [],
            "potential_concerns": ["No content to analyze"],
            "overall_recommendation": "weak_candidate",
            "confidence_score": 0.0
        }

    if not OPENROUTER_API_KEY:
        return {
            "executive_summary": "AI summary unavailable - API key not configured. Please set OPENROUTER_API_KEY environment variable.",
            "key_qualifications": ["Manual review required - AI service unavailable"],
            "strengths": ["API configuration needed for AI analysis"],
            "potential_concerns": ["OpenRouter API key not configured"],
            "overall_recommendation": "manual_review_required",
            "confidence_score": 0.0
        }

    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    prompt = f"""
    You are an AI assistant tasked with summarizing a resume for a {role} role.
    Provide a concise summary in JSON format with the following keys:
    - executive_summary: A 2-3 sentence overview of the candidate's background.
    - key_qualifications: A list of the most relevant skills/experiences (maximum 5 items).
    - strengths: Key strengths of the candidate (maximum 3 items).
    - potential_concerns: Any gaps or concerns (maximum 3 items).
    - overall_recommendation: "strong_candidate", "moderate_candidate", or "weak_candidate".
    - confidence_score: A score from 0 to 1 (your confidence in the summary's accuracy).

    Resume text: {text[:2000]}...

    Respond only with valid JSON, no additional text.
    """

    data = {
        "model": "mistralai/mistral-7b-instruct",
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 1000,
        "temperature": 0.3
    }

    try:
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        summary_text = response.json()["choices"][0]["message"]["content"]

        # Try to parse as JSON
        try:
            if summary_text.startswith('```json'):
                summary_text = summary_text.replace('```json', '').replace('```', '').strip()
            elif summary_text.startswith('```'):
                summary_text = summary_text.replace('```', '').strip()

            summary_json = json.loads(summary_text)
            required_keys = ['executive_summary', 'key_qualifications', 'strengths',
                           'potential_concerns', 'overall_recommendation', 'confidence_score']

            if all(key in summary_json for key in required_keys):
                return summary_json
            else:
                raise ValueError("Missing required keys in JSON response")

        except (json.JSONDecodeError, ValueError) as e:
            print(f"JSON parsing error: {e}")
            print(f"Raw response: {summary_text}")
            return {
                "executive_summary": summary_text[:200] + "..." if len(summary_text) > 200 else summary_text,
                "key_qualifications": ["Unable to parse detailed qualifications"],
                "strengths": ["Analysis available in executive summary"],
                "potential_concerns": ["Summary parsing incomplete"],
                "overall_recommendation": "moderate_candidate",
                "confidence_score": 0.5
            }

    except Exception as e:
        error_msg = str(e)
        print(f"Error generating summary: {error_msg}")

        if "401" in error_msg or "Unauthorized" in error_msg:
            return {
                "executive_summary": "Invalid or expired OpenRouter API key. Please check your API key configuration.",
                "key_qualifications": ["API key authentication failed"],
                "strengths": ["Manual review required due to API issue"],
                "potential_concerns": ["OpenRouter API authentication error - check API key"],
                "overall_recommendation": "api_error",
                "confidence_score": 0.0,
            }
        elif "403" in error_msg or "Forbidden" in error_msg:
            return {
                "executive_summary": "Access forbidden - check API key permissions or subscription status.",
                "key_qualifications": ["API access restricted"],
                "strengths": ["Manual review required due to API restrictions"],
                "potential_concerns": ["OpenRouter API access denied - check subscription"],
                "overall_recommendation": "api_error",
                "confidence_score": 0.0,
            }
        else:
            return {
                "executive_summary": f"AI summary generation encountered an error: {error_msg[:100]}...",
                "key_qualifications": ["Manual review required due to processing error"],
                "strengths": ["Unable to analyze automatically"],
                "potential_concerns": [f"AI processing failed: {error_msg[:50]}..."],
                "overall_recommendation": "processing_error",
                "confidence_score": 0.0,
            }

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'status': 'error', 'message': 'No file uploaded'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'status': 'error', 'message': 'Empty filename'}), 400

    allowed_extensions = {'.pdf', '.docx'}
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in allowed_extensions:
        return jsonify({'status': 'error', 'message': 'Unsupported file type. Only PDF and DOCX files are allowed.'}), 400

    file_path = os.path.join(UPLOAD_FOLDER, file.filename)

    try:
        file.save(file_path)

        if file_ext == '.pdf':
            text = extract_text_from_pdf(file_path)
        elif file_ext == '.docx':
            text = extract_text_from_docx(file_path)
        else:
            return jsonify({'status': 'error', 'message': 'Unsupported file type'}), 400

        if not text.strip():
            return jsonify({'status': 'error', 'message': 'No text content could be extracted from the file'}), 400

        processed_data = process_text(text)
        ai_summary = generate_ai_summary(text)

        try:
            with sqlite3.connect('resumes.db') as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO resumes (filename, name, email, skills, extracted_text, ai_summary)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    file.filename,
                    processed_data['name'],
                    processed_data['email'],
                    ','.join(processed_data['skills']),
                    text,
                    json.dumps(ai_summary)
                ))
                conn.commit()
        except sqlite3.Error as e:
            print(f"Database error: {e}")

        return jsonify({
            'status': 'success',
            'filename': file.filename,
            'processed_data': processed_data,
            'ai_summary': ai_summary,
            'text_length': len(text),
            'preview': text[:300] + "..." if len(text) > 300 else text,
            'api_status': 'configured' if OPENROUTER_API_KEY else 'not_configured'
        })

    except Exception as e:
        print(f"Processing error: {e}")
        return jsonify({'status': 'error', 'message': f'Error processing file: {str(e)}'}), 500

    finally:
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception as e:
                print(f"Error removing file: {e}")

@app.route('/resumes', methods=['GET'])
def get_resumes():
    try:
        with sqlite3.connect('resumes.db') as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, filename, name, email, skills, ai_summary, upload_date
                FROM resumes
                ORDER BY upload_date DESC
            ''')
            rows = cursor.fetchall()

            resumes = []
            for row in rows:
                resume = {
                    'id': row[0],
                    'filename': row[1],
                    'name': row[2],
                    'email': row[3],
                    'skills': row[4].split(',') if row[4] else [],
                    'ai_summary': json.loads(row[5]) if row[5] else {},
                    'upload_date': row[6]
                }
                resumes.append(resume)

            return jsonify({'status': 'success', 'resumes': resumes})

    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/health', methods=['GET'])
def health_check():
    api_configured = bool(OPENROUTER_API_KEY)
    return jsonify({
        'status': 'healthy',
        'version': '1.0.0',
        'openrouter_configured': api_configured,
        'openrouter_status': 'configured' if api_configured else 'missing_api_key'
    })

@app.route('/test-api', methods=['GET'])
def test_openrouter_api():
    if not OPENROUTER_API_KEY:
        return jsonify({
            'status': 'error',
            'message': 'OpenRouter client not configured. Please set OPENROUTER_API_KEY environment variable.'
        }), 400

    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "mistralai/mistral-7b-instruct",
        "messages": [
            {"role": "user", "content": "Hello, respond with 'API test successful'"}
        ],
        "max_tokens": 10
    }

    try:
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        return jsonify({
            'status': 'success',
            'message': 'OpenRouter API is working correctly',
            'test_response': response.json()["choices"][0]["message"]["content"]
        })

    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'OpenRouter API test failed: {str(e)}',
            'error_type': type(e).__name__
        }), 500

if __name__ == '__main__':
    print("Starting Resume Parser API...")
    print(f"Upload folder: {UPLOAD_FOLDER}")
    print(f"OpenRouter API configured: {bool(OPENROUTER_API_KEY)}")

    if not OPENROUTER_API_KEY:
        print("\n" + "="*60)
        print("⚠️  IMPORTANT: OpenRouter API Key Not Set!")
        print("="*60)
        print("To enable AI-powered resume analysis, please:")
        print("1. Get your API key from: https://openrouter.ai/")
        print("2. Set it as an environment variable:")
        print("   Linux/Mac: export OPENROUTER_API_KEY='your_api_key_here'")
        print("   Windows:   set OPENROUTER_API_KEY=your_api_key_here")
        print("3. Restart the application")
        print("="*60 + "\n")

    app.run(debug=True, host='0.0.0.0', port=5000)
