# FastAPI Authentication Backend

A **production-ready** FastAPI authentication backend with **strict type safety** and enterprise-grade features. Built with Python, FastAPI, SQLAlchemy, and PostgreSQL.

## 🚀 Features

### 🎯 **Type Safety (Zero Any/Unknown Types)**
- ✅ **100% Type Coverage** - All functions, parameters, and returns are explicitly typed
- ✅ **Pydantic V2** - Runtime validation with strict schemas
- ✅ **Pyright** - Static type checking configured to strict mode
- ✅ **No Any/Unknown** - All types are explicitly defined in interfaces

### 🔐 **Authentication System**
- ✅ **JWT Authentication** - Secure token-based authentication
- ✅ **Google OAuth 2.0** - Social login integration
- ✅ **Password Reset** - OTP-based recovery via email
- ✅ **Bcrypt Hashing** - Secure password storage
- ✅ **Role-Based Access** - Admin authorization middleware

### 🏗️ **Architecture**
- ✅ **Clean Architecture** - Repository pattern with separation of concerns
- ✅ **Feature-Based Structure** - Each feature has own routes, service, repository
- ✅ **Async/Await** - Full async support with SQLAlchemy 2.0
- ✅ **Type-Safe ORM** - SQLAlchemy with Mapped annotations

### 🔧 **Python-Specific Features**
1. **Execution Time Logging Decorator** - `@log_execution_time` for performance monitoring
2. **File Generator** - Memory-efficient large file processing line by line
3. **Background Tasks** - Async background job processing
4. **Pyright Integration** - Pre-commit hook for type checking

### 🎨 **Additional Features**
- ✅ **Socket.IO** - Real-time AI chatbot with Google Gemini
- ✅ **CRUD Operations** - Full user management with pagination
- ✅ **Email Service** - Beautiful HTML emails with aiosmtplib
- ✅ **Structured Logging** - JSON logs with execution timing
- ✅ **Pre-commit Hooks** - Black, isort, ruff, pyright, mypy

## 📁 Project Structure

```
fastAPI_backend/
├── app/
│   ├── core/                      # Core functionality
│   │   ├── config.py              # Settings management
│   │   ├── database.py            # Database connection
│   │   ├── security.py            # JWT, password hashing
│   │   ├── middleware.py          # Auth middleware
│   │   └── logging.py             # Logging configuration
│   │
│   ├── models/                    # SQLAlchemy models
│   │   └── user.py                # User model (matches Prisma schema)
│   │
│   ├── interfaces/                # Type interfaces (Pydantic)
│   │   ├── auth.py                # Auth schemas
│   │   └── common.py              # Shared schemas
│   │
│   ├── features/                  # Feature modules
│   │   └── auth/                  # Authentication feature
│   │       ├── repository.py      # Data access layer
│   │       ├── service.py         # Business logic
│   │       └── routes.py          # API endpoints
│   │
│   ├── utils/                     # Utilities
│   │   ├── decorators.py          # Custom decorators
│   │   ├── generators.py          # File generators
│   │   ├── email.py               # Email service
│   │   └── background_tasks.py    # Async tasks
│   │
│   ├── main.py                    # FastAPI app factory
│   └── socket.py                  # Socket.IO handlers
│
├── alembic/                       # Database migrations
├── logs/                          # Application logs
├── main.py                        # Application entry point
├── requirements.txt               # Python dependencies
├── pyproject.toml                 # Project configuration
├── alembic.ini                    # Alembic configuration
├── .env.example                   # Environment template
└── .pre-commit-config.yaml        # Pre-commit hooks

```

## 🛠️ Installation

### Prerequisites

- Python 3.11+
- PostgreSQL 12+
- pip or poetry

### Setup

1. **Clone and navigate to the project**
   ```bash
   cd Basic-auth-api/fastAPI_backend
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # Linux/Mac
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**
   ```bash
   copy .env.example .env
   # Edit .env with your configuration
   ```

5. **Database setup**
   ```bash
   # The backend uses the existing PostgreSQL database from Node.js backend
   # No need to create tables - they already exist!
   
   # Optional: Create Alembic migration for tracking
   alembic revision --autogenerate -m "Initial migration"
   ```

6. **Install pre-commit hooks**
   ```bash
   pre-commit install
   ```

7. **Run the server**
   ```bash
   # Development
   python main.py
   
   # Or with uvicorn
   uvicorn main:app --reload --host 0.0.0.0 --port 5000
   ```

## 🔧 Environment Variables

Create a `.env` file with the following variables:

```env
# Database (use existing Node.js backend database)
DATABASE_URL=postgresql://postgres:password@localhost:5432/basic_auth

