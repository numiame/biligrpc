# Dy2Scroll

A high-performance Bilibili Shorts/TikTok style viewer and downloader.

## Features
- **Douyin Style Feed:** Vertical full-screen scrolling for Bilibili dynamic feed.
- **Auto-Play:** Videos play automatically on scroll (muted by default).
- **Login:** Secure QR code login via official Bilibili API.
- **Collection & Download:** Click the **Heart** button to favorite and download video to server.
- **Backend:** FastAPI + SQLite + BBDown integration.

## Prerequisites
- Node.js & npm
- Python 3.12+
- **BBDown** (CLI tool) must be installed and in system PATH for local non-Docker runs.
  - [Download BBDown](https://github.com/nilaoda/BBDown/releases)

## Quick Start (Local)

### 1. Start Backend
```powershell
cd backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```
Server runs at `http://localhost:8000`.

### 2. Start Frontend
```powershell
cd frontend
npm install
npm run dev
```
App runs at `http://localhost:5173`.

## Usage
1. Open App.
2. Scan QR code with Bilibili App to login.
3. Scroll to view videos.
4. Click the **Heart** icon to download to `backend/downloads/`.
5. Click **Logout** icon (Top Right) to switch accounts.

## Deployment (Docker / Debian)
Required: Docker & Docker Compose.

1. Clone repository to server.
2. Run:
```bash
docker-compose up -d --build
```
3. Access via `http://<server-ip>`.
4. Downloads will be available in `./backend/downloads` on the host.