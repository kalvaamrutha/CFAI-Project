with open('server.py', 'r') as f:
    content = f.read()

# Add route
route_old = """        elif path == "/api/update-profile":
            return self.handle_update_profile()"""
route_new = """        elif path == "/api/update-profile":
            return self.handle_update_profile()
        elif path == "/api/manage-exam":
            return self.handle_manage_exam()"""
content = content.replace(route_old, route_new)

# Add handler method
handler_code = """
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
"""

# Insert right before `# ─── Server Start`
content = content.replace("# ─── Server Start", handler_code + "\n# ─── Server Start")

with open('server.py', 'w') as f:
    f.write(content)
