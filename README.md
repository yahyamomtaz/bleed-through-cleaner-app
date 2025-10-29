# Bleed-Through Cleaner

A web application for removing bleed-through effects from historical document images using deep learning.

## Demo

🔗 **Live Demo:** https://bleed-through-cleaner-app-469035949643.europe-west1.run.app/

<img src="Screenshot.png" width="600" alt="Application Screenshot">

## Overview

This application uses PyTorch-based models to automatically detect and remove bleed-through artifacts from scanned historical manuscripts. The system processes images asynchronously with real-time status updates.

### System Architecture
<img src="diagram.png" width="600" alt="Application Diagram">

**Tech Stack:**
- Frontend: React
- Backend: Flask + Gunicorn
- ML Models: PyTorch (Residual Attention U-Net)
- Storage: Temporary file system (`/tmp`)

## Local Development

### Prerequisites
- Node.js & npm
- Python 3.8+
- PyTorch

### Setup

1. **Build the frontend:**
```bash
   cd frontend
   npm install
   npm run build
   cd ..
```

2. **Install backend dependencies:**
```bash
   cd backend
   pip install -r requirements.txt
```

3. **Run locally:**
```bash
   python app.py
```
   
   The app will be available at `http://localhost:5000`

## Deployment to Google Cloud Run

### Build Docker Image

Build for amd64 architecture (required for Cloud Run):
```bash
docker build \
  --platform linux/amd64 \
  -t gcr.io/bleed-through-cleaner/bleed-through-cleaner-app:latest \
  .
```

### Push to Google Container Registry
```bash
docker push gcr.io/bleed-through-cleaner/bleed-through-cleaner-app:latest
```

### Deploy to Cloud Run

Deploy with high memory/CPU allocation for PyTorch models:
```bash
gcloud run deploy bleed-through-cleaner-app \
  --image gcr.io/bleed-through-cleaner/bleed-through-cleaner-app:latest \
  --region europe-west1 \
  --platform managed \
  --allow-unauthenticated \
  --memory 8Gi \
  --cpu 4 \
  --timeout 900
```

**Resource Requirements:**
- **Memory:** 8GB (for PyTorch model loading)
- **CPU:** 4 cores
- **Timeout:** 900s (15 minutes for large images)

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/predict` | POST | Upload image and start processing |
| `/api/status/<task_id>` | GET | Check processing status |
| `/results/<filename>` | GET | Retrieve processed image |
| `/api/cancel/<task_id>` | POST | Cancel ongoing processing |

## Results

input & output

<p align="left">
  <img src="input.png" width="225" alt="input">
  <img src="output.png" width="210" alt="output">
</p>

## Citation

If you use this application in your research, please cite:
```bibtex
@article{ettari2025minimizing,
  title={Minimizing Bleed-Through Effect in Medieval Manuscripts with Machine Learning and Robust Statistics},
  author={Ettari, A. and Brescia, M. and Conte, S. and Momtaz, Y. and Russo, G.},
  journal={Journal of Imaging},
  volume={11},
  number={5},
  pages={136},
  year={2025},
  doi={10.3390/jimaging11050136}
}
```

## Acknowledgments

This work is based on the research paper on minimizing bleed-through effects in medieval manuscripts.