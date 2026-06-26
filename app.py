from flask import Flask, request, jsonify, render_template_string
from chatbot import process_message

app = Flask(__name__)
conversation_history = []

HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Appointment Booking Chatbot</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f5f5f5; display: flex; justify-content: center; align-items: center; height: 100vh; }
        .chat-container { width: 420px; height: 620px; background: white; border-radius: 16px; box-shadow: 0 4px 24px rgba(0,0,0,0.1); display: flex; flex-direction: column; overflow: hidden; }
        .chat-header { background: #1a1a1a; color: white; padding: 18px 20px; font-size: 15px; font-weight: 500; }
        .chat-header span { font-size: 12px; opacity: 0.6; display: block; margin-top: 2px; }
        .chat-messages { flex: 1; overflow-y: auto; padding: 20px; display: flex; flex-direction: column; gap: 12px; }
        .message { max-width: 80%; padding: 10px 14px; border-radius: 12px; font-size: 14px; line-height: 1.5; white-space: pre-wrap; }
        .user { background: #1a1a1a; color: white; align-self: flex-end; border-bottom-right-radius: 4px; }
        .bot { background: #f0f0f0; color: #1a1a1a; align-self: flex-start; border-bottom-left-radius: 4px; }
        .chat-input { display: flex; padding: 16px; gap: 10px; border-top: 1px solid #eee; }
        .chat-input input { flex: 1; padding: 10px 14px; border: 1px solid #ddd; border-radius: 8px; font-size: 14px; outline: none; }
        .chat-input input:focus { border-color: #1a1a1a; }
        .chat-input button { padding: 10px 18px; background: #1a1a1a; color: white; border: none; border-radius: 8px; font-size: 14px; cursor: pointer; }
        .chat-input button:hover { background: #333; }
    </style>
</head>
<body>
    <div class="chat-container">
        <div class="chat-header">
            Appointment Booking
            <span>Ask me to book, cancel, or check availability</span>
        </div>
        <div class="chat-messages" id="messages">
            <div class="message bot">Hi! I can help you book, cancel, or check available appointments. What would you like to do?</div>
        </div>
        <div class="chat-input">
            <input type="text" id="input" placeholder="Type a message..." onkeydown="if(event.key==='Enter') sendMessage()"/>
            <button onclick="sendMessage()">Send</button>
        </div>
    </div>
    <script>
        async function sendMessage() {
            const input = document.getElementById('input');
            const messages = document.getElementById('messages');
            const text = input.value.trim();
            if (!text) return;

            messages.innerHTML += `<div class="message user">${text}</div>`;
            input.value = '';
            messages.scrollTop = messages.scrollHeight;

            const res = await fetch('/chat', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({message: text})
            });
            const data = await res.json();
            messages.innerHTML += `<div class="message bot">${data.response}</div>`;
            messages.scrollTop = messages.scrollHeight;
        }
    </script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/chat", methods=["POST"])
def chat():
    global conversation_history
    user_message = request.json.get("message", "")
    response, conversation_history = process_message(user_message, conversation_history)
    return jsonify({"response": response})

if __name__ == "__main__":
    app.run(debug=True)