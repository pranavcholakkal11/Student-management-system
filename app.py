from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mysqldb import MySQL
from datetime import datetime

app = Flask(__name__)
@app.after_request
def add_header(response):

    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"

    response.headers["Pragma"] = "no-cache"

    response.headers["Expires"] = "0"

    return response
app.secret_key = "muchacho_secret_key"

# ----------------------------
# MySQL Configuration
# ----------------------------

app.config["MYSQL_HOST"] = "localhost"
app.config["MYSQL_USER"] = "root"
app.config["MYSQL_PASSWORD"] = "root123"
app.config["MYSQL_DB"] = "studentportal"

mysql = MySQL(app)

# ----------------------------
# Registration Page
# ----------------------------

@app.route("/")
def home():

    if "roll" in session:
        return redirect(url_for("dashboard"))

    return render_template("register.html")


# ----------------------------
# Register Student
# ----------------------------

@app.route("/register", methods=["POST"])
def register():

    firstname = request.form["firstname"]
    lastname = request.form["lastname"]
    gender = request.form["gender"]
    dob = request.form["dob"]
    mobile = request.form["mobile"]
    address = request.form["address"]
    city = request.form["city"]
    email = request.form["email"]
    password = request.form["password"]
    confirm_password = request.form["confirm_password"]
    course = request.form["course"]

    # ----------------------------
    # Empty Field Validation
    # ----------------------------

    if not all([
        firstname,
        lastname,
        dob,
        mobile,
        address,
        city,
        email,
        password,
        confirm_password
    ]):
        flash("Please fill all fields!", "warning")
        return render_template("register.html")

    # ----------------------------
    # Password Validation
    # ----------------------------

    if password != confirm_password:
        flash("Passwords do not match!", "error")
        return render_template("register.html")

    # ----------------------------
    # Database
    # ----------------------------
    cursor = mysql.connection.cursor()

    cursor.execute("""
        SELECT roll_no
        FROM students
        ORDER BY roll_no DESC
        LIMIT 1
    """)

    last = cursor.fetchone()

    if last:

        number = int(last[0][3:]) + 1

    else:

        number = 1

    rollno = "STU" + str(number).zfill(3)

    sql = """
    INSERT INTO students
    (
        roll_no,
        first_name,
        last_name,
        gender,
        dob,
        mobile,
        address,
        city,
        email,
        password,
        course
    )
    VALUES
    (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """

    values = (
        rollno,
        firstname,
        lastname,
        gender,
        dob,
        mobile,
        address,
        city,
        email,
        password,
        course
    )

    cursor.execute(sql, values)

    mysql.connection.commit()

    cursor.close()

    flash("Registration Successful! Please Login.", "success")

    return redirect(url_for("login"))

# ----------------------------
# Student Login
# ----------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    # If already logged in, go directly to dashboard
    if "roll" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        cursor = mysql.connection.cursor()

        cursor.execute(
            "SELECT * FROM students WHERE email=%s",
            (email,)
        )

        user = cursor.fetchone()

        if user:

            if user[10] == password:

                # Store session
                session["roll"] = user[1]
                session["name"] = user[2]
                session["email"] = user[9]
                session["course"] = user[11]

                # Save login history
                cursor.execute("""
INSERT INTO student_logins
(
    roll_no,
    student_name,
    email,
    login_time
)
VALUES
(%s,%s,%s,%s)
""",
(
    user[1],
    user[2],
    user[9],
    datetime.now()
))
                mysql.connection.commit()
                cursor.close()

                flash("Login Successful!", "success")
                return redirect(url_for("dashboard"))

            else:

                cursor.close()
                flash("Wrong Password!", "error")
                return render_template("login.html")

        else:

            cursor.close()
            flash("Email not found!", "error")
            return render_template("login.html")

    return render_template("login.html")

# ----------------------------
# Student Dashboard
# ----------------------------

@app.route("/dashboard")
def dashboard():

    if "roll" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()

    cursor.execute(
        "SELECT * FROM students WHERE roll_no=%s",
        (session["roll"],)
    )

    student = cursor.fetchone()

    cursor.close()

    return render_template(
        "dashboard.html",
        student=student
    )

# ----------------------------
# Edit Profile
# ----------------------------

@app.route("/edit_profile")
def edit_profile():

    # Check whether student is logged in
    if "roll" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()

    cursor.execute(
        "SELECT * FROM students WHERE roll_no=%s",
        (session["roll"],)
    )

    student = cursor.fetchone()

    cursor.close()

    return render_template(
        "edit_profile.html",
        student=student
    )

# ----------------------------
# Update Profile
# ----------------------------

