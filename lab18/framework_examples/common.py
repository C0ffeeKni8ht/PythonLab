"""Ті самі навчальні пристрої для Flask і FastAPI (синтетичні дані варіанта 21)."""
_DEVICES = [
    {"id": 1, "name": "Робот стенд", "serial": "V21-A"},
    {"id": 2, "name": "Робот батарея", "serial": "V21-B"},
]


def list_devices():
    return [dict(d) for d in _DEVICES]


def find_device(device_id):
    for d in _DEVICES:
        if d["id"] == device_id:
            return dict(d)  # копія: зміна відповіді не змінює набір
    return None
