# FastAPI Backend Setup Guide

## Quick Start

### 1. Create Virtual Environment

```bash
cd c:\PyPrograms\Basic-auth-api\fastAPI_backend

# Create venv
python -m venv venv

# Activate
venv\Scripts\activate  # Windows
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

```bash
copy .env.example .env
```

Edit `.env` and set your values:
- **DATABASE_URL** - Use same database as Node.js backend
- **JWT_SECRET** - Must match frontend expectations
- **EMAIL_USER/PASSWORD** - For OTP emails
- **GOOGLE_CLIENT_ID/SECRET** - For OAuth
- **GEMINI_API_KEY** - For AI chatbot

### 4. Install asyncpg (Required for async PostgreSQL)

```bash
pip install asyncpg aiofiles
```

### 5. Setup Pre-commit Hooks

```bash
pre-commit install
```

### 6. Run the Server

```bash
# Development mode
python main.py

# Or with uvicorn directly
uvicorn main:app --reload --host 0.0.0.0 --port 5000
```

### 7. Test the API

Visit:
- **API Docs**: http://localhost:5000/docs
- **Root**: http://localhost:5000/
- **Health Check**: http://localhost:5000/api/auth/health

## Database Compatibility

✅ **No migration needed!** The FastAPI backend uses your existing PostgreSQL database.

The SQLAlchemy models match the Prisma schema exactly:
- Table name: `users`
- Column names: `createdAt`, `updatedAt`, `emailVerified`, etc.
- All constraints and relationships preserved

## Python-Specific Features

### 1. Execution Time Logging

Every function decorated with `@log_execution_time` automatically logs:
- Start time
- End time
- Duration in seconds
- Success/error status

Check `logs/app.log` for detailed execution metrics.

### 2. Large File Processing

```python
# Example usage
from app.utils.generators import read_large_file_lines_async

async for line in read_large_file_lines_async("large_file.txt"):
    process_line(line)  # Memory efficient!
```

### 3. Background Tasks

FastAPI's background tasks are used throughout:
- Email sending (async)
- OTP cleanup
- File processing

### 4. Type Safety

Run type checking:

```bash
# Pyright (strict mode)
pyright app/

# MyPy
mypy app/

# All checks
pre-commit run --all-files
```

## Testing with Frontend

### Terminal 1 - Backend
```bash
cd c:\PyPrograms\Basic-auth-api\fastAPI_backend
python main.py
```

### Terminal 2 - Frontend
```bash
cd c:\PyPrograms\Basic-auth-api\next-frontend
npm run dev
```

### Frontend Configuration

Update `next-frontend/.env` if needed:
```env
NEXT_PUBLIC_API_URL=http://localhost:5000/api
```

## API Endpoints (Same as Node.js)

All endpoints match your Node.js backend:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/auth/signup` | POST | Register user |
| `/api/auth/login` | POST | Login user |
| `/api/auth/profile` | GET | Get profile (protected) |
| `/api/auth/users` | GET | List users with pagination |
| `/api/auth/forgot-password` | POST | Request OTP |
| `/api/auth/reset-password` | POST | Reset password |
| `/api/auth/google/success` | POST | OAuth token verification |
| `/api/auth/oauth/status` | GET | OAuth config status |
| `/api/auth/check-email` | GET | Check email exists |
| `/api/auth/health` | GET | Health check |

## WebSocket/Socket.IO

AI Chatbot available at: `ws://localhost:5000/socket.io`

Events:
- `chat_message` - Send message to AI
- `ai_response` - Receive AI response
- `typing` / `stop_typing` - Typing indicators

## Code Quality Tools

### Format Code
```bash
black app/
isort app/
```

### Lint Code
```bash
ruff check app/
```

### Type Check
```bash
pyright app/
mypy app/
```

### Run All Checks
```bash
pre-commit run --all-files
```

## Common Issues

### 1. Import Error: asyncpg

**Solution:**
```bash
pip install asyncpg
```

### 2. Database Connection Error

**Check:**
- PostgreSQL is running
- DATABASE_URL is correct
- Database exists (created by Node.js backend)

### 3. Socket.IO Not Working

**Install:**
```bash
pip install python-socketio aiohttp
```

### 4. Google OAuth Fails

**Verify:**
- GOOGLE_CLIENT_ID matches frontend
- Token verification settings

## Development Tips

### 1. Watch Logs

```bash
tail -f logs/app.log
```

### 2. Database Queries

All queries are logged in development mode. Check console output.

### 3. Auto-reload

Use `--reload` flag for automatic reloading on code changes:
```bash
uvicorn main:app --reload
```

### 4. Debug Mode

Set in `.env`:
```env
DEBUG=True
LOG_LEVEL=DEBUG
```

## Production Deployment

### 1. Update Environment

```env
ENVIRONMENT=production
DEBUG=False
LOG_LEVEL=INFO
```

### 2. Use Production Server

```bash
pip install gunicorn

gunicorn main:app \
  -w 4 \
  -k uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:5000 \
  --access-logfile - \
  --error-logfile -
```

### 3. Use Process Manager

**Option 1: systemd (Linux)**
```bash
sudo systemctl start fastapi-backend
sudo systemctl enable fastapi-backend
```

**Option 2: PM2 (Cross-platform)**
```bash
pm2 start main.py --name fastapi-backend --interpreter python
pm2 save
```

## Monitoring

### Health Check
```bash
curl http://localhost:5000/api/auth/health
```

### Logs
```bash
# View logs
tail -f logs/app.log

# Search logs
grep "ERROR" logs/app.log
```

### Performance Metrics

All functions with `@log_execution_time` log their execution time. Monitor `logs/app.log` for slow queries.

## Troubleshooting

### Port Already in Use

```bash
# Find process on port 5000
netstat -ano | findstr :5000

# Kill process (Windows)
taskkill /PID <PID> /F
```

### Permission Errors

Run as administrator or check file permissions.

### Module Not Found

```bash
# Reinstall all dependencies
pip install -r requirements.txt --force-reinstall
```

## Support

- **API Documentation**: http://localhost:5000/docs
- **ReDoc**: http://localhost:5000/redoc
- **Logs**: `logs/app.log`

## Next Steps

1. ✅ Backend is running on port 5000
2. ✅ Frontend is running on port 3000
3. ✅ Test authentication flow
4. ✅ Test user pagination
5. ✅ Test password reset
6. ✅ Test Google OAuth
7. ✅ Test Socket.IO chat

Everything should work exactly as it did with the Node.js backend!
