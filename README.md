# ResumeIQ — QA Resume Screener

AI-powered resume screening utility for QA/Testing roles, built with FastAPI and Claude.

---

## Project Structure

```
resumeiq/
├── main.py            # FastAPI app and routes
├── screener.py        # Anthropic Claude API logic
├── parser.py          # PDF / DOCX text extraction
├── templates/
│   └── index.html     # Frontend UI (Jinja2 template)
├── static/            # CSS / JS assets (if separated later)
├── .env               # Your API key — never commit this
├── .env.example       # Safe template to share
├── requirements.txt
├── Dockerfile
├── nginx.conf
└── README.md
```

---

## Step 1 — Prerequisites

- Python 3.11 or higher
- pip
- An Anthropic API key from https://console.anthropic.com

---

## Step 2 — Clone and Set Up

```bash
git clone <your-repo-url> resumeiq
cd resumeiq

# Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

---

## Step 3 — Configure Environment Variables

```bash
cp .env .env
```

Edit `.env` and replace the placeholder with your real key:

```
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxxxxx
```

---

## Step 4 — Run Locally

```bash
uvicorn main:app --reload --port 8000
```

Open your browser at: http://localhost:8000

The `--reload` flag auto-restarts the server when you save a file — useful during development.

You can also explore the auto-generated API docs at: http://localhost:8000/docs

---

## Step 5 — Deploy to a Server (Ubuntu/Debian)

### 5a. Copy project to server

```bash
scp -r ./resumeiq user@your-server-ip:/home/user/resumeiq
```

Or clone directly on the server if it has git access.

### 5b. Install dependencies on server

```bash
cd /home/user/resumeiq
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 5c. Set the environment variable

```bash
echo "ANTHROPIC_API_KEY=sk-ant-your-key" >> .env
```

### 5d. Run with Uvicorn (background)

For a quick persistent start:

```bash
nohup uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2 &
```

For a production-grade setup, use systemd (see Step 6).

---

## Step 6 — Systemd Service (keeps app running after reboot)

Create the service file:

```bash
sudo nano /etc/systemd/system/resumeiq.service
```

Paste the following (adjust paths as needed):

```ini
[Unit]
Description=ResumeIQ FastAPI App
After=network.target

[Service]
User=your-username
WorkingDirectory=/home/your-username/resumeiq
EnvironmentFile=/home/your-username/resumeiq/.env
ExecStart=/home/your-username/resumeiq/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable resumeiq
sudo systemctl start resumeiq
sudo systemctl status resumeiq   # verify it's running
```

---

## Step 7 — Nginx Reverse Proxy (production)

```bash
sudo apt install nginx -y
sudo cp nginx.conf /etc/nginx/sites-available/resumeiq
sudo ln -s /etc/nginx/sites-available/resumeiq /etc/nginx/sites-enabled/
sudo nginx -t          # test config
sudo systemctl reload nginx
```

Edit `nginx.conf` first and replace `your-domain.com` with your actual domain.

---

## Step 8 — HTTPS with Let's Encrypt (optional but recommended)

```bash
sudo apt install certbot python3-certbot-nginx -y
sudo certbot --nginx -d your-domain.com
```

Certbot will automatically edit your Nginx config and set up auto-renewal.

---

## Step 9 — Docker Deployment (alternative)

```bash
# Build the image
docker build -t resumeiq .

# Run with your .env file
docker run -d \
  --name resumeiq \
  -p 8000:8000 \
  --env-file .env \
  --restart unless-stopped \
  resumeiq
```

Check logs:

```bash
docker logs -f resumeiq
```

---

## API Reference

### POST /analyze

Accepts a multipart form with the following fields:

| Field         | Type   | Required | Default      | Description                        |
|---------------|--------|----------|--------------|------------------------------------|
| `resume_text` | string | No*      | `""`         | Plain text of resume               |
| `file`        | file   | No*      | `null`       | PDF, DOC, or DOCX upload           |
| `role`        | string | No       | `QA Engineer`| Role name for context              |
| `keywords`    | string | No       | `""`         | Comma-separated must-have keywords |
| `threshold`   | int    | No       | `60`         | Minimum score to shortlist         |
| `exp_level`   | string | No       | `any`        | `any / junior / mid / senior`      |

*Either `resume_text` or `file` must be provided.

**Response (200 OK):**
```json
{
  "score": 78,
  "verdict": "GOOD FIT",
  "keyword_hits": ["Selenium", "JIRA", "Agile"],
  "keyword_misses": ["Docker", "BDD"],
  "breakdown": {
    "keyword": 75,
    "experience": 80,
    "tools": 70,
    "certs": 90
  },
  "summary": "Strong automation background with Selenium and TestNG..."
}
```

### GET /health

Returns `{"status": "ok"}` — used by load balancers and monitoring tools.

---

## Security Notes

- The `ANTHROPIC_API_KEY` lives in `.env` on the server and is never sent to the browser.
- Add `.env` to `.gitignore` — it is already included in this project.
- File uploads are processed in memory — no files are written to disk.
- Consider adding authentication (e.g., HTTP Basic Auth in Nginx) if the tool should be internal-only.
