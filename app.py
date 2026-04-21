from flask import Flask, jsonify, render_template, request

from src.object_remover.pipeline import ObjectRemovalError, remove_object_from_upload


app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/remove")
def remove_object():
    image_file = request.files.get("image")
    rect_raw = request.form.get("rect")
    mask_data_url = request.form.get("maskDataUrl")
    selection_mode = request.form.get("selectionMode", default="box")
    padding = request.form.get("padding", type=int, default=8)
    inpaint_radius = request.form.get("inpaintRadius", type=int, default=5)
    inpaint_method = request.form.get("inpaintMethod", default="telea")
    refine_edges = request.form.get("refineEdges", default="true").lower() == "true"

    if image_file is None:
        return jsonify({"error": "An image is required."}), 400

    if selection_mode == "box" and not rect_raw:
        return jsonify({"error": "A rectangle selection is required in box mode."}), 400

    if selection_mode == "brush" and not mask_data_url:
        return jsonify({"error": "A brush mask is required in brush mode."}), 400

    try:
        result = remove_object_from_upload(
            image_stream=image_file.stream,
            selection_mode=selection_mode,
            rect_json=rect_raw,
            mask_data_url=mask_data_url,
            padding=padding,
            inpaint_radius=inpaint_radius,
            inpaint_method=inpaint_method,
            refine_edges=refine_edges,
        )
    except ObjectRemovalError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        return jsonify({"error": "Unexpected server error while processing the image."}), 500

    return jsonify(result)


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(debug=True)
