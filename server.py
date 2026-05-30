"""
Intelligent Exam Proctoring Logic - Backend Server
Pure Python HTTP server with JSON-based data storage
"""

import http.server
import json
import threading
import hashlib
import os
import uuid
import datetime
import urllib.parse
import ai_analysis

PORT = int(os.environ.get("PORT", 8000))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

# In-memory session store
sessions = {}
db_lock = threading.RLock()

# ─── Utility Functions ───────────────────────────────────────────────

def read_json(filename):
    path = os.path.join(DATA_DIR, filename)
    with db_lock:
        if not os.path.exists(path):
            with open(path, "w") as f:
                json.dump([], f)
        with open(path, "r") as f:
            return json.load(f)

def write_json(filename, data):
    path = os.path.join(DATA_DIR, filename)
    with db_lock:
        with open(path, "w") as f:
            json.dump(data, f, indent=2)

def hash_password(password, salt=None):
    if not salt:
        salt = uuid.uuid4().hex
    hashed = hashlib.sha256((password + salt).encode()).hexdigest()
    return f"{salt}${hashed}"

def verify_password(password, hashed_password):
    if "$" in hashed_password:
        salt, _ = hashed_password.split("$", 1)
        return hash_password(password, salt) == hashed_password
    else:
        # Backward compatibility for old unsalted passwords
        return hashlib.sha256(password.encode()).hexdigest() == hashed_password

def create_session(user):
    sid = str(uuid.uuid4())
    sessions[sid] = {
        "username": user["username"],
        "role": user["role"],
        "created": datetime.datetime.now().isoformat()
    }
    return sid

def get_session(sid):
    return sessions.get(sid)

def get_content_type(path):
    ext = os.path.splitext(path)[1].lower()
    types = {
        ".html": "text/html",
        ".css": "text/css",
        ".js": "application/javascript",
        ".json": "application/json",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".gif": "image/gif",
        ".svg": "image/svg+xml",
        ".ico": "image/x-icon",
        ".woff": "font/woff",
        ".woff2": "font/woff2",
        ".ttf": "font/ttf",
    }
    return types.get(ext, "application/octet-stream")


# ─── Request Handler ─────────────────────────────────────────────────

