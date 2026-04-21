const imageInput = document.getElementById("imageInput");
const boxModeButton = document.getElementById("boxModeButton");
const brushModeButton = document.getElementById("brushModeButton");
const modeDescription = document.getElementById("modeDescription");
const processButton = document.getElementById("processButton");
const resetSelectionButton = document.getElementById("resetSelectionButton");
const statusText = document.getElementById("statusText");
const canvasHint = document.getElementById("canvasHint");
const paddingInput = document.getElementById("paddingInput");
const radiusInput = document.getElementById("radiusInput");
const brushSizeInput = document.getElementById("brushSizeInput");
const methodInput = document.getElementById("methodInput");
const refineEdgesInput = document.getElementById("refineEdgesInput");
const paddingValue = document.getElementById("paddingValue");
const radiusValue = document.getElementById("radiusValue");
const brushSizeValue = document.getElementById("brushSizeValue");

const compareFrame = document.getElementById("compareFrame");
const compareBefore = document.getElementById("compareBefore");
const compareAfter = document.getElementById("compareAfter");
const compareDivider = document.getElementById("compareDivider");
const compareSlider = document.getElementById("compareSlider");
const compareValue = document.getElementById("compareValue");
const overlayPreview = document.getElementById("overlayPreview");
const maskPreview = document.getElementById("maskPreview");
const downloadLink = document.getElementById("downloadLink");

const metricSize = document.getElementById("metricSize");
const metricMaskPixels = document.getElementById("metricMaskPixels");
const metricCoverage = document.getElementById("metricCoverage");
const metricProcessing = document.getElementById("metricProcessing");

const canvas = document.getElementById("editorCanvas");
const ctx = canvas.getContext("2d");

const boxModeDescription =
  "Draw a rectangle around the unwanted object and let GrabCut refine the foreground.";
const brushModeDescription =
  "Paint directly over the object for manual mask control. Useful for complex or irregular shapes.";

let image = null;
let imageFile = null;
let imageUrl = null;
let selectionMode = "box";
let selection = null;
let dragStart = null;
let isDragging = false;
let scale = 1;
let maskCanvas = null;
let maskContext = null;

function setStatus(message, isError = false) {
  statusText.textContent = message;
  statusText.style.color = isError ? "#9f220f" : "";
}

function updateRangeLabels() {
  paddingValue.textContent = `${paddingInput.value} px`;
  radiusValue.textContent = `${radiusInput.value} px`;
  brushSizeValue.textContent = `${brushSizeInput.value} px`;
}

function createMaskCanvas(width, height) {
  maskCanvas = document.createElement("canvas");
  maskCanvas.width = width;
  maskCanvas.height = height;
  maskContext = maskCanvas.getContext("2d");
  maskContext.clearRect(0, 0, width, height);
}

function resetMetrics() {
  metricSize.textContent = "-";
  metricMaskPixels.textContent = "-";
  metricCoverage.textContent = "-";
  metricProcessing.textContent = "-";
}

function resetResults() {
  compareFrame.classList.add("empty");
  compareBefore.removeAttribute("src");
  compareAfter.removeAttribute("src");
  overlayPreview.removeAttribute("src");
  maskPreview.removeAttribute("src");
  downloadLink.classList.add("hidden");
  downloadLink.removeAttribute("href");
  compareSlider.value = 50;
  syncCompareSlider();
  resetMetrics();
}

function fitCanvasToImage(img) {
  const previousScale = scale;
  const maxWidth = canvas.parentElement.clientWidth - 2;
  const maxHeight = 620;
  scale = Math.min(maxWidth / img.width, maxHeight / img.height, 1);
  canvas.width = Math.round(img.width * scale);
  canvas.height = Math.round(img.height * scale);

  if (selection && previousScale > 0) {
    const scaleRatio = scale / previousScale;
    selection = {
      x: selection.x * scaleRatio,
      y: selection.y * scaleRatio,
      width: selection.width * scaleRatio,
      height: selection.height * scaleRatio,
    };
  }
}

function drawBrushMask() {
  if (!maskCanvas || !image) {
    return;
  }

  ctx.save();
  ctx.globalAlpha = 0.4;
  ctx.drawImage(maskCanvas, 0, 0, canvas.width, canvas.height);
  ctx.restore();
}

