import sqlite3

from flask import Flask, render_template, request, redirect, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config
from database import create_table, get_db_connection


app = Flask(__name__)
app.config.from_object(Config)

create_table()


# HOME / DASHBOARD
@app.route("/")
def home():

    if "user_id" not in session:
        return redirect("/login")

    connection = get_db_connection()

    tasks = connection.execute(
        "SELECT * FROM tasks WHERE user_id = ? ORDER BY id DESC",
        (session["user_id"],)
    ).fetchall()

    connection.close()

    return render_template("index.html", tasks=tasks)


# SIGNUP
@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.")
            return redirect("/signup")

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect("/signup")

        connection = get_db_connection()

        try:
            connection.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, generate_password_hash(password))
            )

            connection.commit()

        except sqlite3.IntegrityError:
            flash("This email is already registered.")
            return redirect("/signup")

        finally:
            connection.close()

        flash("Account created! Please log in.")
        return redirect("/login")

    return render_template("signup.html")


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter your email and password.")
            return redirect("/login")

        connection = get_db_connection()

        user = connection.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        connection.close()

        if user and check_password_hash(user["password"], password):

            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            return redirect("/")

        flash("Invalid email or password.")

    return render_template("login.html")


# LOGOUT
@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")


# ADD TASK
@app.route("/add", methods=["POST"])
def add_task():

    if "user_id" not in session:
        return redirect("/login")

    title = request.form.get("title", "").strip()

    if title:

        connection = get_db_connection()

        connection.execute(
            "INSERT INTO tasks (title, user_id) VALUES (?, ?)",
            (title, session["user_id"])
        )

        connection.commit()
        connection.close()

    return redirect("/")


# COMPLETE TASK
@app.route("/complete/<int:task_id>", methods=["POST"])
def complete_task(task_id):

    if "user_id" not in session:
        return redirect("/login")

    connection = get_db_connection()

    connection.execute(
        "UPDATE tasks SET status = 'Completed' WHERE id = ? AND user_id = ?",
        (task_id, session["user_id"])
    )

    connection.commit()
    connection.close()

    return redirect("/")


# EDIT TASK
@app.route("/edit/<int:task_id>", methods=["GET", "POST"])
def edit_task(task_id):

    if "user_id" not in session:
        return redirect("/login")

    connection = get_db_connection()

    task = connection.execute(
        "SELECT * FROM tasks WHERE id = ? AND user_id = ?",
        (task_id, session["user_id"])
    ).fetchone()

    if task is None:
        connection.close()
        flash("Task not found.")
        return redirect("/")

    if request.method == "POST":

        title = request.form.get("title", "").strip()

        if title:
            connection.execute(
                "UPDATE tasks SET title = ? WHERE id = ? AND user_id = ?",
                (title, task_id, session["user_id"])
            )

            connection.commit()
            connection.close()

            flash("Task updated successfully!")
            return redirect("/")

        flash("Task title cannot be empty.")

    connection.close()

    return render_template("edit.html", task=task)


# DELETE TASK
@app.route("/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id):

    if "user_id" not in session:
        return redirect("/login")

    connection = get_db_connection()

    connection.execute(
        "DELETE FROM tasks WHERE id = ? AND user_id = ?",
        (task_id, session["user_id"])
    )

    connection.commit()
    connection.close()

    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
