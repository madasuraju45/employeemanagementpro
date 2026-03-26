
from flask import Flask, render_template, request, redirect, session, flash, url_for
import email
from werkzeug.security import generate_password_hash, check_password_hash
import os
import sqlite3

from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer
from dotenv import load_dotenv

load_dotenv()


app = Flask(__name__)
app.secret_key = "abc"

#
# Database Connection Helper (SQLite)
#
def get_db_connection():
    conn = sqlite3.connect("company.db")
    conn.row_factory = sqlite3.Row
    return conn



serializer = URLSafeTimedSerializer(app.secret_key)

app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True

app.config['MAIL_USERNAME'] = "madasuraju677@gmail.com"
app.config['MAIL_PASSWORD'] = "kggpgjnwbomllggd"
app.config['MAIL_DEFAULT_SENDER'] = "madasuraju677@gmail.com"

mail = Mail(app)


@app.route('/')
def register_page():
    return render_template("index.html")


@app.route('/about')
def about():
    return render_template("about.html")


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        flash("Message sent!", "success")
        return redirect('/contact')
    return render_template("contact.html")


@app.route('/register',methods=['GET','POST'])
def register():
    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'GET':
        return render_template("register.html")

    email = request.form['email']
    uname = request.form['username']
    pwd = request.form['password']
    cpwd = request.form['cpassword']
    role = request.form.get('role')

    if pwd != cpwd:
        flash("Passwords do not match","danger")
        return redirect('/register')

    hashed_pwd = generate_password_hash(pwd)

    cursor.execute(
    "INSERT INTO users(email,username,password,role) VALUES (?,?,?,?)",
    (email,uname,hashed_pwd,role)
    )
    conn.commit()
    conn.close()

    flash("Registration Successful","success")
    return redirect('/login')


@app.route('/login')
def login_page():
    return render_template("login.html")


@app.route('/login_user', methods=['POST'])
def login():
    conn = get_db_connection()
    cursor = conn.cursor()

    uname = request.form['username']
    pwd = request.form['password']

    cursor.execute("SELECT * FROM users WHERE username=?", (uname,))
    user = cursor.fetchone()

    if user and check_password_hash(user[3], pwd):
        session['user_id'] = user[0]
        session['username'] = user[2]
        session['role'] = user[4]
        return redirect('/dashboard')
    else:
        return "Invalid login"


@app.route('/forgot_password', methods=['GET','POST'])
def forgot_password():
    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        email = request.form['email']

        cursor.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cursor.fetchone()

        if user:
            token = serializer.dumps(email, salt='reset-password')
            reset_link = f"http://127.0.0.1:5000/reset_password/{token}"

            msg = Message("Password Reset",
              sender="madasuraju677@gmail.com",
              recipients=[email])

            msg.body = f"Click this link:\n{reset_link}"
            mail.send(msg)

            return "Reset link sent"
        else:
            return "Email not found"

    return render_template("forgot_password.html")


@app.route('/dashboard')
def dashboard():
    role = session.get('role')

    if role == "admin":
        return render_template("dashboard.html")
    else:
        return redirect('/emp_dashboard')


@app.route('/emp_dashboard')
def emp_dashboard():
    conn = get_db_connection()
    cursor = conn.cursor()

    user_id = session['user_id']
    cursor.execute("SELECT * FROM employee WHERE user_id=?", (user_id,))
    emp = cursor.fetchone()

    return render_template("emp_dashboard.html", emp=emp)


@app.route('/add_employee')
def add_employee():
    if session.get('role') != "admin":
        return "Access Denied"
    return render_template("add_employee.html")

@app.route('/save_employee', methods=['POST'])
def save_employee():
    if session.get('role') != "admin":
        return "Access Denied"

    conn = get_db_connection()
    cursor = conn.cursor()

    name = request.form['ename']
    dept = request.form['edept']
    salary = request.form['esalary']
    phone = request.form['ephone']
    uname = request.form['username']

    # check user
    cursor.execute("SELECT id FROM users WHERE username=?", (uname,))
    user = cursor.fetchone()

    if not user:
        cursor.execute(
            "INSERT INTO users (email, username, password, role) VALUES (?, ?, ?, ?)",
            (uname + "@gmail.com", uname, generate_password_hash("123"), "employee")
        )
        conn.commit()

        cursor.execute("SELECT id FROM users WHERE username=?", (uname,))
        user = cursor.fetchone()

    user_id = user[0]

    # insert employee
    cursor.execute(
        "INSERT INTO employee (ename, edept, esalary, ephone, user_id) VALUES (?, ?, ?, ?, ?)",
        (name, dept, salary, phone, user_id)
    )

    conn.commit()
    conn.close()

    return redirect('/view_employee')

@app.route('/view_employee')
def view_employee():
    conn = get_db_connection()
    cursor = conn.cursor()

    if session.get('role') != "admin":
        return "Access Denied"

    cursor.execute("SELECT * FROM employee")
    employees = cursor.fetchall()
    conn.close()
    return render_template("view_employee.html", employees=employees)


@app.route('/delete/<id>')
def delete_employee(id):
    conn = get_db_connection()
    cursor = conn.cursor()

    if session.get('role') != "admin":
        return "Access Denied"

    cursor.execute("DELETE FROM employee WHERE eid=?", (id,))
    conn.commit()
    conn.close()

    return redirect('/view_employee')


@app.route('/edit/<id>')
def edit_employee(id):
    conn = get_db_connection()
    cursor = conn.cursor()

    if session.get('role') != "admin":
        return "Access Denied"

    cursor.execute("SELECT * FROM employee WHERE eid=?", (id,))
    emp = cursor.fetchone()
    conn.close()
    return render_template("edit_employee.html", emp=emp)


@app.route('/update_employee', methods=['POST'])
def update_employee():
    conn = get_db_connection()
    cursor = conn.cursor()

    eid = request.form['eid']
    name = request.form['ename']
    dept = request.form['edept']
    salary = request.form['esalary']
    phone = request.form['ephone']

    cursor.execute("""UPDATE employee 
                      SET ename=?, edept=?, esalary=?, ephone=?
                      WHERE eid=?""",
                   (name, dept, salary, phone, eid))

    conn.commit()
    conn.close()

    return redirect('/view_employee')


@app.route('/reset_password/<token>', methods=['GET','POST'])
def reset_password(token):
    try:
        email = serializer.loads(token, salt='reset-password', max_age=600)
    except:
        return "Invalid or Expired Link"

    if request.method == 'POST':
        pwd = request.form['password']
        cpwd = request.form['cpassword']

        if pwd != cpwd:
            return "Passwords do not match"

        hashed_pwd = generate_password_hash(pwd)

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            "UPDATE users SET password=? WHERE email=?",
            (hashed_pwd, email)
        )

        conn.commit()
        conn.close()

        return redirect('/login')

    return render_template("reset_password.html")


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


if __name__ == "__main__":
    app.run(debug=True)