@app.route("/update_profile", methods=["POST"])
def update_profile():

    if "roll" not in session:
        return redirect(url_for("login"))

    firstname = request.form["firstname"]
    lastname = request.form["lastname"]
    mobile = request.form["mobile"]
    address = request.form["address"]
    city = request.form["city"]

    cursor = mysql.connection.cursor()

    cursor.execute("""
        UPDATE students
        SET
            first_name=%s,
            last_name=%s,
            mobile=%s,
            address=%s,
            city=%s
        WHERE roll_no=%s
    """,
    (
        firstname,
        lastname,
        mobile,
        address,
        city,
        session["roll"]
    ))

    mysql.connection.commit()

    cursor.close()

    flash("Profile Updated Successfully!", "success")

    return redirect(url_for("dashboard")) 

# ----------------------------
# Change Password Page
# ----------------------------

@app.route("/change_password", methods=["GET"])
def change_password():

    if "roll" not in session:
        return redirect(url_for("login"))

    return render_template("change_password.html")

# ----------------------------
# Update Student Password
# ----------------------------

@app.route("/update_password", methods=["POST"])
def update_password():

    if "roll" not in session:
        return redirect(url_for("login"))

    current_password = request.form["current_password"]
    new_password = request.form["new_password"]
    confirm_password = request.form["confirm_password"]

    if new_password != confirm_password:

        flash("New Password and Confirm Password do not match!", "error")

        return redirect(url_for("change_password"))

    cursor = mysql.connection.cursor()

    cursor.execute(
        "SELECT password FROM students WHERE roll_no=%s",
        (session["roll"],)
    )

    student = cursor.fetchone()

    if not student:

        cursor.close()

        flash("Student not found!", "error")

        return redirect(url_for("change_password"))

    if student[0] != current_password:

        cursor.close()

        flash("Current Password is incorrect!", "error")

        return redirect(url_for("change_password"))

    cursor.execute(
        "UPDATE students SET password=%s WHERE roll_no=%s",
        (
            new_password,
            session["roll"]
        )
    )

    mysql.connection.commit()

    cursor.close()

    flash("Password Updated Successfully!", "success")

    return redirect(url_for("dashboard"))

# ----------------------------
# Logout
# ----------------------------

@app.route("/logout")
def logout():

    session.clear()

    response = redirect(url_for("login"))

    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"

    return response
    
# ----------------------------
# Admin Login
# ----------------------------

@app.route("/admin", methods=["GET", "POST"])
def admin():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        cursor = mysql.connection.cursor()

        cursor.execute(
            "SELECT * FROM admins WHERE username=%s",
            (username,)
        )

        admin = cursor.fetchone()

        cursor.close()

        if admin:

            if admin[2] == password:

                session["admin"] = admin[1]

                return redirect(url_for("admin_dashboard"))

            else:

                return "Wrong Password!"

        else:

            return "Admin Not Found!"

    return render_template("admin_login.html")


# ----------------------------
# Admin Dashboard
# ----------------------------

@app.route("/admin_dashboard")
def admin_dashboard():

    if "admin" not in session:
        return redirect(url_for("admin"))

    cursor = mysql.connection.cursor()

    # Total Students
    cursor.execute("SELECT COUNT(*) FROM students")
    total_students = cursor.fetchone()[0]

    # Total Courses
    cursor.execute("SELECT COUNT(DISTINCT course) FROM students")
    total_courses = cursor.fetchone()[0]

    # Today's Logins
    cursor.execute("""
        SELECT COUNT(*)
        FROM student_logins
        WHERE DATE(login_time)=CURDATE()
    """)

    today_logins = cursor.fetchone()[0]

    cursor.close()

    return render_template(
        "admin_dashboard.html",
        admin=session["admin"],
        total_students=total_students,
        total_courses=total_courses,
        today_logins=today_logins
    )


# ----------------------------
# View All Students
# ----------------------------

@app.route("/students")
def students():

    if "admin" not in session:
        return redirect(url_for("admin"))

    cursor = mysql.connection.cursor()

    cursor.execute("""
        SELECT
        roll_no,
        first_name,
        last_name,
        email,
        course,
        mobile
        FROM students
        ORDER BY roll_no
    """)

    students = cursor.fetchall()

    cursor.close()

    return render_template(
        "students.html",
        students=students
    )

# ----------------------------
# Edit Student
# ----------------------------

@app.route("/edit_student/<roll_no>")
def edit_student(roll_no):

    if "admin" not in session:
        return redirect(url_for("admin"))

    cursor = mysql.connection.cursor()

    cursor.execute(
        "SELECT * FROM students WHERE roll_no=%s",
        (roll_no,)
    )

    student = cursor.fetchone()

    cursor.close()

    return render_template(
        "edit_student.html",
        student=student
    )

