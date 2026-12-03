from flask import Flask, jsonify

from .common import find_device, list_devices

app = Flask(__name__)


@app.get("/devices")
def devices():
    return jsonify(list_devices())


@app.get("/devices/<int:device_id>")
def detail(device_id):
    device = find_device(device_id)
    if device is None:
        return jsonify({"detail": "Пристрій не знайдено"}), 404
    return jsonify(device)
