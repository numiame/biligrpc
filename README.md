# BiliGRPC

Bilibili gRPC 客户端 — 抖音风格竖屏刷视频。

## 功能
- **抖音风格 Feed：** 竖屏全屏滚动浏览B站关注动态
- **自动播放：** 滑到即播，DASH 分离式音视频
- **登录：** TV 端 QR 码扫码登录（access_key 认证）
- **收藏 & 历史：** 本地 SQLite 管理收藏和浏览历史
- **gRPC 直连：** 通过 gRPC API 直连B站，模拟官方客户端
- **点赞：** 一键点赞/取消点赞（DynThumb gRPC）

## 技术栈
- **Backend:** Python + FastAPI + gRPC (grpcio) + SQLite
- **Frontend:** React + TypeScript + Vite + Zustand

## 环境要求
- Node.js & npm
- Python 3.12+

## 快速开始

### 1. 编译 Proto
```bash
cd backend
pip install -r requirements.txt
python app/compile_proto.py
```

### 2. 启动后端
```bash
cd backend
python -m uvicorn app.main:app --reload
```
后端运行于 `http://localhost:8000`

### 3. 启动前端
```bash
cd frontend
npm install
npm run dev
```
前端运行于 `http://localhost:5173`

## 使用方法
1. 打开应用
2. 使用B站手机APP扫码登录
3. 上下滑动浏览视频
4. ❤️ 点赞 / ⭐ 收藏
5. 点击右上角 ⚙️ 调整画质、编码、播放模式

## Docker 部署
```bash
docker-compose up -d --build
```