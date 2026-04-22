from flask import Flask, request, render_template, redirect, url_for, session
import os
import pyodbc
from dotenv import load_dotenv
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
load_dotenv()

app = Flask(__name__)
app.secret_key = "james1234"

# Load environment variables
load_dotenv()

STAFF_ROLES = ["admin", "principal", "teacher", "coordinator"]
PUBLIC_ROLES = ["student", "parent"]




# Database connection function
def get_conn():
    return pyodbc.connect(os.getenv("SQL_CONNECTION_STRING"))

# Home / Dashboard (displays events)@app.get("/")
@app.route("/")
def index():
    if "user_id" not in session:
        return redirect("/login")
    conn = get_conn()
    cursor = conn.cursor()

    # Upcoming events
    cursor.execute("""
        SELECT TOP 3 event_id,title
        FROM events
        WHERE status = 'upcoming'
        ORDER BY start_datetime ASC
    """)
    upcoming_events = [{
        "id": row[0],
        "title": row[1]
        } for row in cursor.fetchall()]

    # Priority events
    cursor.execute("""
        SELECT TOP 3 event_id,title
        FROM events
        WHERE status = 'upcoming' AND priority_event = 1
        ORDER BY start_datetime ASC
    """)
    priority_events = [{
        "id": row[0],
        "title": row[1]
    } for row in cursor.fetchall()]

    
    cursor.execute("SELECT COUNT(*) FROM events")
    total_events = cursor.fetchone()[0]
    
    cursor.close()
    conn.close()

    return render_template(
        "index.html",
        upcoming_events=upcoming_events,
        priority_events=priority_events,
        total_events=total_events
    )
@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect("/")  # already logged in

    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        conn = get_conn()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT user_id, password_hash, role, first_name, last_name
            FROM users
            WHERE email = ?
        """, (email,))

        user = cursor.fetchone()

        cursor.close()
        conn.close()

        # 1. user exists check
        if user is None:
            return "Invalid login"

        user_id = user[0]
        password_hash = user[1]
        role = user[2]
        first_name = user[3]
        last_name = user[4]

        # 2. password check (THIS is the only correct method)
        if not check_password_hash(password_hash, password):
            return "Invalid login"

        # 3. set session
        session["user_id"] = user_id
        session["role"] = role
        session["first_name"] = first_name
        session["last_name"] = last_name

        return redirect("/")

    return render_template("login.html")

@app.route("/events/<int:event_id>")
def event_detail(event_id):
    conn = get_conn()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT 
            e.event_id,
            e.title,
            e.start_datetime,
            e.end_datetime,
            e.description,
            e.venue_id,
            e.year_groups,
            e.status,
            e.max_participants,
            e.priority_event,
            e.event_type,
            u.first_name + ' ' + u.last_name AS organizer_user_id
        FROM events e
        LEFT JOIN users u ON e.organizer_user_id = u.user_id
        WHERE e.event_id = ?
    """, (event_id,))

    row = cursor.fetchone()

    cursor.close()
    conn.close()

    if not row:
        return "Event not found", 404

    event = {
        "id": row[0],
        "title": row[1],
        "start": row[2],
        "end": row[3],
        "description": row[4],
        "venue_id": row[5],
        "year_groups": row[6],
        "status": row[7],
        "max_participants": row[8],
        "priority_event": row[9],
        "event_type": row[10],
        "organizer_user_id": row[11]
    }

    return render_template("event_detail.html", event=event)



@app.route("/events")
def events_page():
    search = request.args.get("search")
    status = request.args.get("status")
    year = request.args.get("year")

    conn = get_conn()
    cursor = conn.cursor()

    query = """
        SELECT event_id, title, start_datetime, end_datetime,
               venue_id, year_groups, status, organizer_user_id
        FROM events
        WHERE 1=1
    """

    params = []

    if search:
        query += " AND title LIKE ?"
        params.append(f"%{search}%")

    if status:
        query += " AND status = ?"
        params.append(status)

    if year:
        query += " AND year_groups = ?"
        params.append(year)

    query += " ORDER BY start_datetime ASC"

    cursor.execute(query, params)
    rows = cursor.fetchall()

    events = []
    for row in rows:
        events.append({
            "id": row[0],
            "title": row[1],
            "start": row[2],
            "end": row[3],
            "venue": row[4],
            "year": row[5],
            "status": row[6],
            "organizer": row[7]
        })

    cursor.close()
    conn.close()

    return render_template("events.html", events=events)