function drawBoxSelection() {
  if (!selection) {
    return;
  }

  ctx.save();
  ctx.fillStyle = "rgba(187, 77, 47, 0.16)";
  ctx.strokeStyle = "#bb4d2f";
  ctx.lineWidth = 2;
  ctx.setLineDash([8, 6]);
  ctx.fillRect(selection.x, selection.y, selection.width, selection.height);
  ctx.strokeRect(selection.x, selection.y, selection.width, selection.height);
  ctx.restore();
}

function drawCanvas() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  if (!image) {
    return;
  }

  ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
  drawBrushMask();
  if (selectionMode === "box") {
    drawBoxSelection();
  }
}

function normalizeRect(rect) {
  const x = rect.width >= 0 ? rect.x : rect.x + rect.width;
  const y = rect.height >= 0 ? rect.y : rect.y + rect.height;
  const width = Math.abs(rect.width);
  const height = Math.abs(rect.height);
  return { x, y, width, height };
}

function canvasPointFromEvent(event) {
  const bounds = canvas.getBoundingClientRect();
  return {
    x: Math.max(0, Math.min(canvas.width, event.clientX - bounds.left)),
    y: Math.max(0, Math.min(canvas.height, event.clientY - bounds.top)),
  };
}

function selectionForServer() {
  if (!selection) {
    return null;
  }

  return {
    x: Math.round(selection.x / scale),
    y: Math.round(selection.y / scale),
    width: Math.round(selection.width / scale),
    height: Math.round(selection.height / scale),
  };
}

function hasBrushPixels() {
  if (!maskCanvas || !maskContext) {
    return false;
  }

  const pixels = maskContext.getImageData(0, 0, maskCanvas.width, maskCanvas.height).data;
  for (let index = 3; index < pixels.length; index += 4) {
    if (pixels[index] > 0) {
      return true;
    }
  }
  return false;
}

function maskDataUrlForServer() {
  return maskCanvas ? maskCanvas.toDataURL("image/png") : null;
}

function canProcess() {
  if (!imageFile || !image) {
    return false;
  }

  if (selectionMode === "box") {
    return Boolean(selection && selection.width >= 5 && selection.height >= 5);
  }

  return hasBrushPixels();
}

function syncButtons() {
  const ready = canProcess();
  processButton.disabled = !ready;
  resetSelectionButton.disabled = !image || (!selection && !hasBrushPixels());
}

function setMode(nextMode) {
  selectionMode = nextMode;
  boxModeButton.classList.toggle("active", nextMode === "box");
  brushModeButton.classList.toggle("active", nextMode === "brush");
  modeDescription.textContent = nextMode === "box" ? boxModeDescription : brushModeDescription;
  canvasHint.textContent = nextMode === "box" ? "Drag to create a bounding box" : "Drag to paint the object mask";
  selection = null;
  if (maskContext) {
    maskContext.clearRect(0, 0, maskCanvas.width, maskCanvas.height);
  }
  resetResults();
  drawCanvas();
  syncButtons();
  setStatus(nextMode === "box" ? "Draw a rectangle around the object." : "Paint over the object you want to remove.");
}

function paintOnMask(fromPoint, toPoint) {
  if (!maskContext) {
    return;
  }

  const scaledBrushSize = Math.max(6, Math.round(Number(brushSizeInput.value) / scale));
  maskContext.save();
  maskContext.strokeStyle = "rgba(255, 255, 255, 1)";
  maskContext.lineCap = "round";
  maskContext.lineJoin = "round";
  maskContext.lineWidth = scaledBrushSize;
  maskContext.beginPath();
  maskContext.moveTo(fromPoint.x / scale, fromPoint.y / scale);
  maskContext.lineTo(toPoint.x / scale, toPoint.y / scale);
  maskContext.stroke();
  maskContext.restore();
}

function syncCompareSlider() {
  const value = Number(compareSlider.value);
  compareAfter.style.clipPath = `inset(0 ${100 - value}% 0 0)`;
  compareDivider.style.left = `${value}%`;
  compareValue.textContent = `${value}%`;
}

function updateMetrics(meta) {
  metricSize.textContent = `${meta.width} x ${meta.height}`;
  metricMaskPixels.textContent = meta.maskPixels.toLocaleString();
  metricCoverage.textContent = `${meta.coveragePercent}%`;
  metricProcessing.textContent = `${meta.processingMs} ms`;
}

