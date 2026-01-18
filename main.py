import os
import google.generativeai as genai
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

# Define the file to store the API key
KEY_FILE = "api_key.txt"

# --- HTML CONTENT (upgraded with slide menu + dark mode) ---
HTML_CONTENT = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Gemini Chatbot — Julu</title>
    <style>
        :root{
            --bg: #f0f2f5;
            --panel: #ffffff;
            --text: #111827;
            --muted: #6b7280;
            --accent: #0084ff;
            --user-bg: #0084ff;
            --bot-bg: #e4e6eb;
        }
        [data-theme="dark"]{
            --bg: #0b1220;
            --panel: #0f1724;
            --text: #e6eef8;
            --muted: #94a3b8;
            --accent: #4f9cff;
            --user-bg: #4f9cff;
            --bot-bg: #0b2136;
        }
        *{box-sizing:border-box}
        body{
            margin:0;
            font-family: Inter, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial;
            background:var(--bg);
            color:var(--text);
            height:100vh;
            display:flex;
            align-items:stretch;
        }
        .container{
            margin:auto;
            width:100%;
            max-width:900px;
            height:90vh;
            display:flex;
            border-radius:16px;
            overflow:hidden;
            box-shadow:0 10px 30px rgba(2,6,23,0.15);
            background:linear-gradient(180deg, rgba(255,255,255,0.02), rgba(0,0,0,0.02));
        }
        .left-panel{
            width:320px;
            background:var(--panel);
            padding:18px;
            display:flex;
            flex-direction:column;
            gap:12px;
            border-right:1px solid rgba(0,0,0,0.04);
        }
        .brand{font-weight:700;font-size:18px}
        .menu-section{background:transparent;padding:8px;border-radius:10px}
        .menu-btn{display:flex;align-items:center;justify-content:space-between;padding:10px;border-radius:10px;cursor:pointer}
        .small{font-size:13px;color:var(--muted)}
        .chat-area{flex:1;display:flex;flex-direction:column;background:transparent}
        .chat-box{flex:1;padding:18px;overflow:auto;background:var(--panel)}
        .message{max-width:78%;padding:10px 14px;border-radius:14px;margin-bottom:12px;line-height:1.4}
        .user{margin-left:auto;background:var(--user-bg);color:#fff;border-bottom-right-radius:4px}
        .bot{margin-right:auto;background:var(--bot-bg);color:var(--text);border-bottom-left-radius:4px}
        .chat-input{display:flex;padding:14px;background:var(--panel);gap:10px}
        .chat-input input{flex:1;padding:12px;border-radius:999px;border:1px solid rgba(0,0,0,0.08);background:transparent;color:var(--text)}
        .btn{padding:10px 14px;border-radius:999px;border:none;background:var(--accent);color:#fff;font-weight:600;cursor:pointer}

        /* Floating slide menu button (Option D: modern floating button) */
        .floating-menu{position:fixed;left:18px;top:18px;z-index:9999}
        .floating-menu button{width:52px;height:52px;border-radius:50%;border:none;background:var(--accent);color:#fff;font-size:22px;box-shadow:0 8px 20px rgba(2,6,23,0.2);cursor:pointer}

        /* Slide menu overlay */
        .slide-menu{position:fixed;left:0;top:0;height:100%;width:280px;background:var(--panel);transform:translateX(-320px);transition:transform .28s cubic-bezier(.2,.9,.3,1);box-shadow:8px 0 30px rgba(2,6,23,0.12);z-index:9998;padding:18px}
        .slide-menu.open{transform:translateX(0)}
        .slide-menu h3{margin:0 0 8px 0}
        .menu-item{padding:10px;border-radius:8px;cursor:pointer;display:flex;align-items:center;justify-content:space-between}
        .menu-item:hover{background:rgba(0,0,0,0.03)}

        /* API key input inline */
        .api-row{display:flex;gap:8px;align-items:center}
        .api-row input{flex:1;padding:8px;border-radius:8px;border:1px solid rgba(0,0,0,0.08)}

        /* small responsive */
        @media (max-width:880px){
            .container{max-width:100%;height:100vh;border-radius:0}
            .left-panel{display:none}
        }
    </style>
</head>
<body>
    <div class="floating-menu">
        <button id="open-menu" title="Open menu">≡</button>
    </div>
    <div class="slide-menu" id="slideMenu" aria-hidden="true">
        <h3>Settings</h3>
        <div class="small">API Key</div>
        <div style="height:8px"></div>
        <div class="api-row">
            <input id="menu-api-key" placeholder="Enter Gemini API key" type="password" />
            <button class="btn" id="menu-save-key">Save</button>
        </div>
        <div style="height:10px"></div>
        <div class="menu-item" id="menu-delete-key">Delete saved API key</div>
        <div style="height:12px"></div>
        <div class="menu-item" id="theme-toggle-row">
            <span>Theme</span>
            <label style="display:flex;align-items:center;gap:8px">
                <input type="checkbox" id="theme-toggle"> <span class="small" id="theme-label">Dark</span>
            </label>
        </div>
        <div style="height:12px"></div>
        <div class="menu-item" id="menu-about">About</div>
        <div style="height:10px"></div>
        <div class="small" id="key-status">Status: checking...</div>
    </div>

    <div class="container">
        <div class="left-panel">
            <div class="brand">My Gemini Chatbot</div>
            <div class="small">By Julu &amp; Janu</div>
            <div style="height:12px"></div>
            <div class="menu-section">
                <div class="menu-item" id="new-chat">New Chat</div>
                <div class="menu-item" id="save-chat">Save Chat (coming)</div>
                <div class="menu-item" id="about">About</div>
            </div>
            <div style="flex:1"></div>
            <div class="small">Made with 💚 by Julu</div>
        </div>

        <div class="chat-area">
            <div class="chat-box" id="chat-box">
                <div class="message bot">Hello! How can I help you today?</div>
            </div>
            <div class="chat-input">
                <input id="user-input" placeholder="Type your message..." autocomplete="off" />
                <button id="send-btn" class="btn">Send</button>
            </div>
        </div>
    </div>

    <script>
        // --- Theme handling ---
        const root = document.documentElement;
        const body = document.body;
        const themeToggle = document.getElementById('theme-toggle');
        const themeLabel = document.getElementById('theme-label');

        function applyTheme(theme){
            if(theme === 'dark'){
                document.documentElement.setAttribute('data-theme','dark');
                themeToggle.checked = true;
                themeLabel.textContent = 'Dark';
            } else {
                document.documentElement.removeAttribute('data-theme');
                themeToggle.checked = false;
                themeLabel.textContent = 'Light';
            }
            try{ localStorage.setItem('julu_theme', theme); }catch(e){}
        }

        const savedTheme = localStorage.getItem('julu_theme') || 'light';
        applyTheme(savedTheme);

        themeToggle.addEventListener('change', ()=>{
            applyTheme(themeToggle.checked ? 'dark' : 'light');
        });

        // --- Slide menu ---
        const slideMenu = document.getElementById('slideMenu');
        const openMenuBtn = document.getElementById('open-menu');
        openMenuBtn.addEventListener('click', ()=>{
            slideMenu.classList.toggle('open');
            slideMenu.setAttribute('aria-hidden', !slideMenu.classList.contains('open'));
        });

        // Close menu when clicking outside
        document.addEventListener('click', (e)=>{
            if(!slideMenu.contains(e.target) && !openMenuBtn.contains(e.target)){
                slideMenu.classList.remove('open');
            }
        });

        // --- Chat logic ---
        const chatBox = document.getElementById('chat-box');
        const userInput = document.getElementById('user-input');
        const sendBtn = document.getElementById('send-btn');

        function addMessage(text, sender, id=null){
            const el = document.createElement('div');
            el.classList.add('message', sender);
            el.innerHTML = text;
            if(id) el.id = id;
            chatBox.appendChild(el);
            chatBox.scrollTop = chatBox.scrollHeight;
        }

        async function sendMessage(){
            const messageText = userInput.value.trim();
            if(!messageText) return;
            addMessage(messageText, 'user');
            userInput.value = '';
            addMessage('<i>Typing...</i>', 'bot', 'typing-indicator');
            try{
                const res = await fetch('/chat',{
                    method:'POST',
                    headers:{'Content-Type':'application/json'},
                    body: JSON.stringify({prompt: messageText})
                });
                const data = await res.json();
                const typing = document.getElementById('typing-indicator'); if(typing) typing.remove();
                if(res.ok){
                    addMessage(data.response, 'bot');
                } else {
                    addMessage(`<b>Error:</b> ${data.error||'Unknown error'}`,'bot');
                }
            }catch(e){
                const typing = document.getElementById('typing-indicator'); if(typing) typing.remove();
                addMessage('<b>Error:</b> Could not connect to server.','bot');
            }
        }

        sendBtn.addEventListener('click', sendMessage);
        userInput.addEventListener('keydown', (e)=>{ if(e.key==='Enter') sendMessage(); });

        // --- API key management in menu ---
        const menuApiInput = document.getElementById('menu-api-key');
        const menuSaveBtn = document.getElementById('menu-save-key');
        const menuDelete = document.getElementById('menu-delete-key');
        const keyStatus = document.getElementById('key-status');

        async function refreshKeyStatus(){
            try{
                const res = await fetch('/check_key');
                const data = await res.json();
                if(res.ok && data.exists){
                    keyStatus.textContent = 'Status: API key is saved.';
                } else {
                    keyStatus.textContent = 'Status: No API key found.';
                }
            }catch(e){ keyStatus.textContent = 'Status: Unknown'; }
        }

        menuSaveBtn.addEventListener('click', async ()=>{
            const k = menuApiInput.value.trim();
            if(!k){ alert('Enter API key'); return; }
            try{
                const res = await fetch('/save_key', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({api_key:k})});
                const data = await res.json();
                if(res.ok){ menuApiInput.value=''; keyStatus.textContent='Status: API key saved.'; alert('Saved'); }
                else alert('Error: '+(data.message||'Failed'));
            }catch(e){ alert('Network error'); }
        });

        menuDelete.addEventListener('click', async ()=>{
            if(!confirm('Delete saved API key?')) return;
            try{
                const res = await fetch('/delete_key',{method:'POST'});
                const data = await res.json();
                if(res.ok){ keyStatus.textContent='Status: API key deleted.'; alert('Deleted'); }
                else alert('Delete failed');
            }catch(e){ alert('Network error'); }
        });

        document.getElementById('about').addEventListener('click', ()=>{ alert('My Gemini Chatbot by Julu & Janu'); });
        document.getElementById('menu-about').addEventListener('click', ()=>{ alert('My Gemini Chatbot by Julu & Janu'); });

        // On load
        refreshKeyStatus();
    </script>
</body>
</html>
"""

# --- 2. API Key Management (same as before) ---

def save_key(key):
    """Saves the API key to a file."""
    try:
        with open(KEY_FILE, "w") as f:
            f.write(key)
        return True
    except Exception as e:
        print(f"Error saving key: {e}")
        return False


def load_key():
    """Loads the API key from a file."""
    try:
        if os.path.exists(KEY_FILE):
            with open(KEY_FILE, "r") as f:
                return f.read().strip()
    except Exception as e:
        print(f"Error loading key: {e}")
    return None


def delete_key():
    """Deletes the API key file."""
    try:
        if os.path.exists(KEY_FILE):
            os.remove(KEY_FILE)
        return True
    except Exception as e:
        print(f"Error deleting key: {e}")
        return False

# --- 3. Flask Routes ---

@app.route('/')
def index():
    """Renders the main chat page from the string variable."""
    api_key_exists = load_key() is not None
    return render_template_string(HTML_CONTENT, api_key_exists=api_key_exists)

@app.route('/save_key', methods=['POST'])
def handle_save_key():
    data = request.get_json()
    api_key = data.get('api_key')
    if not api_key:
        return jsonify({"status": "error", "message": "No API key provided."}), 400
    if save_key(api_key):
        return jsonify({"status": "success", "message": "API key saved."})
    else:
        return jsonify({"status": "error", "message": "Failed to save API key."}), 500

@app.route('/delete_key', methods=['POST'])
def handle_delete_key():
    if delete_key():
        return jsonify({"status": "success", "message": "API key deleted."})
    else:
        return jsonify({"status": "error", "message": "Failed to delete API key."}), 500

@app.route('/check_key', methods=['GET'])
def check_key():
    exists = load_key() is not None
    return jsonify({"exists": exists})

@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json()
    prompt = data.get('prompt')
    if not prompt:
        return jsonify({"error": "No prompt provided."}), 400

    api_key = load_key()
    if not api_key:
        return jsonify({"error": "API key not set. Please save your API key first."}), 400

    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.0-flash')
        response = model.generate_content(prompt)
        return jsonify({"response": response.text})
    except Exception as e:
        return jsonify({"error": f"An error occurred: {str(e)}"}), 500

# --- 4. Run the App (only for local/dev) ---
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)