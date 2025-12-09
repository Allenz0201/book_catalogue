from flask import Flask, render_template, request, redirect, url_for, session, g, flash
import sqlite3
import requests
import os

app = Flask(__name__)
app.config["DATABASE"] = os.path.join(os.path.dirname(__file__), "books.db")
app.secret_key = "secret_key"

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()

@app.route("/")
def index():
    if "username" in session:
        return redirect(url_for("books"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        if username:
            session["username"] = username
            return redirect(url_for("books"))
        flash("Username required")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/books", methods=["GET", "POST"])
def books():
    if "username" not in session:
        return redirect(url_for("login"))

    db = get_db()

    if request.method == "POST":
        isbn = request.form.get("isbn", "").strip()
        if isbn:
            try:
                url = f"https://www.googleapis.com/books/v1/volumes?q=isbn:{isbn}"
                resp = requests.get(url, timeout=5)
                resp.raise_for_status()
                data = resp.json()

                if data.get("totalItems", 0) > 0:
                    item = data["items"][0]["volumeInfo"]
                    title = item.get("title", "Unknown")
                    authors = ", ".join(item.get("authors", ["Unknown"]))
                    page_count = item.get("pageCount", 0)
                    rating = item.get("averageRating", 0)

                    db.execute(
                        "INSERT INTO books (username, isbn, title, author, page_count, average_rating) VALUES (?, ?, ?, ?, ?, ?)",
                        (session["username"], isbn, title, authors, page_count, rating),
                    )
                    db.commit()
                    flash("Book added")
                else:
                    flash("Book not found")
            except:
                flash("API error")
        else:
            flash("ISBN required")

    cur = db.execute(
        "SELECT id, isbn, title, author, page_count, average_rating FROM books WHERE username = ? ORDER BY id DESC",
        (session["username"],),
    )
    books_data = cur.fetchall()

    return render_template("books.html", books=books_data, username=session["username"])

@app.route("/delete/<int:book_id>", methods=["POST"])
def delete(book_id):
    if "username" not in session:
        return redirect(url_for("login"))

    db = get_db()
    db.execute("DELETE FROM books WHERE id = ? AND username = ?", (book_id, session["username"]))
    db.commit()
    flash("Book deleted")
    return redirect(url_for("books"))

if __name__ == "__main__":
    app.run(debug=True)
