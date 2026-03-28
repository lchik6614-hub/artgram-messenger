from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import json
import os
from datetime import datetime

app = Flask(__name__)
CORS(app)

DB_FILE = 'database.json'

def load_db():
    if not os.path.exists(DB_FILE):
        return {"users": {}, "chats": []}
    try:
        with open(DB_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return {"users": {}, "chats": []}

def save_db(data):
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    db = load_db()
    username = data.get('username').replace('@', '').lower()
    
    if username in db['users']:
        return jsonify({"success": False, "message": "Юзернейм занят"}), 400
    
    db['users'][username] = {
        "username": username,
        "email": data.get('email'),
        "password": data.get('password'),
        "bio": data.get('bio'),
        "avatar": data.get('avatar'),
        "created_at": datetime.now().isoformat()
    }
    save_db(db)
    return jsonify({"success": True})

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    db = load_db()
    username = data.get('username').replace('@', '').lower()
    password = data.get('password')
    
    if username in db['users'] and db['users'][username]['password'] == password:
        user = db['users'][username].copy()
        user.pop('password', None)
        return jsonify({"success": True, "user": user})
    return jsonify({"success": False, "message": "Неверный логин или пароль"}), 401

@app.route('/api/search_user', methods=['POST'])
def search_user():
    data = request.json
    db = load_db()
    query = data.get('query').replace('@', '').lower()
    current_user = data.get('current_user', '').lower()
    
    found_users = []
    for uname, udata in db['users'].items():
        if query in uname and uname != current_user:
            found_users.append({
                "username": udata['username'],
                "bio": udata.get('bio', ''),
                "avatar": udata.get('avatar'),
                "is_user": True
            })
    
    for chat in db['chats']:
        if query in chat.get('name', '').lower() or query in chat.get('username', '').lower():
            if chat.get('type') in ['group', 'channel']:
                found_users.append({
                    "username": chat.get('username') or chat['name'],
                    "bio": chat.get('description', 'Чат'),
                    "avatar": chat.get('avatar'),
                    "is_chat": True,
                    "chat_id": chat['id'],
                    "type": chat['type']
                })
    
    return jsonify(found_users)

@app.route('/api/get_chats', methods=['POST'])
def get_chats():
    data = request.json
    username = data.get('username').lower()
    db = load_db()
    
    user_chats = []
    for chat in db['chats']:
        if chat.get('type') == 'private':
            if username in chat.get('participants', []):
                for participant in chat['participants']:
                    if participant != username:
                        if participant in db['users']:
                            chat['display_name'] = db['users'][participant]['username']
                            chat['display_avatar'] = db['users'][participant].get('avatar')
                        break
                user_chats.append(chat)
        else:
            if username in chat.get('participants', []) or chat.get('owner') == username:
                user_chats.append(chat)
    
    return jsonify(user_chats)

@app.route('/api/start_chat', methods=['POST'])
def start_chat():
    data = request.json
    db = load_db()
    user1 = data.get('user1').lower()
    user2 = data.get('user2').lower()
    
    for chat in db['chats']:
        if chat.get('type') == 'private':
            participants = chat.get('participants', [])
            if user1 in participants and user2 in participants:
                return jsonify({"success": True, "chat_id": chat['id']})
    
    new_chat = {
        "id": str(datetime.now().timestamp()),
        "name": user2,
        "type": "private",
        "participants": [user1, user2],
        "messages": [],
        "avatar": None
    }
    db['chats'].insert(0, new_chat)
    save_db(db)
    return jsonify({"success": True, "chat_id": new_chat['id']})

@app.route('/api/send_message', methods=['POST'])
def send_message():
    data = request.json
    db = load_db()
    
    chat_id = data.get('chat_id')
    chat_index = next((i for i, c in enumerate(db['chats']) if c['id'] == chat_id), None)
    
    if chat_index is not None:
        new_msg = {
            "id": str(datetime.now().timestamp()),
            "text": data.get('text'),
            "from": data.get('from_user').lower(),
            "time": datetime.now().strftime("%H:%M"),
            "type": data.get('type', 'text'),
            "data": data.get('data'),
            "fileName": data.get('fileName')
        }
        db['chats'][chat_index]['messages'].append(new_msg)
        save_db(db)
        return jsonify({"success": True, "message_count": len(db['chats'][chat_index]['messages'])})
    return jsonify({"success": False}), 404

@app.route('/api/get_messages', methods=['POST'])
def get_messages():
    data = request.json
    db = load_db()
    
    chat_id = data.get('chat_id')
    chat = next((c for c in db['chats']) if c['id'] == chat_id), None)
    
    if chat:
        return jsonify({
            "success": True,
            "messages": chat['messages'],
            "count": len(chat['messages'])
        })
    return jsonify({"success": False, "messages": [], "count": 0})

@app.route('/api/create_chat', methods=['POST'])
def create_chat():
    data = request.json
    db = load_db()
    
    new_chat = {
        "id": str(datetime.now().timestamp()),
        "name": data.get('name'),
        "username": data.get('username'),
        "type": data.get('type'),
        "owner": data.get('owner').lower(),
        "participants": [data.get('owner').lower()],
        "avatar": data.get('avatar'),
        "description": data.get('description'),
        "subscribers": 1,
        "messages": []
    }
    db['chats'].insert(0, new_chat)
    save_db(db)
    return jsonify({"success": True})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)