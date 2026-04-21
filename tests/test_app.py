import io
import json

import numpy as np
from PIL import Image

from app import app


def create_test_image_file():
    image = np.full((96, 96, 3), 245, dtype=np.uint8)
    image[28:68, 28:68] = (230, 60, 60)

    buffer = io.BytesIO()
    Image.fromarray(image).save(buffer, format="PNG")
    buffer.seek(0)
    return buffer


def test_health_endpoint():
    client = app.test_client()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json == {"status": "ok"}


def test_remove_endpoint_with_box_mode():
    client = app.test_client()
    data = {
        "image": (create_test_image_file(), "test.png"),
        "selectionMode": "box",
        "rect": json.dumps({"x": 24, "y": 24, "width": 48, "height": 48}),
        "padding": "6",
        "inpaintRadius": "4",
        "inpaintMethod": "telea",
        "refineEdges": "true",
    }

    response = client.post("/api/remove", data=data, content_type="multipart/form-data")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["result"].startswith("data:image/png;base64,")
    assert payload["meta"]["selectionMode"] == "box"
