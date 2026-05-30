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

print("2. Fetching exams...")
exams_res, status = request('GET', '/api/exams', headers={"X-Session-ID": admin_session})
if status != 200:
    print(f"Failed to fetch exams: {exams_res}")
    exit(1)
exams = json.loads(exams_res)

if not exams:
    print("No exams to delete.")
    exit(0)

exam_to_delete = exams[0]["id"]
print(f"Attempting to delete exam {exam_to_delete}")

print("3. Deleting exam...")
del_data = {
    "action": "delete",
    "id": exam_to_delete
}
del_res, status = request('POST', '/api/manage-exam', del_data, {"X-Session-ID": admin_session})
print(f"Status: {status}")
print(f"Response: {del_res}")

print("4. Verifying deletion...")
exams_res, status = request('GET', '/api/exams', headers={"X-Session-ID": admin_session})
exams_after = json.loads(exams_res)

still_exists = any(e["id"] == exam_to_delete for e in exams_after)
if still_exists:
    print("DELETE FAILED: Exam is still in the database!")
else:
    print("DELETE SUCCESSFUL: Exam was removed from the database.")
