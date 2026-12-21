# VisionMate

VisionMate is a visual assistant prototype. Upload a still image or video, run object detection with Ultralytics YOLO and approximate metric-depth estimation with Depth Anything V2 Metric, inspect confidence, counts, horizontal positions and annotated output, and optionally hear a spoken summary.

> **Accessibility note:** this prototype describes objects recognized by a general-purpose detector. It is not a substitute for a mobility aid, orientation training, or a human assistant; it may miss hazards and can be wrong. Do not rely on it for safety-critical decisions.

## What is included

- React, Vite, TypeScript, Tailwind CSS and Axios user interface.
- FastAPI service with `/health`, model readiness, image/video analysis and safe annotated-result access.
- Real pretrained **Ultralytics YOLOv8n** weights (`yolov8n.pt`), downloaded automatically on first startup.
- Official **Depth Anything V2 Metric** ViT-S metric-depth checkpoint, selected as indoor Hypersim by default; weights are downloaded automatically on first startup.
- Image analysis for JPEG, PNG and WEBP, including confidence, bounding boxes, counts and left/center/right positions.
- Video analysis for MP4, AVI and MOV; samples up to 16 frames across the full clip by default, reuses both loaded models and reports timestamped detection and distance results.
- Colorized depth-map output and object-level median distance estimates, marked unavailable when the map region is invalid or too inconsistent.
- Optional browser speech synthesis and a clearly marked coming-soon camera option.
- No database and no deployment configuration.

The implementation uses the [official Depth Anything V2 metric-depth code and model table](https://github.com/DepthAnything/Depth-Anything-V2/tree/main/metric_depth). Its inference method returns an H×W map in meters; the selected dataset profile sets the documented 20 m indoor or 80 m outdoor maximum.

## Requirements

- Python 3.10–3.12 (tested with Python 3.12).
- Node.js 20.19+ or 22.12+.
- Internet access on the backend's first start to download YOLO weights and Python packages.
- About 100 MB of disk space for the default depth checkpoint. The official Depth Anything V2 source is included as a pinned Git submodule.
- For video support, an OpenCV build with the relevant video codecs. MP4/H.264 support depends on the local OpenCV/FFmpeg build.

## Run locally

From the project root, open two terminals.

### Backend (PowerShell)

```powershell
git submodule update --init --recursive
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The first startup downloads `yolov8n.pt` and the selected metric-depth checkpoint and can take a while. The depth checkpoint is stored in `backend/models/depth_anything_v2/` and is ignored by Git. To use the workspace `.venv` instead, create it from the project root and activate it before changing to `backend`.

### Frontend (PowerShell, new terminal)

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open the Vite URL printed in the terminal (normally `http://localhost:5173`). The frontend calls `http://127.0.0.1:8000` by default.

### Configuration

Backend settings are read from `backend/.env`; see [backend/.env.example](backend/.env.example). `MODEL_NAME` defaults to `yolov8n.pt`. `DEPTH_DATASET` selects `indoor` (Hypersim, 20 m maximum) or `outdoor` (Virtual KITTI 2, 80 m maximum); `DEPTH_ENCODER` selects `vits`, `vitb` or `vitl` (default `vits` for lower resource use); `DEPTH_INPUT_SIZE` defaults to the official 518-pixel inference size. `INFERENCE_CPU_THREADS` defaults to 4 to avoid CPU thread oversubscription. `VIDEO_SAMPLE_INTERVAL_SECONDS` controls desired temporal spacing and `MAX_VIDEO_FRAMES` caps inference while sampling across the full clip (default 16). `MAX_UPLOAD_SIZE_MB` and `CORS_ORIGINS` can also be adjusted. The Vite `VITE_API_BASE_URL` setting is in `frontend/.env.example`.

## API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Application and model status |
| `GET` | `/health/model` | YOLO readiness and load error, if any |
| `GET` | `/health/depth` | Metric-depth readiness, selected dataset/device and load error |
| `POST` | `/api/v1/analyze/image` | Analyze a multipart image (`file`) |
| `POST` | `/api/v1/analyze/video` | Analyze a multipart video (`file`) |
| `GET` | `/api/v1/results/{filename}` | Safely serve a generated annotated image |
| `GET` | `/api/v1/depth-maps/{filename}` | Safely serve a colorized metric depth map |

Interactive API documentation is available at `/docs`.

## Tests

Run backend tests from the project root with the virtual environment active:

```powershell
pytest backend/tests -q
```

The tests cover upload validation, spatial-position behavior, robust per-box depth statistics, and safe depth-map output without requiring model downloads. Model-backed tests require the downloaded model weights and usable media/codecs.

## Limitations

- YOLOv8n is a general object detector trained on COCO classes, not a specialized accessibility or hazard-detection model.
- Metric depth uses the official Hypersim indoor or Virtual KITTI 2 outdoor checkpoint and its documented BGR-to-RGB, aspect-preserving resize and ImageNet normalization. Each bounding-box distance is the median of valid metric depth pixels in a slightly inset region; estimates are suppressed for small or highly inconsistent regions.
- The model is trained on synthetic datasets. Its output unit is meters according to the official metric model, but real-scene accuracy and calibration have not been independently measured for VisionMate. Dataset mismatch, object/background pixels, occlusion, lighting and camera characteristics can materially affect results. Distances are approximate, not verified measurements.
- Video processing samples frames rather than tracking objects. Per-class distance medians are summarized over samples, but detections are not identity-tracked; changes may result from camera movement, scene changes, different instances or model noise. The application does not infer that an object is approaching or moving away.
- The default uses ViT-S and automatically selects CUDA, Apple MPS when available, or CPU. CPU inference is slower. Larger encoders require substantially more memory and compute.
- Position is a coarse horizontal estimate. Depth estimates do not establish that a path is clear or safe.
- Browser speech support depends on the user's browser and operating system.
- Camera input, accounts, persistence, databases and deployment are intentionally out of scope for Phase 1.
