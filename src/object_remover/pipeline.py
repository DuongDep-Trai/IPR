import json
import time

import cv2
import numpy as np

from src.object_remover.image_utils import (
    build_overlay,
    decode_data_url_image,
    encode_image_to_data_url,
    inpaint_image,
    load_image_from_stream,
    mask_to_preview,
    resize_image_if_needed,
    resize_mask,
)


class ObjectRemovalError(Exception):
    """Raised when the uploaded image or selection cannot be processed."""


def parse_rect(rect_json: str, image_shape: tuple[int, int, int]) -> tuple[int, int, int, int]:
    try:
        rect = json.loads(rect_json)
        x = int(rect["x"])
        y = int(rect["y"])
        width = int(rect["width"])
        height = int(rect["height"])
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ObjectRemovalError("Invalid rectangle selection.") from exc

    image_height, image_width = image_shape[:2]
    x = max(0, min(x, image_width - 1))
    y = max(0, min(y, image_height - 1))
    width = max(1, min(width, image_width - x))
    height = max(1, min(height, image_height - y))

    if width < 5 or height < 5:
        raise ObjectRemovalError("The selected area is too small.")

    return x, y, width, height


def expand_rect(rect: tuple[int, int, int, int], image_shape: tuple[int, int, int], padding: int) -> tuple[int, int, int, int]:
    x, y, width, height = rect
    image_height, image_width = image_shape[:2]
    x1 = max(0, x - padding)
    y1 = max(0, y - padding)
    x2 = min(image_width, x + width + padding)
    y2 = min(image_height, y + height + padding)
    return x1, y1, x2 - x1, y2 - y1


def sanitize_mask(mask: np.ndarray) -> np.ndarray:
    if mask.ndim != 2:
        raise ObjectRemovalError("Mask must be single-channel.")

    binary_mask = np.where(mask > 20, 255, 0).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    binary_mask = cv2.morphologyEx(binary_mask, cv2.MORPH_OPEN, kernel, iterations=1)
    binary_mask = cv2.morphologyEx(binary_mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    return binary_mask


def largest_component(mask: np.ndarray) -> np.ndarray:
    component_count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if component_count <= 1:
        return mask

    areas = stats[1:, cv2.CC_STAT_AREA]
    largest_index = 1 + int(np.argmax(areas))
    filtered = np.where(labels == largest_index, 255, 0).astype(np.uint8)
    return filtered


def build_mask_with_grabcut(image_rgb: np.ndarray, rect: tuple[int, int, int, int]) -> np.ndarray:
    image_bgr = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR)
    grabcut_mask = np.zeros(image_bgr.shape[:2], np.uint8)
    bgd_model = np.zeros((1, 65), np.float64)
    fgd_model = np.zeros((1, 65), np.float64)

    cv2.grabCut(image_bgr, grabcut_mask, rect, bgd_model, fgd_model, 5, cv2.GC_INIT_WITH_RECT)

    binary_mask = np.where(
        (grabcut_mask == cv2.GC_FGD) | (grabcut_mask == cv2.GC_PR_FGD),
        255,
        0,
    ).astype(np.uint8)
    binary_mask = sanitize_mask(binary_mask)
    return largest_component(binary_mask)


def build_mask_from_brush(mask_data_url: str, image_shape: tuple[int, int, int], padding: int) -> np.ndarray:
    raw_mask = decode_data_url_image(mask_data_url)
    if raw_mask.shape != image_shape[:2]:
        raw_mask = resize_mask(raw_mask, image_shape[:2])

    binary_mask = sanitize_mask(raw_mask)
    if cv2.countNonZero(binary_mask) == 0:
        raise ObjectRemovalError("The brush mask is empty.")

    if padding > 0:
        kernel_size = padding * 2 + 1
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel_size, kernel_size))
        binary_mask = cv2.dilate(binary_mask, kernel, iterations=1)

    return binary_mask


def process_mask(mask: np.ndarray, refine_edges: bool) -> np.ndarray:
    if refine_edges:
        softened = cv2.GaussianBlur(mask, (5, 5), 0)
        _, mask = cv2.threshold(softened, 80, 255, cv2.THRESH_BINARY)
    return mask


def remove_object(
    image_rgb: np.ndarray,
    selection_mode: str,
    rect: tuple[int, int, int, int] | None,
    mask_data_url: str | None,
    padding: int,
    inpaint_radius: int,
    inpaint_method: str,
    refine_edges: bool,
) -> dict:
    start_time = time.perf_counter()
    original_shape = image_rgb.shape[:2]
    working_image, scale = resize_image_if_needed(image_rgb)

    scaled_rect = None
    if rect is not None:
        scaled_rect = tuple(int(round(value * scale)) for value in rect)

    if selection_mode == "brush":
        working_mask = build_mask_from_brush(mask_data_url or "", working_image.shape, max(0, int(round(padding * scale))))
    else:
        if scaled_rect is None:
            raise ObjectRemovalError("Rectangle selection is required for box mode.")
        expanded_rect = expand_rect(scaled_rect, working_image.shape, max(0, int(round(padding * scale))))
        working_mask = build_mask_with_grabcut(working_image, expanded_rect)

    working_mask = process_mask(working_mask, refine_edges)
    working_result = inpaint_image(working_image, working_mask, max(1, inpaint_radius), inpaint_method)

    if scale != 1.0:
        mask = resize_mask(working_mask, original_shape)
        result = cv2.resize(working_result, (image_rgb.shape[1], image_rgb.shape[0]), interpolation=cv2.INTER_CUBIC)
    else:
        mask = working_mask
        result = working_result

    processing_ms = round((time.perf_counter() - start_time) * 1000, 1)
    mask_pixels = int(cv2.countNonZero(mask))
    coverage = round(mask_pixels / (mask.shape[0] * mask.shape[1]) * 100, 2)
    overlay = build_overlay(image_rgb, mask)

    return {
        "original": encode_image_to_data_url(image_rgb),
        "mask": encode_image_to_data_url(mask_to_preview(mask)),
        "overlay": encode_image_to_data_url(overlay),
        "result": encode_image_to_data_url(result),
        "meta": {
            "width": int(image_rgb.shape[1]),
            "height": int(image_rgb.shape[0]),
            "maskPixels": mask_pixels,
            "coveragePercent": coverage,
            "processingMs": processing_ms,
            "selectionMode": selection_mode,
            "scaledForProcessing": scale != 1.0,
        },
    }


def remove_object_from_upload(
    image_stream,
    selection_mode: str,
    rect_json: str | None,
    mask_data_url: str | None,
    padding: int,
    inpaint_radius: int,
    inpaint_method: str,
    refine_edges: bool,
) -> dict:
    if inpaint_method not in {"telea", "ns"}:
        raise ObjectRemovalError("Unsupported inpainting method.")

    if selection_mode not in {"box", "brush"}:
        raise ObjectRemovalError("Unsupported selection mode.")

    image_rgb = load_image_from_stream(image_stream)
    rect = parse_rect(rect_json, image_rgb.shape) if rect_json else None

    return remove_object(
        image_rgb=image_rgb,
        selection_mode=selection_mode,
        rect=rect,
        mask_data_url=mask_data_url,
        padding=max(0, padding),
        inpaint_radius=max(1, inpaint_radius),
        inpaint_method=inpaint_method,
        refine_edges=bool(refine_edges),
    )
