with open('server.py', 'r') as f:
    content = f.read()

hash_old = """def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()"""

hash_new = """def hash_password(password, salt=None):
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
        return hashlib.sha256(password.encode()).hexdigest() == hashed_password"""

content = content.replace(hash_old, hash_new)

# Update login check
login_old = """            if (u["username"] == identifier or u["email"] == identifier) and u["password"] == hashed:"""
login_new = """            if (u["username"] == identifier or u["email"] == identifier) and verify_password(password, u["password"]):"""

content = content.replace("hashed = hash_password(password)\n        for u in users:\n" + login_old, "for u in users:\n" + login_new)

with open('server.py', 'w') as f:
    f.write(content)