# JWT
JWT_SECRET=your-super-secret-jwt-key
JWT_EXPIRES_IN_HOURS=24

# Email
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USER=your-email@gmail.com
EMAIL_PASSWORD=your-app-password

# Google OAuth
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
GOOGLE_CALLBACK_URL=http://localhost:5000/api/auth/google/callback

# Frontend
FRONTEND_URL=http://localhost:3000

# Admin
ADMIN_EMAILS=admin@example.com

# Gemini AI
GEMINI_API_KEY=your-gemini-api-key

# Server
PORT=5000
HOST=0.0.0.0
DEBUG=True
```

## 📚 API Endpoints

### Authentication
- `POST /api/auth/signup` - Register new user
- `POST /api/auth/login` - User login
- `GET /api/auth/profile` - Get user profile (protected)
- `GET /api/auth/users?page=1&limit=20` - Get users with pagination (protected)

### Password Reset
- `POST /api/auth/forgot-password` - Request OTP via email
- `POST /api/auth/reset-password` - Reset password with OTP

### OAuth
- `POST /api/auth/google/success` - Handle Google OAuth token
- `GET /api/auth/oauth/status` - Check OAuth configuration

### Utility
- `GET /api/auth/health` - Health check
- `GET /api/auth/check-email?email=test@example.com` - Check email exists

### WebSocket
- `ws://localhost:5000/socket.io` - Socket.IO connection for AI chat

## 🎯 Python-Specific Features

### 1. Execution Time Logging Decorator

```python
from app.utils.decorators import log_execution_time

@log_execution_time
async def my_function():
    # Function execution time will be automatically logged
    ...
```

### 2. Large File Generator

```python
from app.utils.generators import read_large_file_lines_async

async for line in read_large_file_lines_async("large_file.txt"):
    process_line(line)  # Memory efficient processing
```

### 3. Background Tasks

```python
from fastapi import BackgroundTasks
from app.utils.background_tasks import send_email_async

@router.post("/endpoint")
async def endpoint(background_tasks: BackgroundTasks):
    background_tasks.add_task(send_email_async, email, subject, content)
```

### 4. Type Safety

All schemas use strict Pydantic V2 models with no `Any` or `Unknown` types:

```python
class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    provider: Optional[str] = None
    emailVerified: bool = False
    createdAt: datetime
    updatedAt: datetime
```

## 🔍 Type Checking

```bash
# Run pyright
pyright app/

# Run mypy
mypy app/

# Run all pre-commit checks
pre-commit run --all-files
```

## 🧪 Testing

```bash
# Run tests
pytest

# With coverage
pytest --cov=app --cov-report=html
```

## 🚀 Deployment

```bash
# Build for production
python -m build

# Run with gunicorn
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:5000
```

## 📝 Code Quality

- **Black** - Code formatting
- **isort** - Import sorting
- **Ruff** - Fast linting
- **Pyright** - Static type checking (strict mode)
- **MyPy** - Additional type checking

## 🔗 Integration with Frontend

This backend is fully compatible with the existing Next.js frontend at `next-frontend/`. Both use the same PostgreSQL database and API contracts.

```bash
# Start backend (terminal 1)
cd fastAPI_backend
python main.py

# Start frontend (terminal 2)
cd next-frontend
npm run dev
```

## 📊 Database Compatibility

The SQLAlchemy models are designed to be 100% compatible with the existing Prisma schema:

- Same table name: `users`
- Same column names: `createdAt`, `updatedAt`, `resetOTP`, etc.
- Same data types and constraints
- No database migration needed!

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run pre-commit hooks: `pre-commit run --all-files`
5. Submit a pull request

## 📄 License

MIT

## 🆘 Support

For issues, please create a GitHub issue or contact support.
