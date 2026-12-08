import os

import redis
from flask import Flask, jsonify, redirect, render_template_string, request

app = Flask(__name__)

db = redis.Redis(
    host=os.getenv("REDIS_HOST", "redis"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=2,
)


@app.get("/")
def index():
    notes = db.lrange("notes", 0, -1)

    return render_template_string(
        """
        <!doctype html>
        <html lang="ru">
        <head>
            <meta charset="utf-8">
            <title>HIVE Notes</title>
        </head>
        <body>
            <h1>HIVE Notes</h1>

            <form action="/add" method="post">
                <input name="text" placeholder="Напиши заметку" required>
                <button type="submit">Добавить</button>
            </form>

            <ul>
            {% for note in notes %}
                <li>{{ note }}</li>
            {% endfor %}
            </ul>
        </body>
        </html>
        """,
        notes=notes,
    )


@app.post("/add")
def add_note():
    text = request.form.get("text", "").strip()

    if text:
        db.rpush("notes", text)

    return redirect("/")


@app.post("/notes")
def create_note():
    data = request.get_json(silent=True) or {}
    text = data.get("text")

    if not isinstance(text, str) or not text.strip():
        return jsonify(error="Text is required"), 400

    db.rpush("notes", text)

    return jsonify(text=text), 201


@app.get("/notes")
def get_notes():
    return jsonify(notes=db.lrange("notes", 0, -1))


@app.errorhandler(redis.exceptions.RedisError)
def database_error(error):
    app.logger.error("Redis error: %s", error)
    return jsonify(error="Database unavailable"), 503


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)