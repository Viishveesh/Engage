import eventlet
import uuid
from flask import Flask, request, jsonify
from flask_cors import CORS
import jwt
from datetime import datetime, timedelta
import boto3
from boto3.dynamodb.conditions import Key, Attr
from flask_socketio import SocketIO, emit
from Utils.generate_code import generate_course_code

# Initialize app
app = Flask(__name__)
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")
app.config['SECRET_KEY'] = 'your-secret-key'

# Initialize DynamoDB tables
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')  # Update region as needed
users_table = dynamodb.Table('UsersTable')
courses_table = dynamodb.Table('CoursesTable')
enrollments_table = dynamodb.Table('EnrollmentsTable')
sessions_table = dynamodb.Table('SessionsTable')
hand_raises_table = dynamodb.Table('HandRaisesTable')
selected_speakers_table = dynamodb.Table('SelectedSpeakersTable')

@app.route("/api/signup", methods=["POST"])
def signup():
    data = request.json
    email = data.get("email")
    if users_table.get_item(Key={"email": email}).get("Item"):
        return jsonify({"message": "User already exists!"}), 400
    user = {
        "email": email,
        "name": data.get("name"),
        "password": data.get("password"),
        "role": data.get("role")
    }
    users_table.put_item(Item=user)
    return jsonify({"message": "Signup successful!"}), 201

@app.route("/api/login", methods=["POST"])
def login():
    data = request.json
    email = data.get("email")
    password = data.get("password")
    user = users_table.get_item(Key={"email": email}).get("Item")
    if not user or user["password"] != password:
        return jsonify({"message": "Invalid Credentials"}), 401
    token = jwt.encode({
        "email": email,
        "role": user["role"],
        "exp": datetime.utcnow() + timedelta(hours=1)
    }, app.config['SECRET_KEY'], algorithm="HS256")
    return jsonify({"token": token, "role": user["role"], "email": email})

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
        "dateCreated": datetime.utcnow().isoformat(),
        "participantCount": 0,
        "status": "active",
        "createdBy": email
    }
    courses_table.put_item(Item=course)
    return jsonify({"message": "Course created successfully!", "course": course}), 201

@app.route("/api/courses", methods=["GET"])
def get_courses():
    email = request.args.get("email")
    if not email:
        return jsonify({"message": "Email is required"}), 400
    response = courses_table.scan(FilterExpression=Attr("createdBy").eq(email))
    return jsonify({"courses": response.get("Items", [])}), 200

@app.route("/api/joined-courses", methods=["GET"])
def get_joined_courses():
    email = request.args.get("email")
    if not email:
        return jsonify({"message": "Email is required"}), 400
    joined = enrollments_table.query(KeyConditionExpression=Key("email").eq(email))
    joined_codes = [item["courseCode"] for item in joined.get("Items", [])]
    courses = []
    for code in joined_codes:
        item = courses_table.get_item(Key={"code": code}).get("Item")
        if item:
            courses.append(item)
    return jsonify({"courses": courses}), 200

@app.route("/api/join-course", methods=["POST"])
def join_course():
    data = request.json
    email = data.get("email")
    code = data.get("code")
    if not email or not code:
        return jsonify({"message": "Email and course code are required."}), 400
    if not courses_table.get_item(Key={"code": code}).get("Item"):
        return jsonify({"message": "Invalid course code. Please check again."}), 404
    existing = enrollments_table.get_item(Key={"email": email, "courseCode": code}).get("Item")
    if existing:
        return jsonify({"message": "You have already joined this course."}), 400
    enrollments_table.put_item(Item={"email": email, "courseCode": code, "joinedAt": datetime.utcnow().isoformat()})
    # Optionally update participantCount in Courses
    return jsonify({"message": "Successfully joined the course!"}), 200

@app.route("/api/create-session", methods=["POST"])
def create_session():
    data = request.json
    session_id = str(uuid.uuid4())
    create_session_dict = {
        "sessionId": session_id,
        "sessionName": data.get("sessionName"),
        "courseCode": data.get("courseCode"),
        "createdBy": data.get("email"),
        "date": data.get("date") or datetime.utcnow().isoformat(),
        "isLive": False
    }
    print("Inserting session:", create_session_dict)
    sessions_table.put_item(Item=create_session_dict)
    return jsonify({"message": "Session created successfully."}), 201

