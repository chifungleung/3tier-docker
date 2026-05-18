import os
import time
import psycopg2
import psycopg2.extras
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "db"),
    "port": os.environ.get("DB_PORT", 5432),
    "dbname": os.environ.get("DB_NAME", "tasksdb"),
    "user": os.environ.get("DB_USER", "postgres"),
    "password": os.environ.get("DB_PASSWORD", "postgres"),
}


def get_conn():
    return psycopg2.connect(**DB_CONFIG)


def wait_for_db(retries=10, delay=2):
    for attempt in range(retries):
        try:
            conn = get_conn()
            conn.close()
            return
        except psycopg2.OperationalError:
            if attempt < retries - 1:
                time.sleep(delay)
    raise RuntimeError("Could not connect to database after retries")


@app.route("/health")
def health():
    try:
        conn = get_conn()
        conn.close()
        return jsonify({"status": "ok", "db": "connected"})
    except Exception as e:
        return jsonify({"status": "error", "db": str(e)}), 503


@app.route("/tasks", methods=["GET"])
def list_tasks():
    status_filter = request.args.get("status")
    conn = get_conn()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            if status_filter:
                cur.execute(
                    "SELECT * FROM tasks WHERE status = %s ORDER BY created_at DESC",
                    (status_filter,),
                )
            else:
                cur.execute("SELECT * FROM tasks ORDER BY created_at DESC")
            tasks = cur.fetchall()
        return jsonify([dict(t) for t in tasks])
    finally:
        conn.close()


@app.route("/tasks/<int:task_id>", methods=["GET"])
def get_task(task_id):
    conn = get_conn()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM tasks WHERE id = %s", (task_id,))
            task = cur.fetchone()
        if not task:
            return jsonify({"error": "Task not found"}), 404
        return jsonify(dict(task))
    finally:
        conn.close()


@app.route("/tasks", methods=["POST"])
def create_task():
    data = request.get_json()
    if not data or not data.get("title"):
        return jsonify({"error": "title is required"}), 400
    conn = get_conn()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "INSERT INTO tasks (title, description, status) VALUES (%s, %s, %s) RETURNING *",
                (data["title"], data.get("description", ""), data.get("status", "pending")),
            )
            task = cur.fetchone()
        conn.commit()
        return jsonify(dict(task)), 201
    finally:
        conn.close()


@app.route("/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400
    conn = get_conn()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT id FROM tasks WHERE id = %s", (task_id,))
            if not cur.fetchone():
                return jsonify({"error": "Task not found"}), 404
            fields = {k: v for k, v in data.items() if k in ("title", "description", "status")}
            if not fields:
                return jsonify({"error": "No valid fields to update"}), 400
            set_clause = ", ".join(f"{k} = %s" for k in fields)
            cur.execute(
                f"UPDATE tasks SET {set_clause} WHERE id = %s RETURNING *",
                (*fields.values(), task_id),
            )
            task = cur.fetchone()
        conn.commit()
        return jsonify(dict(task))
    finally:
        conn.close()


@app.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM tasks WHERE id = %s RETURNING id", (task_id,))
            deleted = cur.fetchone()
        if not deleted:
            return jsonify({"error": "Task not found"}), 404
        conn.commit()
        return jsonify({"deleted": task_id})
    finally:
        conn.close()


if __name__ == "__main__":
    wait_for_db()
    app.run(host="0.0.0.0", port=5001, debug=False)