function loadImageFile(file) {
  imageFile = file;
  selection = null;
  resetResults();

  if (imageUrl) {
    URL.revokeObjectURL(imageUrl);
  }

  imageUrl = URL.createObjectURL(file);
  const nextImage = new Image();
  nextImage.onload = () => {
    image = nextImage;
    fitCanvasToImage(image);
    createMaskCanvas(image.width, image.height);
    drawCanvas();
    syncButtons();
    canvasHint.textContent = selectionMode === "box" ? "Drag to create a bounding box" : "Drag to paint the object mask";
    setStatus(selectionMode === "box" ? "Draw a rectangle around the object." : "Paint over the object you want to remove.");
  };
  nextImage.src = imageUrl;
}

imageInput.addEventListener("change", (event) => {
  const [file] = event.target.files;
  if (file) {
    loadImageFile(file);
  }
});

boxModeButton.addEventListener("click", () => setMode("box"));
brushModeButton.addEventListener("click", () => setMode("brush"));

canvas.addEventListener("pointerdown", (event) => {
  if (!image) {
    return;
  }

  const point = canvasPointFromEvent(event);
  dragStart = point;
  isDragging = true;

  if (selectionMode === "box") {
    selection = { x: point.x, y: point.y, width: 0, height: 0 };
  } else {
    paintOnMask(point, point);
  }

  drawCanvas();
});

canvas.addEventListener("pointermove", (event) => {
  if (!isDragging || !dragStart) {
    return;
  }

  const point = canvasPointFromEvent(event);
  if (selectionMode === "box") {
    selection = normalizeRect({
      x: dragStart.x,
      y: dragStart.y,
      width: point.x - dragStart.x,
      height: point.y - dragStart.y,
    });
  } else {
    paintOnMask(dragStart, point);
    dragStart = point;
  }
  drawCanvas();
});

function endInteraction() {
  if (!isDragging) {
    return;
  }

  isDragging = false;
  dragStart = null;
  if (selectionMode === "box") {
    if (selection && (selection.width < 5 || selection.height < 5)) {
      selection = null;
      setStatus("Selection is too small. Draw a larger rectangle.", true);
    } else {
      setStatus("Selection ready. Generate the clean result when you are ready.");
    }
  } else if (hasBrushPixels()) {
    setStatus("Brush mask ready. Generate the clean result when you are ready.");
  }

  drawCanvas();
  syncButtons();
}

canvas.addEventListener("pointerup", endInteraction);
canvas.addEventListener("pointerleave", endInteraction);

resetSelectionButton.addEventListener("click", () => {
  selection = null;
  if (maskContext) {
    maskContext.clearRect(0, 0, maskCanvas.width, maskCanvas.height);
  }
  resetResults();
  drawCanvas();
  syncButtons();
  setStatus(selectionMode === "box" ? "Draw a rectangle around the object." : "Paint over the object you want to remove.");
});

processButton.addEventListener("click", async () => {
  if (!canProcess()) {
    setStatus("Upload an image and create a valid selection first.", true);
    return;
  }

  const formData = new FormData();
  formData.append("image", imageFile);
  formData.append("selectionMode", selectionMode);
  formData.append("padding", paddingInput.value);
  formData.append("inpaintRadius", radiusInput.value);
  formData.append("inpaintMethod", methodInput.value);
  formData.append("refineEdges", String(refineEdgesInput.checked));

  if (selectionMode === "box") {
    formData.append("rect", JSON.stringify(selectionForServer()));
  } else {
    formData.append("maskDataUrl", maskDataUrlForServer());
  }

  processButton.disabled = true;
  setStatus("Processing image...");

  try {
    const response = await fetch("/api/remove", {
      method: "POST",
      body: formData,
    });
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(payload.error || "Failed to process image.");
    }

    compareBefore.src = payload.original;
    compareAfter.src = payload.result;
    overlayPreview.src = payload.overlay;
    maskPreview.src = payload.mask;
    compareFrame.classList.remove("empty");
    downloadLink.href = payload.result;
    downloadLink.classList.remove("hidden");
    updateMetrics(payload.meta);
    syncCompareSlider();
    setStatus("Object removed successfully.");
  } catch (error) {
    setStatus(error.message, true);
  } finally {
    processButton.disabled = false;
  }
});

compareSlider.addEventListener("input", syncCompareSlider);

window.addEventListener("resize", () => {
  if (!image) {
    return;
  }

  fitCanvasToImage(image);
  drawCanvas();
});

paddingInput.addEventListener("input", updateRangeLabels);
radiusInput.addEventListener("input", updateRangeLabels);
brushSizeInput.addEventListener("input", updateRangeLabels);

updateRangeLabels();
syncCompareSlider();
