"""Мінімальний Flask-приклад для порівняння з Django (ЛР15–16, варіант 21).

Дані — вигадані навчальні пристрої в пам'яті; SQLite не чіпаємо.
"""
from flask import Flask, jsonify, render_template

app = Flask(__name__)

DEVICES = {
    1: {"name": "Робот стенд", "serial": "V21-A"},
    2: {"name": "Робот батарея", "serial": "V21-B"},
    3: {"name": "Офіс", "serial": "V21-C"},
}


@app.get("/")
def hello():
    return "<h1>Моніторинг обладнання</h1>"


@app.get("/devices/")
def devices_page():
    # render_template (Flask) ≈ render (Django): шаблон + контекст
    return render_template("devices.html", devices=DEVICES)


@app.get("/devices/<int:device_id>")
def device_detail(device_id):
    device = DEVICES.get(device_id)
    if device is None:
        return jsonify({"error": "не знайдено"}), 404
    return jsonify(device)
