# 部署 BiliGRPC (Linux / Docker)

## 环境要求

1. Linux 服务器（Debian/Ubuntu 推荐）
2. 域名指向服务器 IP（如 `bili.example.com`）
3. Docker & Docker Compose
   ```bash
   curl -fsSL https://get.docker.com | sh
   ```
4. Git

## 步骤 1: 克隆仓库

```bash
git clone https://github.com/numiame/biligrpc.git
cd biligrpc
```

## 步骤 2: 配置 Docker Compose

生产环境建议绑定 localhost（配合 Nginx 反代）：

```yaml
    ports:
      - "127.0.0.1:8000:8000" # Backend
...
    ports:
      - "127.0.0.1:5173:80"   # Frontend
```

## 步骤 3: 启动服务

```bash
docker compose up -d --build
```

查看日志：
```bash
docker compose logs -f
```

## 步骤 4: 配置 Nginx 反代 + HTTPS

```bash
sudo apt update
sudo apt install nginx certbot python3-certbot-nginx
sudo nano /etc/nginx/sites-available/biligrpc
```

Nginx 配置（替换 `bili.example.com`）：

```nginx
server {
    server_name bili.example.com;

    location / {
        proxy_pass http://127.0.0.1:5173;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_read_timeout 300s;
    }

    location /api/bilibili/proxy/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_buffering off;
        proxy_read_timeout 600s;
    }
}
```

启用站点 + HTTPS：
```bash
sudo ln -s /etc/nginx/sites-available/biligrpc /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
sudo certbot --nginx -d bili.example.com
```

## 步骤 5: 验证

访问 `https://bili.example.com`：
1. 扫码登录
2. 检查动态 feed 是否加载
3. 尝试播放视频

## 常见问题

- **502 Bad Gateway**: 检查容器是否运行 `docker ps`
- **视频无法播放**: 检查后端日志 `docker compose logs backend`
- **gRPC 连接失败**: 确认服务器能访问 `grpc.biliapi.net:443`