@app.route("/api/all-sessions", methods=["GET"])
def get_all_sessions():
    email = request.args.get("email")
    response = sessions_table.scan(FilterExpression=Attr("createdBy").eq(email))
    return jsonify({"sessions": response.get("Items", [])}), 200

@app.route("/api/sessions", methods=["GET"])
def get_sessions_by_course():
    course_code = request.args.get("courseCode")
    is_live = request.args.get("isLive") == "true"
    filter_expr = Attr("courseCode").eq(course_code)
    if is_live:
        filter_expr &= Attr("isLive").eq(True)
    response = sessions_table.scan(FilterExpression=filter_expr)
    return jsonify({"sessions": response.get("Items", [])}), 200

@app.route("/api/session/<session_id>/toggle-live", methods=["PATCH"])
def toggle_session_live(session_id):
    session = sessions_table.get_item(Key={"sessionId": session_id}).get("Item")
    if not session:
        return jsonify({"message": "Session not found"}), 404
    new_status = not session.get("isLive", False)
    sessions_table.update_item(
        Key={"sessionId": session_id},
        UpdateExpression="SET isLive = :val",
        ExpressionAttributeValues={":val": new_status}
    )
    socketio.emit("session_status_updated", {"sessionId": session_id, "isLive": new_status})
    return jsonify({"message": f"Session {'activated' if new_status else 'deactivated'} successfully.", "isLive": new_status}), 200

@app.route("/api/session/<session_id>", methods=["GET"])
def get_session_by_id(session_id):
    session = sessions_table.get_item(Key={"sessionId": session_id}).get("Item")
    if not session:
        return jsonify({"message": "Session not found"}), 404
    return jsonify({"session": session}), 200

@app.route("/api/session/<session_id>/hand-raises", methods=["GET"])
def get_raised_hands(session_id):
    response = hand_raises_table.query(KeyConditionExpression=Key("sessionId").eq(session_id))
    hands = response.get("Items", [])
    enriched = []
    for hand in hands:
        user = users_table.get_item(Key={"email": hand["email"]}).get("Item")
        enriched.append({"email": hand["email"], "name": user.get("name", "Unknown")})
    return jsonify({"hands": enriched}), 200

@app.route("/api/raise-hand", methods=["POST"])
def raise_hand():
    data = request.json
    session_id = data.get("sessionId")
    email = data.get("email")
    existing = hand_raises_table.get_item(Key={"sessionId": session_id, "email": email}).get("Item")
    if existing:
        return jsonify({"message": "Already raised"}), 200
    hand_raises_table.put_item(Item={"sessionId": session_id, "email": email, "raisedAt": datetime.utcnow().isoformat()})
    user = users_table.get_item(Key={"email": email}).get("Item")
    name = user.get("name", "Unknown")
    socketio.emit("hand_raised", {"sessionId": session_id, "email": email, "name": name})
    return jsonify({"message": "Hand raised successfully"}), 200

@app.route("/api/select-speaker", methods=["POST"])
def select_speaker():
    data = request.json
    selected_speakers_table.put_item(Item={
        "sessionId": data["sessionId"],
        "email": data["email"],
        "selectedAt": datetime.utcnow().isoformat()
    })
    return jsonify({"message": "Speaker selected successfully"}), 200

@app.route("/api/session/<session_id>/summary", methods=["GET"])
def get_session_summary(session_id):
    session = sessions_table.get_item(Key={"sessionId": session_id}).get("Item")
    if not session:
        return jsonify({"message": "Session not found"}), 404
    hands = hand_raises_table.query(KeyConditionExpression=Key("sessionId").eq(session_id)).get("Items", [])
    selected = selected_speakers_table.query(KeyConditionExpression=Key("sessionId").eq(session_id)).get("Items", [])

    def enrich(entry):
        user = users_table.get_item(Key={"email": entry["email"]}).get("Item")
        return {
            "email": entry["email"],
            "name": user.get("name", "Unknown"),
            "selectedAt": entry.get("selectedAt")
        }

    raised_students = [enrich(h) for h in hands]
    selected_speakers = [enrich(s) for s in selected]
    return jsonify({
        "session": {
            "sessionName": session["sessionName"],
            "courseCode": session["courseCode"],
            "date": session["date"]
        },
        "raisedStudents": raised_students,
        "selectedSpeakers": selected_speakers
    }), 200

if __name__ == "__main__":
    socketio.run(app, debug=True, host="0.0.0.0", port=5000)
