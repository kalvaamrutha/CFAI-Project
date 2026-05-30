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

print("==================================================")
print("RUNNING SECURITY HARDENING & BUG VERIFICATION TESTS")
print("==================================================")

# Test 1: Registering as Admin WITHOUT correct access code must fail
print("\nTest 1: Registering as Admin WITHOUT correct access code...")
malicious_admin_data = {
    "fullname": "Hacker Admin",
    "email": "hacker@evil.com",
    "username": "hacker_admin_" + str(uuid.uuid4())[:6],
    "password": "password123",
    "confirmPassword": "password123",
    "role": "admin",
    "adminCode": "wrong_code"
}
res, status = request('POST', '/api/register', malicious_admin_data)
if status == 400 and "Invalid admin registration code" in res:
    print("  [PASS] Server blocked unauthorized admin registration!")
else:
    print(f"  [FAIL] Expected 400 with 'Invalid admin registration code', but got status {status}: {res}")
    exit(1)


# Test 2: Registering as Admin WITH correct access code must succeed
print("\nTest 2: Registering as Admin WITH correct access code...")
valid_admin_data = {
    "fullname": "Authorized Admin",
    "email": "authorized_admin_" + str(uuid.uuid4())[:6] + "@proctor.com",
    "username": "auth_admin_" + str(uuid.uuid4())[:6],
    "password": "password123",
    "confirmPassword": "password123",
    "role": "admin",
    "adminCode": "admin123"
}
res, status = request('POST', '/api/register', valid_admin_data)
if status == 200:
    admin_session = json.loads(res)["session"]
    print("  [PASS] Authorized admin registered successfully!")
else:
    print(f"  [FAIL] Failed to register authorized admin: {res}")
    exit(1)


# Test 3: Standard student registration
print("\nTest 3: Registering a standard student...")
student_username = "student_" + str(uuid.uuid4())[:6]
student_data = {
    "fullname": "Joe Student",
    "email": student_username + "@student.com",
    "username": student_username,
    "password": "password123",
    "confirmPassword": "password123",
    "role": "user"
}
res, status = request('POST', '/api/register', student_data)
if status == 200:
    student_session = json.loads(res)["session"]
    print("  [PASS] Student registered successfully!")
else:
    print(f"  [FAIL] Failed to register student: {res}")
    exit(1)


# Test 4: Verify that student CANNOT see correct answers in exam fetch
print("\nTest 4: Verifying that student exam list does NOT contain correct answers...")
res, status = request('GET', '/api/exams', headers={"X-Session-ID": student_session})
if status == 200:
    exams = json.loads(res)
    has_answers = False
    for e in exams:
        for q in e.get("questions", []):
            if "answer" in q:
                has_answers = True
                break
    if not has_answers:
        print("  [PASS] Correct answers are successfully stripped from the exams list for students!")
    else:
        print("  [FAIL] Security vulnerability: Correct answers are visible to students!")
        exit(1)
else:
    print(f"  [FAIL] Failed to fetch exams: {res}")
    exit(1)


# Test 5: Verify server-side score calculation and cheating mitigation
print("\nTest 5: Verifying server-side score calculation...")
# Create an exam with 2 questions first using admin session
exam_data = {
    "action": "create",
    "title": "Dual Q Exam",
    "subject": "CS",
    "duration": 600,
    "questions": [
        {"id": 1, "text": "Q1?", "options": ["A", "B"], "answer": 0},
        {"id": 2, "text": "Q2?", "options": ["X", "Y"], "answer": 1}
    ]
}
create_res, status = request('POST', '/api/manage-exam', exam_data, {"X-Session-ID": admin_session})
exam_id = json.loads(create_res)["exam"]["id"]

# Student submits answers: answering Q1 correct (0) and Q2 wrong (0)
# Even if they pass score=100, the server must calculate the true score as 50%
attempt_data = {
    "username": student_username,
    "examId": exam_id,
    "answers": {"1": 0, "2": 0},
    "score": 100,  # Cheat attempt
    "suspicionScore": 0,
    "traces": []
}
res, status = request('POST', '/api/submit-exam', attempt_data, {"X-Session-ID": student_session})
if status == 200:
    report = json.loads(res)["report"]
    calculated_score = report["score"]
    if calculated_score == 50:
        print("  [PASS] Server ignored client-supplied score and calculated correct score (50%)!")
    else:
        print(f"  [FAIL] Server accepted cheat score or calculated wrong: {calculated_score}%")
        exit(1)
else:
    print(f"  [FAIL] Failed to submit exam: {res}")
    exit(1)


# Test 6: Verify student profile updates pass authentication (X-Session-ID fix)
print("\nTest 6: Verifying student profile update works with X-Session-ID...")
profile_data = {
    "username": student_username,
    "fullname": "Joe Updated Student",
    "email": student_username + "@updated.com"
}
res, status = request('POST', '/api/update-profile', profile_data, {"X-Session-ID": student_session})
if status == 200 and json.loads(res).get("success"):
    print("  [PASS] Profile updated successfully with authentication!")
else:
    print(f"  [FAIL] Profile update failed: {res}")
    exit(1)


# Test 7: Verify IDOR prevention for logging other user activities
print("\nTest 7: Verifying IDOR prevention in log-activity...")
# Student attempts to log a fake activity for another student
fake_log_data = {
    "username": "some_other_student",
    "event": "Tab Switch",
    "reason": "Malicious injection",
    "scoreDelta": 50
}
res, status = request('POST', '/api/log-activity', fake_log_data, {"X-Session-ID": student_session})
if status == 403:
    print("  [PASS] Server blocked student from logging activity for another user!")
else:
    print(f"  [FAIL] IDOR vulnerability: Server allowed logging activity for another user: {res}")
    exit(1)


# Test 8: Verify IDOR prevention for fetching other user's reports/history
print("\nTest 8: Verifying IDOR prevention in reports fetching...")
res, status = request('GET', '/api/reports', headers={"X-Session-ID": student_session})
if status == 200:
    reports = json.loads(res)
    is_fully_clean = True
    for r in reports:
        if r.get("username") != student_username:
            is_fully_clean = False
            break
    if is_fully_clean:
        print("  [PASS] Student can only retrieve their own reports. Data leak prevented!")
    else:
        print("  [FAIL] IDOR vulnerability: Student can see other users' exam reports!")
        exit(1)
else:
    print(f"  [FAIL] Failed to fetch reports: {res}")
    exit(1)

print("\n==================================================")
print("ALL TESTS PASSED SUCCESSFULLY!")
print("==================================================")
