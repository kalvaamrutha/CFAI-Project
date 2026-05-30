import urllib.request
import json
import uuid

BASE_URL = "http://localhost:8000"

def request(method, path, data=None, headers=None):
    if headers is None: headers = {}
    url = BASE_URL + path
    req = urllib.request.Request(url, method=method)
    if data:
        req.data = json.dumps(data).encode('utf-8')
        req.add_header('Content-Type', 'application/json')
    for k, v in headers.items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req) as response:
            return response.read().decode('utf-8'), response.status
    except urllib.error.HTTPError as e:
        return e.read().decode('utf-8'), e.code
    except Exception as e:
        return str(e), 500

print("1. Logging in as admin...")
admin_res, status = request('POST', '/api/login', {"identifier": "admin", "password": "admin"})
if status != 200:
    print(f"Failed to log in as admin: {admin_res}")
    exit(1)
admin_session = json.loads(admin_res)["session"]

print("2. Creating an exam...")
exam_data = {
    "action": "create",
    "title": "Automated Test Exam",
    "subject": "Automated Testing",
    "duration": 600,
    "questions": [
        {"id": 1, "text": "Is the server working?", "options": ["Yes", "No"], "answer": 0}
    ]
}
create_res, status = request('POST', '/api/manage-exam', exam_data, {"X-Session-ID": admin_session})
if status != 200:
    print(f"Failed to create exam: {create_res}")
    exit(1)
created_exam = json.loads(create_res)["exam"]
exam_id = created_exam["id"]
print(f"Created Exam ID: {exam_id}")

print("3. Logging in as player...")
player_res, status = request('POST', '/api/login', {"identifier": "player", "password": "password"})
if status != 200:
    print(f"Failed to log in as player: {player_res}")
    exit(1)
player_session = json.loads(player_res)["session"]
player_username = json.loads(player_res)["user"]["username"]

print("4. Fetching exams as student...")
exams_res, status = request('GET', '/api/exams', headers={"X-Session-ID": player_session})
if status != 200:
    print(f"Failed to fetch exams: {exams_res}")
    exit(1)
exams = json.loads(exams_res)
found = any(e["id"] == exam_id for e in exams)
print(f"New exam found in student list: {found}")

print("5. Submitting exam attempt...")
attempt_data = {
    "username": player_username,
    "examId": exam_id,
    "answers": {"1": 0},
    "score": 100,
    "suspicionScore": 0,
    "traces": []
}
submit_res, status = request('POST', '/api/submit-exam', attempt_data, {"X-Session-ID": player_session})
if status != 200:
    print(f"Failed to submit exam: {submit_res}")
    exit(1)
print("Exam submitted successfully!")

print("6. Verifying student history...")
reports_res, status = request('GET', '/api/reports', headers={"X-Session-ID": player_session})
if status != 200:
    print(f"Failed to fetch reports: {reports_res}")
    exit(1)
reports = json.loads(reports_res)
player_reports = [r for r in reports if r["username"] == player_username and r["examId"] == exam_id]
if player_reports:
    print(f"Success! Report found: Score {player_reports[0]['score']}%")
else:
    print("Report not found in history!")