# ----------------------------
# Update Student
# ----------------------------

@app.route("/update_student", methods=["POST"])
def update_student():

    if "admin" not in session:
        return redirect(url_for("admin"))

    roll_no = request.form["roll_no"]

    firstname = request.form["firstname"]

    lastname = request.form["lastname"]

    email = request.form["email"]

    mobile = request.form["mobile"]

    city = request.form["city"]

    course = request.form["course"]

    cursor = mysql.connection.cursor()

    cursor.execute("""

        UPDATE students

        SET

        first_name=%s,

        last_name=%s,

        email=%s,

        mobile=%s,

        city=%s,

        course=%s

        WHERE roll_no=%s

    """,

    (

        firstname,

        lastname,

        email,

        mobile,

        city,

        course,

        roll_no

    ))

    mysql.connection.commit()

    cursor.close()

    return redirect(url_for("students"))

# ----------------------------
# Delete Student
# ----------------------------

@app.route("/delete_student/<roll_no>")
def delete_student(roll_no):

    if "admin" not in session:
        return redirect(url_for("admin"))

    cursor = mysql.connection.cursor()

    cursor.execute(
        "DELETE FROM students WHERE roll_no=%s",
        (roll_no,)
    )

    mysql.connection.commit()

    cursor.close()

    flash("Student Deleted Successfully!", "success")

    return redirect(url_for("students"))

# ----------------------------
# Student Login History
# ----------------------------

@app.route("/student_logins")
def student_logins():

    if "admin" not in session:
        return redirect(url_for("admin"))

    search = request.args.get("search", "").strip()

    cursor = mysql.connection.cursor()

    # Total Login Records
    cursor.execute("SELECT COUNT(*) FROM student_logins")
    total_logins = cursor.fetchone()[0]

    # ----------------------------
    # Show All Records
    # ----------------------------

    if search == "":

        cursor.execute("""
            SELECT
                roll_no,
                student_name,
                email,
                login_time
            FROM student_logins
            ORDER BY login_time DESC
        """)

    # ----------------------------
    # Search Records
    # ----------------------------

    else:

        search_value = "%" + search + "%"

        cursor.execute("""
            SELECT
                roll_no,
                student_name,
                email,
                login_time
            FROM student_logins
            WHERE
                roll_no LIKE %s
                OR student_name LIKE %s
                OR email LIKE %s
            ORDER BY login_time DESC
        """,
        (
            search_value,
            search_value,
            search_value
        ))

    # ----------------------------
    # Fetch Results
    # ----------------------------

    rows = cursor.fetchall()

    logins = []

    for row in rows:

        logins.append((
            row[0],                          # Roll No
            row[1],                          # Student Name
            row[2],                          # Email
            row[3].strftime("%d %b %Y"),     # Login Date
            row[3].strftime("%I:%M %p")      # Login Time
        ))

    cursor.close()

    return render_template(
        "student_logins.html",
        logins=logins,
        total_logins=total_logins,
        search=search
    )

# ----------------------------
# Admin Change Password
# ----------------------------

@app.route("/admin_change_password")
def admin_change_password():

    if "admin" not in session:
        return redirect(url_for("admin"))

    return render_template(
        "change_admin_password.html"
    )

# ----------------------------
# Update Admin Password
# ----------------------------

@app.route("/update_admin_password", methods=["POST"])
def update_admin_password():

    if "admin" not in session:
        return redirect(url_for("admin"))

    current_password = request.form["current_password"]

    new_password = request.form["new_password"]

    confirm_password = request.form["confirm_password"]

    if new_password != confirm_password:

        flash("New Password and Confirm Password do not match!", "error")

        return redirect(url_for("admin_change_password"))

    cursor = mysql.connection.cursor()

    cursor.execute(

        "SELECT password FROM admins WHERE username=%s",

        (session["admin"],)

    )

    admin = cursor.fetchone()

    if not admin:

        cursor.close()

        flash("Admin not found!", "error")

        return redirect(url_for("admin_change_password"))

    if admin[0] != current_password:

        cursor.close()

        flash("Current Password is incorrect!", "error")

        return redirect(url_for("admin_change_password"))

    cursor.execute(

        "UPDATE admins SET password=%s WHERE username=%s",

        (

            new_password,

            session["admin"]

        )

    )

    mysql.connection.commit()

    cursor.close()

    flash("Password Updated Successfully!", "success")

    return redirect(url_for("admin_dashboard"))

# ----------------------------
# Admin Logout
# ----------------------------

@app.route("/admin_logout")
def admin_logout():

    session.clear()

    response = redirect(url_for("admin"))

    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"

    return response
    
# ----------------------------
# Run Flask
# ----------------------------

if __name__ == "__main__":
    app.run(debug=True)