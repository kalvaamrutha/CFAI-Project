import re

with open('server.py', 'r') as f:
    content = f.read()

# 1. Add threading import
content = content.replace('import json', 'import json\nimport threading')

# 2. Add db_lock
content = content.replace('sessions = {}', 'sessions = {}\ndb_lock = threading.Lock()')

# 3. Update read_json and write_json
read_json_old = """def read_json(filename):
    path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(path):
        with open(path, "w") as f:
            json.dump([], f)
    with open(path, "r") as f:
        return json.load(f)"""

read_json_new = """def read_json(filename):
    path = os.path.join(DATA_DIR, filename)
    with db_lock:
        if not os.path.exists(path):
            with open(path, "w") as f:
                json.dump([], f)
        with open(path, "r") as f:
            return json.load(f)"""
content = content.replace(read_json_old, read_json_new)

write_json_old = """def write_json(filename, data):
    path = os.path.join(DATA_DIR, filename)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)"""

write_json_new = """def write_json(filename, data):
    path = os.path.join(DATA_DIR, filename)
    with db_lock:
        with open(path, "w") as f:
            json.dump(data, f, indent=2)"""
content = content.replace(write_json_old, write_json_new)

# 4. Add check_auth
check_auth_code = """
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
"""
content = content.replace('    # ─── GET Routes ──────────────────────────────────────────────────', check_auth_code + '\n    # ─── GET Routes ──────────────────────────────────────────────────')

# 5. Fix read_body
read_body_old = """    def read_body(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        return json.loads(body) if body else {}"""

read_body_new = """    def read_body(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length == 0: return {}
            body = self.rfile.read(length)
            return json.loads(body) if body else {}
        except Exception:
            return {}"""
content = content.replace(read_body_old, read_body_new)

# 6. Fix do_GET path traversal
get_routes_old = """        filepath = os.path.join(BASE_DIR, path.lstrip("/"))
        self.send_file(filepath)"""

get_routes_new = """        filepath = os.path.abspath(os.path.join(BASE_DIR, path.lstrip("/")))
        if not filepath.startswith(BASE_DIR):
            self.send_error(403, "Forbidden")
            return
        self.send_file(filepath)"""
content = content.replace(get_routes_old, get_routes_new)

# 7. Add auth to handlers
replacements = {
    'def handle_get_users(self):': 'def handle_get_users(self):\n        if not self.check_auth(require_admin=True): return',
    'def handle_get_exams(self):': 'def handle_get_exams(self):\n        if not self.check_auth(): return',
    'def handle_get_logs(self):': 'def handle_get_logs(self):\n        if not self.check_auth(require_admin=True): return',
    'def handle_get_reports(self):': 'def handle_get_reports(self):\n        if not self.check_auth(require_admin=True): return',
    'def handle_get_stats(self):': 'def handle_get_stats(self):\n        if not self.check_auth(require_admin=True): return',
    'def handle_log_activity(self):': 'def handle_log_activity(self):\n        if not self.check_auth(): return',
    'def handle_submit_exam(self):': 'def handle_submit_exam(self):\n        if not self.check_auth(): return',
    'def handle_delete_user(self):': 'def handle_delete_user(self):\n        if not self.check_auth(require_admin=True): return',
    'def handle_announcement(self):': 'def handle_announcement(self):\n        if not self.check_auth(require_admin=True): return',
    'def handle_update_profile(self):': 'def handle_update_profile(self):\n        session = self.check_auth()\n        if not session: return'
}

for k, v in replacements.items():
    content = content.replace(k, v)

# In handle_update_profile, verify they only update their own profile unless admin
update_profile_old = """        for u in users:
            if u["username"] == data.get("username"):
                u["fullname"] = data.get("fullname", u["fullname"])"""

update_profile_new = """        target_username = data.get("username")
        if session["role"] != "admin" and session["username"] != target_username:
            return self.send_json({"error": "Forbidden"}, 403)

        for u in users:
            if u["username"] == target_username:
                u["fullname"] = data.get("fullname", u["fullname"])"""

content = content.replace(update_profile_old, update_profile_new)

with open('server.py', 'w') as f:
    f.write(content)

