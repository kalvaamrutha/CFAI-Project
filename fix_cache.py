with open('server.py', 'r') as f:
    content = f.read()

old_send_json = """    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())"""

new_send_json = """    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())"""

if old_send_json in content:
    content = content.replace(old_send_json, new_send_json)
    with open('server.py', 'w') as f:
        f.write(content)
    print("Fixed send_json")
else:
    print("Could not find send_json block")
