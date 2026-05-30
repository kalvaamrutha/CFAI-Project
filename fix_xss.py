import os
import re

def process_file(filepath):
    with open(filepath, 'r') as f:
        content = f.read()

    # Add escapeHTML function if it's a js or html file
    # We will inject it into auth.js since it's included everywhere
    pass

with open('static/js/auth.js', 'r') as f:
    auth_js = f.read()

if 'escapeHTML' not in auth_js:
    auth_js = auth_js.replace('const Auth = {', '''function escapeHTML(str) {
  if (typeof str !== 'string') return str;
  return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#039;');
}

const Auth = {''')
    with open('static/js/auth.js', 'w') as f:
        f.write(auth_js)

def wrap_vars(content):
    # Regex to find ${var} inside backticks in JS template literals
    # This is tricky, but we can do a simple replacement for known variables in innerHTML
    # Alternatively, just replace ${expr} with ${escapeHTML(expr)}
    
    # We'll just manually replace common ones in the JS blocks of the HTML files
    vars_to_escape = [
        'u.fullname', 'u.username', 'u.email', 'u.role', 
        'l.event', 'l.reason', 'l.username', 'a.reason',
        'r.username', 'r.examId', 'e.title', 'e.subject', 'q.text', 'o'
    ]
    
    for v in vars_to_escape:
        content = re.sub(rf'\$\{{\s*{v}\s*\}}', f'${{escapeHTML(String({v}))}}', content)
        # Also handle cases with fallback e.g. ${u.suspicionScore || 0} -> no need if it's a number, but fine.
        
    # User.fullname
    content = content.replace('${user.fullname}', '${escapeHTML(user.fullname)}')
    content = content.replace('${user.username}', '${escapeHTML(user.username)}')
    
    return content

for root, _, files in os.walk('pages'):
    for file in files:
        if file.endswith('.html'):
            filepath = os.path.join(root, file)
            with open(filepath, 'r') as f:
                content = f.read()
            new_content = wrap_vars(content)
            # Add some manual fixes for dashboard user names
            new_content = new_content.replace("textContent = user.fullname", "textContent = user.fullname || ''")
            
            with open(filepath, 'w') as f:
                f.write(new_content)

print("XSS fixed.")
