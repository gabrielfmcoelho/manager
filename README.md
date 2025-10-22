# WhatsApp Management Platform

A comprehensive WhatsApp management platform built with Next.js (frontend) and FastAPI (backend), enabling users to manage WhatsApp chats, schedule messages, and automate messaging workflows.

## 🚀 Features

### Phase 1 (MVP)
- ✅ **User Authentication** - Secure JWT-based authentication with role-based access control
- ✅ **WhatsApp Connection** - Connect via QR code or pairing code with real-time status updates
- ✅ **Chat Management** - View, search, pin, and archive WhatsApp conversations
- ✅ **Message Viewing** - Display message history with media support and search
- ✅ **Message Scheduling** - Schedule messages to individuals or groups with recurring options

## 🛠️ Tech Stack

### Backend
- **FastAPI** - High-performance async API framework
- **PostgreSQL** - Primary relational database
- **MongoDB** - Document storage for messages and chats
- **SQLAlchemy** - ORM with Alembic migrations
- **Celery** - Distributed task queue
- **RabbitMQ** - Message broker
- **Redis** - Caching (optional)

### Frontend
- **Next.js 14** - React framework with App Router
- **TypeScript** - Type-safe development
- **Tailwind CSS** - Utility-first styling
- **shadcn/ui** - Component library
- **TanStack Query** - Server state management
- **Zustand** - Client state management
- **Socket.io** - WebSocket for real-time updates

## 📋 Prerequisites

- Docker & Docker Compose
- Node.js 18+ (for local development)
- Python 3.11+ (for local development)

## 🚀 Quick Start

### 1. Clone the repository
```bash
git clone <repository-url>
cd painel-wpp
```

### 2. Configure environment variables
```bash
# Backend
cp backend/.env.example backend/.env

# Frontend
cp frontend/.env.example frontend/.env

# Edit the .env files with your configuration
```

### 3. Start with Docker Compose
```bash
docker-compose up -d
```

This will start all services:
- **Backend API**: http://localhost:8000
- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs
- **PostgreSQL**: localhost:5432
- **MongoDB**: localhost:27017
- **RabbitMQ Management**: http://localhost:15672

### 4. Run database migrations
```bash
docker-compose exec backend alembic upgrade head
```

### 5. Access the application
- Frontend: http://localhost:3000
- API Documentation: http://localhost:8000/docs
- RabbitMQ Management: http://localhost:15672 (guest/guest)

## 📁 Project Structure

```
painel-wpp/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # API routes
│   │   ├── models/         # SQLAlchemy models
│   │   ├── schemas/        # Pydantic schemas
│   │   ├── services/       # Business logic
│   │   ├── database/       # Database connections
│   │   ├── celery_app/     # Celery tasks
│   │   ├── middleware/     # Custom middleware
│   │   └── utils/          # Utilities
│   ├── tests/              # Backend tests
│   └── alembic/            # Database migrations
├── frontend/               # Next.js frontend
│   ├── src/
│   │   ├── app/           # Next.js pages
│   │   ├── components/    # React components
│   │   ├── lib/           # Utilities
│   │   ├── hooks/         # Custom hooks
│   │   ├── store/         # State management
│   │   └── types/         # TypeScript types
└── docker-compose.yml     # Docker services
```

## 🔧 Development

### Backend Development

#### Local setup without Docker
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Start Celery worker
celery -A app.celery_app.celery worker --loglevel=info

# Start Celery beat
celery -A app.celery_app.celery beat --loglevel=info
```

#### Run tests
```bash
pytest
pytest --cov=app tests/  # With coverage
```

#### Linting
```bash
ruff check .
ruff format .
```

### Frontend Development

#### Local setup without Docker
```bash
cd frontend
npm install

# Start development server
npm run dev
```

#### Build for production
```bash
npm run build
npm start
```

#### Linting
```bash
npm run lint
```

## 🗄️ Database

### Create a new migration
```bash
cd backend
alembic revision --autogenerate -m "description of changes"
alembic upgrade head
```

### Rollback migration
```bash
alembic downgrade -1
```

## 🔐 Environment Variables

### Backend (.env)
```bash
# Application
APP_NAME=whatsapp-panel
APP_ENV=development
DEBUG=true
SECRET_KEY=your-secret-key-here

# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/whatsapp_db
MONGODB_URL=mongodb://localhost:27017/whatsapp_db

# RabbitMQ
RABBITMQ_URL=amqp://guest:guest@localhost:5672/

# JWT
JWT_SECRET_KEY=your-jwt-secret-key
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=15
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# WhatsApp API
WHATSAPP_API_URL=http://localhost:3000
WHATSAPP_API_USERNAME=admin
WHATSAPP_API_PASSWORD=password
```

### Frontend (.env)
```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000/ws
```

## 📚 API Documentation

Once the backend is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 🧪 Testing

### Run all tests
```bash
# Backend
cd backend
pytest

# Frontend
cd frontend
npm test
```

## 🚢 Deployment

### Production Docker Build
```bash
docker-compose -f docker-compose.prod.yml up -d
```

### Environment-specific configs
- Development: `docker-compose.yml`
- Production: `docker-compose.prod.yml`

## 📖 Documentation

- [Architecture Documentation](./ARCHITECTURE.md) - Complete technical specification
- [TODO List](./TODO.md) - Development task breakdown
- [API Documentation](http://localhost:8000/docs) - Interactive API docs

## 🔒 Security

- JWT-based authentication
- Password hashing with bcrypt
- Rate limiting on all endpoints
- CORS protection
- SQL injection prevention
- XSS protection
- Environment variable secrets

## 🤝 Contributing

1. Create a feature branch
2. Make your changes
3. Run tests and linting
4. Submit a pull request

## 📝 License

[Your License Here]

## 👥 Authors

[Your Name/Team]

## 🐛 Known Issues

See [Issues](./issues.md) for current known issues.

## 📞 Support

For support, email [your-email] or open an issue.

## 🗺️ Roadmap

### Phase 2 (Planned)
- Analytics Dashboard
- Auto-responders
- Bulk messaging with CSV import
- Media library
- Advanced scheduling features
- Multi-user support
- Webhooks and integrations

---

Made with ❤️ using FastAPI and Next.js
