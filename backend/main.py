import eventlet
eventlet.monkey_patch()
from flask import Flask, request, jsonify
from flask_cors import CORS
import jwt
import datetime
from pymongo import MongoClient
from bson import ObjectId
import boto3

from flask_socketio import SocketIO, emit
from Utils.generate_code import generate_course_code

app = Flask(__name__)
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")


app.config['SECRET_KEY'] = 'your-secret-key'

MONGO_URI = "mongodb://localhost:27017/"
client = MongoClient(MONGO_URI)
db = client.engage
users_collection = db.users
courses_collection = db.courses
enrollments_collection = db.enrollments
sessions_collection = db.sessions
hand_raise_collection = db.hand_raises
selected_speakers_collection = db.selected_speakers


@app.route("/api/signup", methods=["POST"])
def signup():
    data = request.json
    email = data.get("email")

    if users_collection.find_one({"email": email}):
        return jsonify({"message": "User already exists!"}), 400

    user = {
        "name": data.get("name"),
        "email": email,
        "password": data.get("password"),
        "role": data.get("role")
    }

    users_collection.insert_one(user)
    return jsonify({"message": "Signup successful!"}), 201

@app.route("/api/login", methods=["POST"])
def login():
    data = request.json
    email = data.get("email")
    password = data.get("password")

    user = users_collection.find_one({"email": email})
    if not user or user["password"] != password:
        return jsonify({"message": "Invalid Credentials"}), 401

    role = user["role"]
    token = jwt.encode({
        "email": email,
        "role": role,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=1)
    }, app.config['SECRET_KEY'], algorithm="HS256")

    return jsonify({"token": token, "role": role, "email": email})

@app.route("/api/create-course", methods=["POST"])
def create_course():
    data = request.json
    courseTitle = data.get("courseTitle")
    email = data.get("email")
    intake = data.get("intake")
    year = data.get("year")

    if not courseTitle:
        return jsonify({"message": "Course title is required"}), 400

    code = generate_course_code(courseTitle, intake, year)

    course = {
        "title": courseTitle,
        "intake": intake,
        "year": year,
        "code": code,
        "dateCreated": datetime.datetime.utcnow().isoformat(),
        "participantCount": 0,
        "status": "active",
        "createdBy": email
    }

    courses_collection.insert_one(course)

    response_course = {
        "title": course["title"],
        "code": course["code"],
        "dateCreated": course["dateCreated"],
        "participantCount": course["participantCount"],
        "status": course["status"],
        "createdBy": course["createdBy"],
        "intake": course["intake"],
        "year": course["year"]
    }
    return jsonify({"message": "Course created successfully!", "course": response_course}), 201

@app.route("/api/courses", methods=["GET"])
def get_courses():
    email = request.args.get("email")
    if not email:
        return jsonify({"message": "Email is required"}), 400

    courses = list(courses_collection.find({"createdBy": email}, {"_id": 0}))
    if not courses:
        return jsonify({"message": "No courses available. Please create a course."}), 200

    return jsonify({"courses": courses}), 200

@app.route("/api/joined-courses", methods=["GET"])
def get_joined_courses():
    email = request.args.get("email")
    if not email:
        return jsonify({"message": "Email is required"}), 400

    enrolled = list(enrollments_collection.find({"email": email}))
    joined_codes = [e["courseCode"] for e in enrolled]

    if not joined_codes:
        return jsonify({"courses": []}), 200

    courses = list(courses_collection.find({"code": {"$in": joined_codes}}, {"_id": 0}))
    return jsonify({"courses": courses}), 200

@app.route("/api/join-course", methods=["POST"])
def join_course():
    data = request.json
    email = data.get("email")
    code = data.get("code")

    if not email or not code:
        return jsonify({"message": "Email and course code are required."}), 400

    course = courses_collection.find_one({"code": code})
    if not course:
        return jsonify({"message": "Invalid course code. Please check again."}), 404

    already_joined = enrollments_collection.find_one({"email": email, "courseCode": code})
    if already_joined:
        return jsonify({"message": "You have already joined this course."}), 400

    enrollments_collection.insert_one({
        "email": email,
        "courseCode": code,
        "joinedAt": datetime.datetime.utcnow().isoformat()
    })

    courses_collection.update_one({"code": code}, {"$inc": {"participantCount": 1}})
    return jsonify({"message": "Successfully joined the course!"}), 200

@app.route("/api/create-session", methods=["POST"])
def create_session():
    data = request.json
    session_name = data.get("sessionName")
    course_code = data.get("courseCode")
    email = data.get("email")
    date = data.get("date")

    if not all([session_name, course_code, email]):
        return jsonify({"message": "Missing required fields."}), 400

    course = courses_collection.find_one({"code": course_code, "createdBy": email})
    if not course:
        return jsonify({"message": "Invalid course or unauthorized access."}), 403

    session = {
        "sessionName": session_name,
        "courseCode": course_code,
        "createdBy": email,
        "date": date or datetime.datetime.utcnow().isoformat(),
        "isLive": False
    }

    sessions_collection.insert_one(session)
    return jsonify({"message": "Session created successfully."}), 201

@app.route("/api/all-sessions", methods=["GET"])
def get_all_sessions():
    email = request.args.get("email")
    if not email:
        return jsonify({"message": "Email is required"}), 400

    sessions = list(sessions_collection.find({"createdBy": email}))
    for session in sessions:
        session["_id"] = str(session["_id"])

    return jsonify({"sessions": sessions}), 200

