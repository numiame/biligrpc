# Deploying Dy2Scroll on Linux (Debian/Ubuntu)

This guide covers deploying the Dy2Scroll application using Docker Compose and configuring Nginx with HTTPS.

## Prerequisites

1.  **Server**: A Linux server (Debian/Ubuntu recommended) with public IP.
2.  **Domain**: A domain name pointing to your server IP (e.g., `dy.example.com`).
3.  **Docker**: Installed on the server.
    ```bash
    curl -fsSL https://get.docker.com | sh
    ```
4.  **Docker Compose**: Installed (usually included with modern Docker as `docker compose`).
5.  **Git**: Installed to clone the repository.
6.  **BBDown**: (Optional if running in Docker, as it should be in the container, but currently the backend Dockerfile needs to include it. **Note**: The provided Dockerfile assumes `bbdown` is installed. You may need to update `backend/Dockerfile` to download it or mount it.)

## Step 1: Clone Repository

```bash
git clone https://github.com/numiame/dy2scroll.git
cd dy2scroll
```

## Step 2: Configure Docker Compose

Ensure `docker-compose.yml` is ready. The default configuration exposes:
- Frontend on port `5173` (mapped to host).
- Backend on port `8000` (mapped to host).

For production, you might want to bind them to localhost only if using a reverse proxy.
Modify `docker-compose.yml`:

```yaml
    ports:
      - "127.0.0.1:8000:8000" # Backend
...
    ports:
      - "127.0.0.1:5173:80"   # Frontend (Nginx inside container serves on 80)
```

**Note on BBDown in Docker:**
Ensure your `backend/Dockerfile` installs `bbdown`. If not, add this to `backend/Dockerfile`:
```dockerfile
# Add to backend/Dockerfile
RUN curl -L https://github.com/nilaoda/BBDown/releases/download/1.6.1/BBDown_1.6.1_20230621_linux-x64.zip -o bbdown.zip \
    && unzip bbdown.zip -d /usr/local/bin \
    && chmod +x /usr/local/bin/BBDown \
    && rm bbdown.zip
```
(You may need to install `unzip` and `curl` via `apt-get` in the Dockerfile first).

## Step 3: Start Services

```bash
docker compose up -d --build
```

Check logs:
```bash
docker compose logs -f
```

## Step 4: Configure Nginx (Reverse Proxy & HTTPS)

Install Nginx on the host:
```bash
sudo apt update
sudo apt install nginx certbot python3-certbot-nginx
```

Create a configuration file:
```bash
sudo nano /etc/nginx/sites-available/dy2scroll
```

Paste the following configuration (replace `dy.example.com` with your domain):

```nginx
server {
    server_name dy.example.com;

    # Frontend
    location / {
        proxy_pass http://127.0.0.1:5173;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    # Backend API
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        
        # Increase timeout for long downloads
        proxy_read_timeout 300s;
    }

    # Optional: Serve Downloads directly via Nginx for speed
    location /downloads/ {
        alias /path/to/your/dy2scroll/backend/downloads/;
        autoindex off;
    }
}
```

Enable the site:
```bash
sudo ln -s /etc/nginx/sites-available/dy2scroll /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## Step 5: Enable HTTPS (SSL)

Run Certbot to automatically obtain and configure SSL certificates:

```bash
sudo certbot --nginx -d dy.example.com
```

Follow the prompts. Certbot will update your Nginx config to force HTTPS.

## Step 6: Verify

Access `https://dy.example.com`.
1. Login with QR Code.
2. Check if feeds load.
3. Try downloading a video.

## Troubleshooting

- **BBDown not found**: Check backend logs. If running in Docker, ensure BBDown binary is present in the container.
- **Permission denied (Downloads)**: Ensure the `backend/downloads` directory on the host is writable by the Docker container user.
  ```bash
  chmod 777 backend/downloads
  ```
- **502 Bad Gateway**: Check if Docker containers are running (`docker ps`).
