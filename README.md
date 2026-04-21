# AI-Powered Background Object Removal Tool

A polished course-project demo for removing unwanted objects from photos and reconstructing the background automatically.

## Current capabilities

- Upload an image in the browser
- Remove an object using `Box Mode` or `Brush Mode`
- Generate a segmentation mask automatically
- Reconstruct the background with OpenCV inpainting
- Inspect `before/after`, binary mask, and colored overlay
- View image size, mask coverage, and processing time
- Download the cleaned output image

## Why this version is practical

- Fast enough for a live presentation
- Easy to operate without technical knowledge
- Clean interface that looks like a real product demo
- Code structure is ready for future ML upgrades

## Tech stack

- `Python 3.12`
- `Flask` for the backend and API
- `OpenCV` for segmentation and inpainting
- `NumPy` and `Pillow` for image processing
- `HTML/CSS/JavaScript` for the frontend

## How to run

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Start the app

```bash
python app.py
```

### 3. Open it in the browser

```text
http://127.0.0.1:5000
```

## How to use

1. Upload an image.
2. Choose `Box Mode` if the object is compact and easy to frame.
3. Choose `Brush Mode` if the object has an irregular shape.
4. Adjust `padding`, `brush size`, and `inpaint radius`.
5. Click `Generate Clean Result`.
6. Compare the original and processed image, then download the result.

## Project structure

```text
app.py
requirements.txt
src/object_remover/
  __init__.py
  image_utils.py
  pipeline.py
templates/
  index.html
static/
  app.js
  styles.css
tests/
  test_pipeline.py
```

## Notes for your presentation

- This version demonstrates the full workflow of an object removal system.
- It is not yet using heavy deep learning models such as `YOLO`, `SAM`, or diffusion inpainting.
- The application already matches your presentation topic well because it includes:
  - object selection
  - masking
  - background reconstruction
  - user-friendly interaction

## Best future upgrades

- Add automatic object detection with `YOLOv8`
- Add better segmentation with `SAM`
- Replace classical inpainting with `LaMa` or diffusion inpainting
- Support multiple objects in a single image
- Export side-by-side result reports for evaluation

## Verification

The project was tested locally with:

```bash
python -m pytest -q
```
"# IPR" 
"# IPR" 
"# IPR" 