@app.route("/api/sessions", methods=["GET"])
def get_sessions_by_course():
    course_code = request.args.get("courseCode")
    is_live = request.args.get("isLive")

    if not course_code:
        return jsonify({"message": "Course code is required"}), 400

    query = {"courseCode": course_code}
    if is_live == "true":
        query["isLive"] = True

    sessions = list(sessions_collection.find(query))  # <-- No projection, includes _id
    for session in sessions:
        session["_id"] = str(session["_id"])  # convert ObjectId to string

    return jsonify({"sessions": sessions}), 200


@app.route("/api/session/<session_id>/toggle-live", methods=["PATCH"])
def toggle_session_live(session_id):
    try:
        result = sessions_collection.find_one({"_id": ObjectId(session_id)})
        if not result:
            return jsonify({"message": "Session not found"}), 404

        new_status = not result.get("isLive", False)

        sessions_collection.update_one(
            {"_id": ObjectId(session_id)},
            {"$set": {"isLive": new_status}}
        )

        # Emit socket event to notify clients
        socketio.emit("session_status_updated", {
            "sessionId": session_id,
            "isLive": new_status
        })

        return jsonify({
            "message": f"Session {'activated' if new_status else 'deactivated'} successfully.",
            "isLive": new_status
        }), 200

    except Exception as e:
        return jsonify({"message": f"Error toggling session: {str(e)}"}), 500

@app.route("/api/session/<session_id>", methods=["GET"])
def get_session_by_id(session_id):
    try:
        session = sessions_collection.find_one({"_id": ObjectId(session_id)})
        if not session:
            return jsonify({"message": "Session not found"}), 404

        session["_id"] = str(session["_id"])
        return jsonify({"session": session}), 200
    except Exception as e:
        return jsonify({"message": f"Error fetching session: {str(e)}"}), 500


@app.route("/api/session/<session_id>/hand-raises", methods=["GET"])
def get_raised_hands(session_id):
    try:
        hands = list(hand_raise_collection.find({"sessionId": session_id}))
        enriched_hands = []

        for hand in hands:
            user = users_collection.find_one({"email": hand["email"]})
            enriched_hands.append({
                "_id": str(hand["_id"]),
                "email": hand["email"],
                "name": user["name"] if user else "Unknown"
            })

        return jsonify({"hands": enriched_hands}), 200
    except Exception as e:
        return jsonify({"message": f"Error fetching hand raises: {str(e)}"}), 500

@app.route("/api/raise-hand", methods=["POST"])
def raise_hand():
    data = request.json
    session_id = data.get("sessionId")
    email = data.get("email")

    if not all([session_id, email]):
        return jsonify({"message": "Missing required fields"}), 400

    # Avoid duplicate entries
    if db.hand_raises.find_one({"sessionId": session_id, "email": email}):
        return jsonify({"message": "Already raised"}), 200

    db.hand_raises.insert_one({
        "sessionId": session_id,
        "email": email,
        "raisedAt": datetime.datetime.utcnow()
    })

    # Fetch user's name from DB
    user = users_collection.find_one({"email": email})
    name = user["name"] if user else "Unknown"

    # 🔥 Emit the hand raise event to professors
    socketio.emit("hand_raised", {
        "sessionId": session_id,
        "email": email,
        "name": name
    })

    return jsonify({"message": "Hand raised successfully"}), 200

@app.route('/api/select-speaker', methods=['POST'])
def select_speaker():
    data = request.json
    session_id = data.get('sessionId')
    email = data.get('email')

    if not session_id or not email:
        return jsonify({'message': 'Missing sessionId or email'}), 400

    # Upsert the selected speaker for this session
    selected_speakers_collection.update_one(
        {'sessionId': session_id, 'email': email},
        {
            '$set': {
                'sessionId': session_id,
                'email': email,
                'selectedAt': datetime.datetime.utcnow()
            }
        },
        upsert=True
    )

    return jsonify({'message': 'Speaker selected successfully'}), 200

@app.route('/api/session/<session_id>/summary', methods=['GET'])
def get_session_summary(session_id):
    try:
        session = sessions_collection.find_one({"_id": ObjectId(session_id)})
        if not session:
            return jsonify({"message": "Session not found"}), 404

        hands = list(hand_raise_collection.find({"sessionId": session_id}))
        selected = list(selected_speakers_collection.find({"sessionId": session_id}))

        def enrich_with_name(entry):
            user = users_collection.find_one({"email": entry["email"]})
            return {
                "email": entry["email"],
                "name": user["name"] if user else "Unknown",
                "selectedAt": entry.get("selectedAt")
            }

        raised_students = [enrich_with_name(h) for h in hands]
        selected_speakers = [enrich_with_name(s) for s in selected]

        return jsonify({
            "session": {
                "sessionName": session["sessionName"],
                "courseCode": session["courseCode"],
                "date": session["date"]
            },
            "raisedStudents": raised_students,
            "selectedSpeakers": selected_speakers
        }), 200
    except Exception as e:
        return jsonify({"message": f"Failed to fetch summary: {str(e)}"}), 500


if __name__ == "__main__":
    socketio.run(app, debug=True, host="0.0.0.0", port=5000)

