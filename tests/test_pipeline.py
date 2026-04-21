import io
import json

import numpy as np
from PIL import Image

from src.object_remover.pipeline import parse_rect, remove_object_from_upload


def create_test_image_stream():
    image = np.full((120, 120, 3), 255, dtype=np.uint8)
    image[35:85, 35:85] = (220, 30, 30)

    buffer = io.BytesIO()
    Image.fromarray(image).save(buffer, format="PNG")
    buffer.seek(0)
    return buffer


def test_parse_rect_clamps_to_image_bounds():
    rect = parse_rect(json.dumps({"x": -10, "y": 5, "width": 300, "height": 500}), (100, 100, 3))
    assert rect == (0, 5, 100, 95)


def test_remove_object_from_upload_returns_preview_images():
    result = remove_object_from_upload(
        image_stream=create_test_image_stream(),
        selection_mode="box",
        rect_json=json.dumps({"x": 30, "y": 30, "width": 60, "height": 60}),
        mask_data_url=None,
        padding=5,
        inpaint_radius=3,
        inpaint_method="telea",
        refine_edges=True,
    )

    assert result["mask"].startswith("data:image/png;base64,")
    assert result["overlay"].startswith("data:image/png;base64,")
    assert result["result"].startswith("data:image/png;base64,")
    assert result["meta"]["selectionMode"] == "box"


def test_remove_object_from_upload_supports_brush_mode():
    mask = np.zeros((120, 120), dtype=np.uint8)
    mask[35:85, 35:85] = 255

    buffer = io.BytesIO()
    Image.fromarray(mask).save(buffer, format="PNG")
    mask_data_url = "data:image/png;base64," + __import__("base64").b64encode(buffer.getvalue()).decode("ascii")

    result = remove_object_from_upload(
        image_stream=create_test_image_stream(),
        selection_mode="brush",
        rect_json=None,
        mask_data_url=mask_data_url,
        padding=2,
        inpaint_radius=3,
        inpaint_method="telea",
        refine_edges=False,
    )

    assert result["meta"]["selectionMode"] == "brush"
    assert result["meta"]["maskPixels"] > 0
