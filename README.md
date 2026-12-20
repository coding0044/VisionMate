# VisionMate

VisionMate is a Phase 1 visual assistant prototype. Upload a still image or video, run actual object detection with Ultralytics YOLO, inspect confidence, counts, approximate horizontal positions and annotated output, and optionally hear a spoken summary.

> **Accessibility note:** this prototype describes objects recognized by a general-purpose detector. It is not a substitute for a mobility aid, orientation training, or a human assistant; it may miss hazards and can be wrong. Do not rely on it for safety-critical decisions.

## What is included

- React, Vite, TypeScript, Tailwind CSS and Axios user interface.
- FastAPI service with `/health`, model readiness, image/video analysis and safe annotated-result access.
- Real pretrained **Ultralytics YOLOv8n** weights (`yolov8n.pt`), downloaded automatically on first startup.
- Image analysis for JPEG, PNG and WEBP, including confidence, bounding boxes, counts and left/center/right positions.
- Video analysis for MP4, AVI and MOV; samples at most one frame per configured interval, aggregates objects and reports timestamped frame results.
- Optional browser speech synthesis and a clearly marked coming-soon camera option.
- No database and no deployment configuration.

## Requirements

- Python 3.10–3.12 (tested with Python 3.12).
- Node.js 20.19+ or 22.12+.
- Internet access on the backend's first start to download YOLO weights and Python packages.
- For video support, an OpenCV build with the relevant video codecs. MP4/H.264 support depends on the local OpenCV/FFmpeg build.

## Run locally

From the project root, open two terminals.

### Backend (PowerShell)

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The first startup downloads `yolov8n.pt` and can take a while. To use the workspace `.venv` instead, create it from the project root and activate it before changing to `backend`.

### Frontend (PowerShell, new terminal)

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open the Vite URL printed in the terminal (normally `http://localhost:5173`). The frontend calls `http://127.0.0.1:8000` by default.

### Configuration

Backend settings are read from `backend/.env`; see [backend/.env.example](backend/.env.example). `MODEL_NAME` defaults to `yolov8n.pt`. `MAX_UPLOAD_SIZE_MB`, `VIDEO_SAMPLE_INTERVAL_SECONDS`, `MAX_VIDEO_FRAMES`, and `CORS_ORIGINS` can be adjusted. The Vite `VITE_API_BASE_URL` setting is in `frontend/.env.example`.

## API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Application and model status |
| `GET` | `/health/model` | YOLO readiness and load error, if any |
| `POST` | `/api/v1/analyze/image` | Analyze a multipart image (`file`) |
| `POST` | `/api/v1/analyze/video` | Analyze a multipart video (`file`) |
| `GET` | `/api/v1/results/{filename}` | Safely serve a generated annotated image |

Interactive API documentation is available at `/docs`.

## Tests

Run backend tests from the project root with the virtual environment active:

```powershell
pytest backend/tests -q
```

The tests cover validation and spatial-position behavior without requiring model downloads. The end-to-end checks below require the downloaded model weights and usable media/codecs.

## Limitations

- YOLOv8n is a general object detector trained on COCO classes, not a specialized accessibility or hazard-detection model.
- Position is a coarse horizontal estimate; depth, distance, direction of travel and scene safety are not inferred.
- Video processing samples frames rather than tracking continuously. The cap and interval are configurable.
- Browser speech support depends on the user's browser and operating system.
- Camera input, accounts, persistence, databases and deployment are intentionally out of scope for Phase 1.
