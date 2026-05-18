import os
import requests
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key")

API_BASE = os.environ.get("API_URL", "http://api:5001")

STATUS_LABELS = {
    "pending": "Pending",
    "in_progress": "In Progress",
    "done": "Done",
}


def api_get(path, **params):
    try:
        r = requests.get(f"{API_BASE}{path}", params=params, timeout=5)
        r.raise_for_status()
        return r.json(), None
    except requests.RequestException as e:
        return None, str(e)


def api_post(path, json):
    try:
        r = requests.post(f"{API_BASE}{path}", json=json, timeout=5)
        r.raise_for_status()
        return r.json(), None
    except requests.RequestException as e:
        return None, str(e)


def api_put(path, json):
    try:
        r = requests.put(f"{API_BASE}{path}", json=json, timeout=5)
        r.raise_for_status()
        return r.json(), None
    except requests.RequestException as e:
        return None, str(e)


def api_delete(path):
    try:
        r = requests.delete(f"{API_BASE}{path}", timeout=5)
        r.raise_for_status()
        return r.json(), None
    except requests.RequestException as e:
        return None, str(e)


@app.route("/")
def index():
    status_filter = request.args.get("status", "")
    tasks, err = api_get("/tasks", status=status_filter) if status_filter else api_get("/tasks")
    if err:
        flash(f"Could not reach API: {err}", "error")
        tasks = []
    counts = {"total": len(tasks) if tasks else 0}
    return render_template(
        "index.html",
        tasks=tasks or [],
        status_filter=status_filter,
        status_labels=STATUS_LABELS,
        counts=counts,
    )


@app.route("/tasks/new", methods=["GET", "POST"])
def new_task():
    if request.method == "POST":
        payload = {
            "title": request.form.get("title", "").strip(),
            "description": request.form.get("description", "").strip(),
            "status": request.form.get("status", "pending"),
        }
        if not payload["title"]:
            flash("Title is required.", "error")
            return render_template("form.html", task=None, status_labels=STATUS_LABELS)
        _, err = api_post("/tasks", payload)
        if err:
            flash(f"Failed to create task: {err}", "error")
            return render_template("form.html", task=None, status_labels=STATUS_LABELS)
        flash("Task created.", "success")
        return redirect(url_for("index"))
    return render_template("form.html", task=None, status_labels=STATUS_LABELS)


@app.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
def edit_task(task_id):
    if request.method == "POST":
        payload = {
            "title": request.form.get("title", "").strip(),
            "description": request.form.get("description", "").strip(),
            "status": request.form.get("status", "pending"),
        }
        if not payload["title"]:
            flash("Title is required.", "error")
            task, _ = api_get(f"/tasks/{task_id}")
            return render_template("form.html", task=task, status_labels=STATUS_LABELS)
        _, err = api_put(f"/tasks/{task_id}", payload)
        if err:
            flash(f"Failed to update task: {err}", "error")
        else:
            flash("Task updated.", "success")
        return redirect(url_for("index"))
    task, err = api_get(f"/tasks/{task_id}")
    if err or not task:
        flash("Task not found.", "error")
        return redirect(url_for("index"))
    return render_template("form.html", task=task, status_labels=STATUS_LABELS)


@app.route("/tasks/<int:task_id>/delete", methods=["POST"])
def delete_task(task_id):
    _, err = api_delete(f"/tasks/{task_id}")
    if err:
        flash(f"Failed to delete task: {err}", "error")
    else:
        flash("Task deleted.", "success")
    return redirect(url_for("index"))


@app.route("/tasks/<int:task_id>/status", methods=["POST"])
def update_status(task_id):
    new_status = request.form.get("status")
    if new_status not in STATUS_LABELS:
        flash("Invalid status.", "error")
        return redirect(url_for("index"))
    _, err = api_put(f"/tasks/{task_id}", {"status": new_status})
    if err:
        flash(f"Failed to update status: {err}", "error")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
