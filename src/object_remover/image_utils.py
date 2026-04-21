import base64
import io

import cv2
import numpy as np
from PIL import Image


def load_image_from_stream(image_stream) -> np.ndarray:
    image = Image.open(image_stream).convert("RGB")
    return np.array(image)


def encode_image_to_data_url(image: np.ndarray, image_format: str = "PNG") -> str:
    pil_image = Image.fromarray(image)
    buffer = io.BytesIO()
    pil_image.save(buffer, format=image_format)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    mime = f"image/{image_format.lower()}"
    return f"data:{mime};base64,{encoded}"


def decode_data_url_image(data_url: str) -> np.ndarray:
    if "," not in data_url:
        raise ValueError("Invalid data URL.")

    _, payload = data_url.split(",", 1)
    raw = base64.b64decode(payload)
    image = Image.open(io.BytesIO(raw)).convert("L")
    return np.array(image)


def resize_image_if_needed(image_rgb: np.ndarray, max_dimension: int = 1600) -> tuple[np.ndarray, float]:
    height, width = image_rgb.shape[:2]
    largest_side = max(height, width)
    if largest_side <= max_dimension:
        return image_rgb, 1.0

    scale = max_dimension / largest_side
    resized = cv2.resize(
        image_rgb,
        (int(round(width * scale)), int(round(height * scale))),
        interpolation=cv2.INTER_AREA,
    )
    return resized, scale


def resize_mask(mask: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    return cv2.resize(mask, (shape[1], shape[0]), interpolation=cv2.INTER_NEAREST)


def mask_to_preview(mask: np.ndarray) -> np.ndarray:
    if mask.ndim != 2:
        raise ValueError("Mask preview expects a single-channel image.")

    preview = np.zeros((mask.shape[0], mask.shape[1], 3), dtype=np.uint8)
    preview[mask > 0] = (255, 255, 255)
    return preview


def build_overlay(image_rgb: np.ndarray, mask: np.ndarray, color: tuple[int, int, int] = (225, 96, 64)) -> np.ndarray:
    overlay = image_rgb.copy()
    color_layer = np.zeros_like(image_rgb)
    color_layer[mask > 0] = color
    return cv2.addWeighted(overlay, 1.0, color_layer, 0.45, 0)


def inpaint_image(image_rgb: np.ndarray, mask: np.ndarray, radius: int, method: str) -> np.ndarray:
    image_bgr = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR)
    algorithm = cv2.INPAINT_TELEA if method == "telea" else cv2.INPAINT_NS
    result_bgr = cv2.inpaint(image_bgr, mask, radius, algorithm)
    return cv2.cvtColor(result_bgr, cv2.COLOR_BGR2RGB)