class ProctorHandler(http.server.BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        print(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {args[0]}")

    def send_json(self, data, code=200):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def send_file(self, filepath):
        if not os.path.exists(filepath):
            self.send_error(404, "File not found")
            return
        ct = get_content_type(filepath)
        self.send_response(200)
        self.send_header("Content-Type", ct)
        self.end_headers()
        with open(filepath, "rb") as f:
            self.wfile.write(f.read())

    def read_body(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length == 0: return {}
            body = self.rfile.read(length)
            return json.loads(body) if body else {}
        except Exception:
            return {}


    def check_auth(self, require_admin=False):
        sid = self.headers.get("X-Session-ID", "")
        session = get_session(sid)
        if not session:
            self.send_json({"error": "Unauthorized"}, 401)
            return None
        if require_admin and session.get("role") != "admin":
            self.send_json({"error": "Forbidden"}, 403)
            return None
        return session

    # ─── GET Routes ──────────────────────────────────────────────────

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        # API routes
        if path == "/api/session":
            return self.handle_session_check()
        elif path == "/api/users":
            return self.handle_get_users()
        elif path == "/api/exams":
            return self.handle_get_exams()
        elif path == "/api/logs":
            return self.handle_get_logs()
        elif path == "/api/reports":
            return self.handle_get_reports()
        elif path == "/api/stats":
            return self.handle_get_stats()
        elif path == "/api/run-ai-search":
            return self.handle_run_ai_search()

        # Page routes
        if path == "/":
            path = "/pages/index.html"
        elif path in ("/login", "/login.html"):
            path = "/pages/login.html"
        elif path in ("/register", "/register.html"):
            path = "/pages/register.html"
        elif path in ("/dashboard", "/user-dashboard", "/user-dashboard.html"):
            path = "/pages/user-dashboard.html"
        elif path in ("/admin", "/admin-dashboard", "/admin-dashboard.html"):
            path = "/pages/admin-dashboard.html"
        elif path in ("/profile", "/profile.html"):
            path = "/pages/profile.html"

        filepath = os.path.abspath(os.path.join(BASE_DIR, path.lstrip("/")))
        if not filepath.startswith(BASE_DIR):
            self.send_error(403, "Forbidden")
            return
        self.send_file(filepath)

    # ─── POST Routes ─────────────────────────────────────────────────

    def do_POST(self):
        path = self.path
        if path == "/api/register":
            return self.handle_register()
        elif path == "/api/login":
            return self.handle_login()
        elif path == "/api/logout":
            return self.handle_logout()
        elif path == "/api/log-activity":
            return self.handle_log_activity()
        elif path == "/api/submit-exam":
            return self.handle_submit_exam()
        elif path == "/api/delete-user":
            return self.handle_delete_user()
        elif path == "/api/announcement":
            return self.handle_announcement()
        elif path == "/api/update-profile":
            return self.handle_update_profile()
        elif path == "/api/manage-exam":
            return self.handle_manage_exam()
        self.send_json({"error": "Not found"}, 404)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Session-ID")
        self.end_headers()

    # ─── API Handlers ────────────────────────────────────────────────

    def handle_register(self):
        data = self.read_body()
        fullname = data.get("fullname", "").strip()
        email = data.get("email", "").strip()
        username = data.get("username", "").strip()
        password = data.get("password", "")
        confirm = data.get("confirmPassword", "")
        role = data.get("role", "user").lower()

        if not all([fullname, email, username, password]):
            return self.send_json({"error": "All fields are required"}, 400)
        if password != confirm:
            return self.send_json({"error": "Passwords do not match"}, 400)
        if len(password) < 6:
            return self.send_json({"error": "Password must be at least 6 characters"}, 400)

        if role == "admin":
            admin_code = data.get("adminCode", "")
            if admin_code != "admin123":
                return self.send_json({"error": "Invalid admin registration code"}, 400)

        with db_lock:
            users = read_json("users.json")
            for u in users:
                if u["username"] == username:
                    return self.send_json({"error": "Username already exists"}, 400)
                if u["email"] == email:
                    return self.send_json({"error": "Email already exists"}, 400)

            new_user = {
                "id": str(uuid.uuid4()),
                "fullname": fullname,
                "email": email,
                "username": username,
                "password": hash_password(password),
                "role": role,
                "created": datetime.datetime.now().isoformat(),
                "suspicionScore": 0,
                "examsTaken": 0,
                "status": "active"
            }
            users.append(new_user)
            write_json("users.json", users)

        sid = create_session(new_user)
        safe = {k: v for k, v in new_user.items() if k != "password"}
        return self.send_json({"success": True, "session": sid, "user": safe})

    def handle_login(self):
        data = self.read_body()
        identifier = data.get("identifier", "").strip()
        password = data.get("password", "")

        users = read_json("users.json")
        for u in users:
            if (u["username"] == identifier or u["email"] == identifier) and verify_password(password, u["password"]):
                sid = create_session(u)
                safe = {k: v for k, v in u.items() if k != "password"}
                return self.send_json({"success": True, "session": sid, "user": safe})
        return self.send_json({"error": "Invalid credentials"}, 401)

    def handle_logout(self):
        data = self.read_body()
        sid = data.get("session", "")
        sessions.pop(sid, None)
        return self.send_json({"success": True})

    def handle_session_check(self):
        sid = self.headers.get("X-Session-ID", "")
        session = get_session(sid)
        if not session:
            return self.send_json({"authenticated": False}, 401)
        users = read_json("users.json")
        for u in users:
            if u["username"] == session["username"]:
                safe = {k: v for k, v in u.items() if k != "password"}
                return self.send_json({"authenticated": True, "user": safe})
        return self.send_json({"authenticated": False}, 401)

    def handle_get_users(self):
        if not self.check_auth(require_admin=True): return
        users = read_json("users.json")
        safe = [{k: v for k, v in u.items() if k != "password"} for u in users]
        return self.send_json(safe)

    def handle_get_exams(self):
        session = self.check_auth()
        if not session: return
        exams = read_json("exams.json")
        if session.get("role") != "admin":
            # Strip the "answer" field from each question for security
            for exam in exams:
                if "questions" in exam:
                    for q in exam["questions"]:
                        q.pop("answer", None)
        return self.send_json(exams)

    def handle_get_logs(self):
        session = self.check_auth(require_admin=False)
        if not session: return
        logs = read_json("logs.json")
        if session.get("role") != "admin":
            # Normal users should only get announcements, or their own activity logs
            logs = [l for l in logs if l.get("type") == "announcement" or l.get("username") == session.get("username")]
        return self.send_json(logs)

    def handle_get_reports(self):
        session = self.check_auth(require_admin=False)
        if not session: return
        reports = read_json("reports.json")
        if session.get("role") != "admin":
            # Normal users should only get their own reports
            reports = [r for r in reports if r.get("username") == session.get("username")]
        return self.send_json(reports)

    def handle_run_ai_search(self):
        if not self.check_auth(require_admin=True): return
        try:
            result = ai_analysis.compare_algorithms()
            return self.send_json(result)
        except Exception as e:
            return self.send_json({"error": str(e)}, 500)

    def handle_get_stats(self):
        if not self.check_auth(require_admin=True): return
        users = read_json("users.json")
        logs = read_json("logs.json")
        exams = read_json("exams.json")
        flagged = [u for u in users if u.get("suspicionScore", 0) > 30]
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        alerts_today = [l for l in logs if l.get("timestamp", "").startswith(today)]
        return self.send_json({
            "totalUsers": len(users),
            "activeExams": len([e for e in exams if e.get("status") == "active"]),
            "flaggedStudents": len(flagged),
            "alertsToday": len(alerts_today)
        })

    def handle_log_activity(self):
        session = self.check_auth()
        if not session: return
        data = self.read_body()
        target_username = data.get("username", "unknown")
        
        # Enforce that students can only log their own activities to prevent IDOR
        if session.get("role") != "admin" and target_username != session.get("username"):
            return self.send_json({"error": "Forbidden"}, 403)

        logs = read_json("logs.json")
        entry = {
            "id": str(uuid.uuid4()),
            "username": target_username,
            "event": data.get("event", ""),
            "reason": data.get("reason", ""),
            "scoreDelta": data.get("scoreDelta", 0),
            "timestamp": datetime.datetime.now().isoformat()
        }
        logs.append(entry)
        write_json("logs.json", logs)

        # Update user suspicion score
        users = read_json("users.json")
        for u in users:
            if u["username"] == target_username:
                u["suspicionScore"] = u.get("suspicionScore", 0) + data.get("scoreDelta", 0)
                break
        write_json("users.json", users)
        return self.send_json({"success": True, "log": entry})

    def handle_submit_exam(self):
        session = self.check_auth()
        if not session: return
        data = self.read_body()
        target_username = data.get("username", "")

        # Enforce that students can only submit their own exam results to prevent IDOR
        if session.get("role") != "admin" and target_username != session.get("username"):
            return self.send_json({"error": "Forbidden"}, 403)

        exam_id = data.get("examId", "")
        answers = data.get("answers", {})

        # Calculate score on server side using correct answers from exams.json to prevent cheating
        exams = read_json("exams.json")
        exam = next((e for e in exams if e["id"] == exam_id), None)

        score_percentage = 0
        if exam and "questions" in exam and len(exam["questions"]) > 0:
            correct_count = 0
            for q in exam["questions"]:
                q_id = str(q["id"])
                user_ans = answers.get(q_id)
                if user_ans is None:
                    user_ans = answers.get(int(q["id"]))

                if user_ans is not None and int(user_ans) == int(q.get("answer", -1)):
                    correct_count += 1
            score_percentage = round((correct_count / len(exam["questions"])) * 100)
        else:
            score_percentage = data.get("score", 0)

        reports = read_json("reports.json")
        report = {
            "id": str(uuid.uuid4()),
            "username": target_username,
            "examId": exam_id,
            "answers": answers,
            "score": score_percentage,
            "suspicionScore": data.get("suspicionScore", 0),
            "traces": data.get("traces", []),
            "submittedAt": datetime.datetime.now().isoformat()
        }
        reports.append(report)
        write_json("reports.json", reports)

        users = read_json("users.json")
        for u in users:
            if u["username"] == target_username:
                u["examsTaken"] = u.get("examsTaken", 0) + 1
                break
        write_json("users.json", users)
        return self.send_json({"success": True, "report": report})

    def handle_delete_user(self):
        if not self.check_auth(require_admin=True): return
        data = self.read_body()
        uid = data.get("userId", "")
        users = read_json("users.json")
        users = [u for u in users if u["id"] != uid]
        write_json("users.json", users)
        return self.send_json({"success": True})

    def handle_announcement(self):
        if not self.check_auth(require_admin=True): return
        data = self.read_body()
        logs = read_json("logs.json")
        entry = {
            "id": str(uuid.uuid4()),
            "type": "announcement",
            "username": "admin",
            "event": "Announcement",
            "reason": data.get("message", ""),
            "scoreDelta": 0,
            "timestamp": datetime.datetime.now().isoformat()
        }
        logs.append(entry)
        write_json("logs.json", logs)
        return self.send_json({"success": True})

    def handle_update_profile(self):
        session = self.check_auth()
        if not session: return
        data = self.read_body()
        users = read_json("users.json")
        target_username = data.get("username")
        if session["role"] != "admin" and session["username"] != target_username:
            return self.send_json({"error": "Forbidden"}, 403)

        for u in users:
            if u["username"] == target_username:
                u["fullname"] = data.get("fullname", u["fullname"])
                u["email"] = data.get("email", u["email"])
                if data.get("newPassword"):
                    u["password"] = hash_password(data["newPassword"])
                break
        write_json("users.json", users)
        return self.send_json({"success": True})



    def handle_manage_exam(self):
        if not self.check_auth(require_admin=True): return
        data = self.read_body()
        action = data.get("action")
        exams = read_json("exams.json")
        if action == "create":
            new_exam = {
                "id": "exam_" + str(uuid.uuid4())[:8],
                "title": data.get("title", "New Exam"),
                "subject": data.get("subject", "General"),
                "duration": int(data.get("duration", 3600)),
                "totalQuestions": len(data.get("questions", [])),
                "status": data.get("status", "active"),
                "questions": data.get("questions", [])
            }
            exams.append(new_exam)
            write_json("exams.json", exams)
            return self.send_json({"success": True, "exam": new_exam})
        elif action == "edit":
            exam_id = data.get("id")
            for e in exams:
                if e["id"] == exam_id:
                    e["title"] = data.get("title", e["title"])
                    e["subject"] = data.get("subject", e["subject"])
                    e["duration"] = int(data.get("duration", e["duration"]))
                    e["status"] = data.get("status", e["status"])
                    if "questions" in data:
                        e["questions"] = data["questions"]
                        e["totalQuestions"] = len(data["questions"])
                    write_json("exams.json", exams)
                    return self.send_json({"success": True, "exam": e})
            return self.send_json({"error": "Exam not found"}, 404)
        elif action == "delete":
            exams = [e for e in exams if e["id"] != data.get("id")]
            write_json("exams.json", exams)
            return self.send_json({"success": True})
        return self.send_json({"error": "Invalid action"}, 400)

# ─── Server Start ────────────────────────────────────────────────────

if __name__ == "__main__":
    os.makedirs(DATA_DIR, exist_ok=True)
    for f in ["users.json", "logs.json", "exams.json", "reports.json"]:
        p = os.path.join(DATA_DIR, f)
        if not os.path.exists(p):
            with open(p, "w") as fh:
                json.dump([], fh)

    server = http.server.HTTPServer(("", PORT), ProctorHandler)
    print(f"""
==========================================================
   Intelligent Exam Proctoring Logic Server
   Running on http://localhost:{PORT}
   Press Ctrl+C to stop
==========================================================
    """)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        server.server_close()
