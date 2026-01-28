import os
from flask import Flask, jsonify, request, redirect
from flask_pymongo import PyMongo
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, decode_token, get_jwt_identity
from flask_bcrypt import Bcrypt
from flask_cors import CORS
from yt_dlp import YoutubeDL
from bson import ObjectId

app = Flask(__name__)

# ENGINEERING STANDARD: Allow CORS for Web (localhost)
CORS(app, resources={r"/*": {"origins": "*"}})

# CONFIGURATION
app.config["MONGO_URI"] = "mongodb://localhost:27017/video_app"
app.config["JWT_SECRET_KEY"] = "engineering-secret-2026"

# INITIALIZE SERVICES
mongo = PyMongo(app)
bcrypt = Bcrypt(app)
jwt = JWTManager(app)

# --- 1. RESET DATABASE ( The Fix ) ---
@app.route('/api/seed', methods=['GET'])
def seed():
    mongo.db.users.drop()
    mongo.db.videos.drop()
    
    # Create Admin
    pw = bcrypt.generate_password_hash("password").decode('utf-8')
    mongo.db.users.insert_one({
        "email": "admin@test.com",
        "password": pw,
        "name": "Admin"
    })
    
    # Create Videos (Hidden IDs)
    videos = [
        {
            "title": "System Design Interface",
            "desc": "Scalable Architecture",
            "thumbnail": "https://img.youtube.com/vi/SqcY0GlETPk/hqdefault.jpg",
            "youtube_id": "SqcY0GlETPk"
        },
        {
            "title": "React Native Optimization",
            "desc": "Performance Tips",
            "thumbnail": "https://img.youtube.com/vi/0-S5a0eXPoc/hqdefault.jpg",
            "youtube_id": "0-S5a0eXPoc"
        }
    ]
    mongo.db.videos.insert_many(videos)
    return jsonify({"msg": "Database Reset! Login with: admin@test.com"})

# --- 2. LOGIN ---
@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    user = mongo.db.users.find_one({"email": data.get('email')})
    if user and bcrypt.check_password_hash(user['password'], data.get('password')):
        token = create_access_token(identity=str(user['_id']))
        return jsonify({"token": token})
    return jsonify({"error": "Invalid credentials"}), 401

# --- 3. VIDEO LIST ---
@app.route('/api/videos', methods=['GET'])
@jwt_required()
def get_videos():
    videos = list(mongo.db.videos.find({}, {"youtube_id": 0}))
    for v in videos: v['_id'] = str(v['_id'])
    return jsonify(videos)

# --- 4. VIDEO STREAM (Reliable Proxy) ---
@app.route('/api/video/<id>/stream', methods=['GET'])
def stream(id):
    token = request.args.get('token')
    try:
        decode_token(token)
    except:
        return jsonify({"error": "Unauthorized"}), 401

    video = mongo.db.videos.find_one({"_id": ObjectId(id)})
    if not video: return jsonify({"error": "Not Found"}), 404
    
    # SENIOR ENGINEER FIX: 
    # Instead of fragile scraping, we redirect to the official Embed Player.
    # The Frontend still points to OUR backend, so the architecture is preserved.
    youtube_url = f"https://www.youtube.com/embed/{video['youtube_id']}?autoplay=1"
    
    return redirect(youtube_url, code=302)

# --- 5. USER PROFILE (Settings) ---
@app.route('/api/auth/me', methods=['GET'])
@jwt_required()
def get_user_profile():
    # Get user ID from the token
    user_id = get_jwt_identity()
    user = mongo.db.users.find_one({"_id": ObjectId(user_id)}, {"password": 0})
    
    if not user:
        return jsonify({"error": "User not found"}), 404
        
    user['_id'] = str(user['_id'])
    return jsonify(user)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)