@app.post("/update/<int:event_id>")
def update_event(event_id):
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] not in STAFF_ROLES:
        return "Access denied", 403


    title = request.form.get("title")
    description = request.form.get("description")
    event_type = request.form.get("event_type")
    organizer_user_id = request.form.get("organizer_user_id")
    venue_id = request.form.get("venue_id")
    year_groups = request.form.get("year_groups")
    max_participants = request.form.get("max_participants")
    status = request.form.get("status")

    priority_event = 1 if request.form.get("priority_event") else 0

    start_raw = request.form.get("start_datetime")
    end_raw = request.form.get("end_datetime")

    start_datetime = datetime.strptime(start_raw, "%Y-%m-%dT%H:%M") if start_raw else None
    end_datetime = datetime.strptime(end_raw, "%Y-%m-%dT%H:%M") if end_raw else None

    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        UPDATE dbo.events
        SET 
            title = ?,
            description = ?,
            event_type = ?,
            organizer_user_id = ?,
            venue_id = ?,
            year_groups = ?,
            max_participants = ?,
            start_datetime = ?,
            end_datetime = ?,
            status = ?,
            priority_event = ?
        WHERE event_id = ?
    """, (
        title,
        description,
        event_type,
        organizer_user_id,
        venue_id,
        year_groups,
        max_participants,
        start_datetime,
        end_datetime,
        status,
        priority_event,
        event_id
    ))

    conn.commit()
    rows = cur.rowcount

    cur.close()
    conn.close()

    return redirect(url_for("event_detail", event_id=event_id))


@app.route("/create", methods=["GET", "POST"])
def create_event():
    if request.method == "POST":
        # Extracting data from the form
        title = request.form.get("title")
        # Checkbox logic: 1 if checked, 0 if not
        priority_event = 1 if request.form.get("priority_event") else 0
        event_type = request.form.get("event_type")
        organizer_user_id = request.form.get("organizer_user_id")
        venue_id = request.form.get("venue_id")
        year_groups = request.form.getlist("year_groups")
        year_groups = ",".join(year_groups) 
        max_participants = (request.form.get("max_participants"))
        
        start_raw = request.form.get("start_datetime")
        end_raw = request.form.get("end_datetime")
        start_datetime = datetime.strptime(start_raw, "%Y-%m-%dT%H:%M") if start_raw else None
        end_datetime = datetime.strptime(end_raw, "%Y-%m-%dT%H:%M") if end_raw else None
        status = request.form.get("status")
        description = request.form.get("description")

        conn = get_conn()
        cursor = conn.cursor()

        # Updated SQL to include all form fields
        cursor.execute("""
            INSERT INTO dbo.Events (
                title, 
                priority_event, 
                event_type, 
                organizer_user_id, 
                venue_id, 
                year_groups, 
                max_participants, 
                start_datetime, 
                end_datetime, 
                status, 
                description
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            title, 
            priority_event, 
            event_type, 
            organizer_user_id, 
            venue_id, 
            year_groups, 
            max_participants, 
            start_datetime, 
            end_datetime, 
            status, 
            description
        ))

        conn.commit()
        cursor.close()
        conn.close()

        return redirect(url_for('index'))

    return render_template("create_event.html")

@app.route("/edit/<int:event_id>")
def edit_event(event_id):

    if "user_id" not in session:
        return redirect("/login")
    
    if session["role"] not in STAFF_ROLES:
        return "Access denied", 403

    conn = get_conn()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT event_id, title, description, event_type, organizer_user_id,
               venue_id, year_groups, max_participants,
               status, priority_event, start_datetime, end_datetime
        FROM events
        WHERE event_id = ?
    """, (event_id,))

    row = cursor.fetchone()

    cursor.close()
    conn.close()

    if not row:
        return "Event not found", 404

    event = {
        "id": row[0],
        "title": row[1],
        "description": row[2],
        "event_type": row[3],
        "organizer_user_id": row[4],
        "venue_id": row[5],
        "year_groups": row[6],
        "max_participants": row[7],
        "status": row[8],
        "priority_event": row[9],
        "start": row[10],
        "end": row[11]
    }

    return render_template("edit_event.html", event=event)

@app.route("/calendar")
def calendar():
    return render_template("calendar.html")

@app.route("/api/events")
def get_events():
    conn = get_conn()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT event_id, title, start_datetime
        FROM events
    """)

    events = []
    for row in cursor.fetchall():
        events.append({
            "id": row[0],
            "title": row[1],
            "date": row[2].strftime("%Y-%m-%d")
        })

    cursor.close()
    conn.close()

    return {"events": events}

@app.route("/settings")
def settings():
    return render_template("settings.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        first_name = request.form.get("first_name").strip()
        last_name = request.form.get("last_name").strip()
        email = request.form.get("email").strip().lower()
        password = request.form.get("password")
        role = request.form.get("role")

        conn = get_conn()
        cursor = conn.cursor()

       
        cursor.execute("SELECT email FROM users WHERE email = ?", (email,))
        if cursor.fetchone():
            return "Email already exists"

        hashed = generate_password_hash(password)

        cursor.execute("""
            INSERT INTO users (first_name, last_name, email, password_hash, role)
            VALUES (?, ?, ?, ?, ?)
        """, (first_name, last_name, email, hashed, role))

        conn.commit()
        cursor.close()
        conn.close()

        return redirect("/login")

    return render_template("register.html")

@app.route("/delete/<int:event_id>", methods=["POST"])
def delete_event(event_id):
    if "user_id" not in session:
        return redirect("/login")

    conn = get_conn()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM events WHERE event_id = ?", (event_id,))
    conn.commit()

    cursor.close()
    conn.close()

    return redirect("/")

@app.route("/attendance")
def attendance():
    return render_template("attendance.html")

@app.route("/report")
def report():
    return render_template("report.html")

@app.route("/printlist")
def print_list():
    if "user_id" not in session:
        return redirect("/login")

    conn = get_conn()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT title, start_datetime, end_datetime, venue_id, year_groups
        FROM events
        WHERE status = 'upcoming'
        ORDER BY start_datetime ASC
    """)

    rows = cursor.fetchall()

    events = []
    for row in rows:
        events.append({
            "title": row[0],
            "start": row[1],
            "end": row[2],
            "venue": row[3],   # ⚠️ this is venue_id (see note below)
            "year_groups": row[4]
        })

    cursor.close()
    conn.close()

    return render_template("printlist.html", events=events)


# Run the app
if __name__ == "__main__":
    app.run(debug=True)