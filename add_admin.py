import json
import uuid
import hashlib
import datetime
import os

db_path = os.path.join('data', 'users.json')

with open(db_path, 'r') as f:
    users = json.load(f)

# check if admin exists
if not any(u.get('username') == 'admin' for u in users):
    salt = uuid.uuid4().hex
    password = 'admin'
    hashed = hashlib.sha256((password + salt).encode()).hexdigest()
    
    admin_user = {
        "id": str(uuid.uuid4()),
        "fullname": "System Admin",
        "email": "admin@example.com",
        "username": "admin",
        "password": f"{salt}${hashed}",
        "role": "admin",
        "created": datetime.datetime.now().isoformat(),
        "suspicionScore": 0,
        "examsTaken": 0,
        "status": "active"
    }
    users.append(admin_user)
    
    with open(db_path, 'w') as f:
        json.dump(users, f, indent=2)
