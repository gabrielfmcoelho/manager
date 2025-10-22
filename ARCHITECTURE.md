# WhatsApp Management Platform - Architecture & Technical Specification

## Table of Contents
- [System Overview](#system-overview)
- [Architecture Diagram](#architecture-diagram)
- [Core Features](#core-features)
- [Security Architecture](#security-architecture)
- [Database Schemas](#database-schemas)
- [API Endpoints](#api-endpoints)
- [Project Structure](#project-structure)
- [Technology Stack](#technology-stack)
- [Data Flow Examples](#data-flow-examples)
- [Monitoring & Logging](#monitoring--logging)

---

## System Overview

A comprehensive WhatsApp management platform built with Next.js (frontend) and FastAPI (backend), enabling users to manage WhatsApp chats, schedule messages, and automate messaging workflows through the WhatsApp API MultiDevice.

### High-Level Goals
- **Connect** WhatsApp accounts via QR code or pairing code
- **Manage** chats and messages with real-time updates
- **Schedule** messages to individuals or groups with recurring options
- **Analyze** messaging activity and engagement metrics
- **Automate** responses and bulk messaging campaigns

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         FRONTEND (Next.js)                       │
│  • Authentication UI     • QR Code Display   • Chat Dashboard    │
│  • Message Scheduler     • Real-time Updates (WebSocket)         │
└──────────────────────────┬──────────────────────────────────────┘
                           │ REST API / WebSocket
┌──────────────────────────▼──────────────────────────────────────┐
│                       BACKEND (FastAPI)                          │
│  • REST API              • WebSocket Server  • Auth (JWT)        │
│  • WhatsApp API Proxy    • Business Logic    • Rate Limiting     │
└──────┬────────────┬──────────────┬────────────┬─────────────────┘
       │            │              │            │
       ▼            ▼              ▼            ▼
┌─────────┐  ┌──────────┐   ┌──────────┐  ┌─────────────┐
│PostgreSQL│  │ MongoDB  │   │ RabbitMQ │  │ WhatsApp API│
│(Users,   │  │(Messages,│   │ (Queue)  │  │(External)   │
│Schedules)│  │ Chats)   │   └────┬─────┘  └─────────────┘
└──────────┘  └──────────┘        │
                                  ▼
                           ┌──────────────┐
                           │    Celery    │
                           │  • Worker    │
                           │  • Beat      │
                           └──────────────┘
```

### Component Responsibilities

#### **Frontend (Next.js)**
- Server-side rendering and static generation
- User authentication and session management
- Real-time chat interface with WebSocket
- QR code display for WhatsApp connection
- Message scheduling interface
- Analytics dashboards
- Responsive design for mobile/desktop

#### **Backend (FastAPI)**
- RESTful API endpoints
- WebSocket server for real-time updates
- JWT-based authentication
- Rate limiting and request throttling
- WhatsApp API integration and proxy
- Business logic and validation
- Background task coordination

#### **PostgreSQL**
- User accounts and profiles
- Scheduled messages and templates
- Contact groups and lists
- WhatsApp connection metadata
- System configurations

#### **MongoDB**
- Chat conversations (high volume)
- Message history (high throughput)
- Media metadata and references
- Analytics and metrics aggregation
- Search indexes for full-text search

#### **RabbitMQ**
- Message queue for async tasks
- Task routing and distribution
- Dead letter queue for failed tasks
- Priority queuing for urgent messages

#### **Celery**
- Background task processing
- Scheduled task execution (Beat)
- Message sending queue
- Data synchronization tasks
- Analytics computation

---

## Core Features

### Phase 1 - MVP (Minimum Viable Product)

#### 1. Authentication System
- User registration with email verification
- Secure login with JWT tokens
- Password reset functionality
- Role-based access control (Admin, User)
- Session management
- Multi-factor authentication (optional)

#### 2. WhatsApp Connection
- **QR Code Login**: Generate and display QR code for scanning
- **Pairing Code Login**: Alternative login method with 8-digit code
- **Connection Monitoring**: Real-time status updates
- **Auto-reconnect**: Automatic reconnection on disconnection
- **Multi-device Support**: Manage multiple connected devices
- **Logout**: Clean disconnection and session cleanup

#### 3. Chat Management
- **List Active Chats**: Display all conversations (contacts + groups)
- **Search & Filter**: Find chats by name, date, or status
- **Chat Details**: View participant info, media, settings
- **Pin/Unpin**: Keep important chats at the top
- **Archive**: Hide inactive chats
- **Sync**: Real-time synchronization with WhatsApp

#### 4. Message Viewing
- **Message History**: Paginated message display
- **Media Support**: View images, videos, documents
- **Search Messages**: Full-text search within conversations
- **Filter Options**: By date range, media type, sender
- **Message Details**: Delivery status, timestamp, reactions
- **Export**: Download message history

#### 5. Message Scheduling
- **Single Message**: Schedule to one contact
- **Bulk Messages**: Schedule to multiple contacts/groups
- **One-time Schedule**: Send once at specified time
- **Recurring Schedule**: Daily, weekly, monthly patterns
- **Template Support**: Use pre-defined message templates
- **Status Tracking**: Monitor pending, sent, failed messages
- **Edit/Cancel**: Modify or cancel scheduled messages

### Phase 2 - Advanced Features

#### 6. Bulk Messaging
- Contact list management
- CSV import for contacts
- Message templates with variables
- Personalization (name, custom fields)
- Send rate limiting to avoid blocks
- Delivery confirmation tracking

#### 7. Media Management
- Media library for images, videos, files
- Template media messages
- Media compression and optimization
- Cloud storage integration
- Media analytics

#### 8. Analytics Dashboard
- Messages sent/received statistics
- Contact engagement metrics
- Delivery and read rates
- Response time analysis
- Peak activity hours
- Export reports (PDF, Excel)

#### 9. Auto-responders
- Keyword-based auto-replies
- Time-based responses (business hours)
- Out-of-office messages
- Welcome messages for new contacts
- Custom trigger rules

#### 10. Advanced Scheduling
- Timezone-aware scheduling
- Smart send time optimization
- Message queuing and throttling
- A/B testing for messages
- Campaign management

---

## Security Architecture

### Authentication & Authorization

#### JWT Token Strategy
```yaml
Access Token:
  - Expiry: 15 minutes
  - Storage: Memory (frontend state)
  - Claims: user_id, email, role, exp

Refresh Token:
  - Expiry: 7 days
  - Storage: HTTP-only secure cookie
  - Claims: user_id, token_id, exp
  - Rotation: New refresh token on each refresh
```

#### User Roles & Permissions
```python
SUPER_ADMIN:
  - Full system access
  - Manage all users
  - System configuration
  - View all data

ADMIN:
  - Manage users in organization
  - View all conversations
  - Access analytics
  - Configure settings

USER:
  - Own conversations only
  - Schedule messages
  - View own analytics
  - Manage own templates

VIEWER:
  - Read-only access
  - No message sending
  - View assigned conversations
```

### API Security

#### Rate Limiting
```python
# Per endpoint rate limits
Authentication:
  - Login: 5 requests / 5 minutes / IP
  - Register: 3 requests / hour / IP
  - Password reset: 3 requests / hour / email

API Endpoints:
  - Read operations: 100 requests / minute / user
  - Write operations: 30 requests / minute / user
  - Bulk operations: 10 requests / minute / user

WhatsApp API:
  - Send message: 20 requests / minute / user
  - Media upload: 10 requests / minute / user
```

#### Input Validation
- Pydantic models for request validation
- Phone number format validation
- File type and size restrictions
- SQL injection prevention (parameterized queries)
- XSS protection (content sanitization)
- CSRF protection for state-changing operations

#### CORS Configuration
```python
ALLOWED_ORIGINS = [
    "http://localhost:3000",  # Development
    "https://yourdomain.com"   # Production
]

ALLOWED_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE"]
ALLOWED_HEADERS = ["Content-Type", "Authorization"]
ALLOW_CREDENTIALS = True
```

### WhatsApp API Security

#### Credential Management
```bash
# Environment variables
WHATSAPP_API_URL=http://whatsapp-api:3000
WHATSAPP_API_USERNAME=admin
WHATSAPP_API_PASSWORD=encrypted_password
WHATSAPP_API_TIMEOUT=30

# Encryption at rest
- Sensitive data encrypted with AES-256
- Encryption keys stored in secure vault
- Regular key rotation (90 days)
```

#### API Communication
- Basic Authentication for all requests
- TLS/SSL for all connections
- Request signing for critical operations
- API key rotation capability
- Request/response logging (sanitized)

### Database Security

#### PostgreSQL
```sql
-- Row-level security
CREATE POLICY user_isolation ON users
  USING (auth.uid() = id);

CREATE POLICY schedule_isolation ON scheduled_messages
  USING (auth.uid() = user_id);

-- Separate database users
- app_user: Read/Write on application tables
- migration_user: Schema modifications only
- readonly_user: Read-only for analytics
```

#### MongoDB
```javascript
// Field-level encryption
{
  "encryptedFields": {
    "message.content": {
      "algorithm": "AEAD_AES_256_CBC_HMAC_SHA_512"
    }
  }
}

// Authentication
- SCRAM-SHA-256 authentication
- Separate users per service
- IP whitelist restrictions
```

#### Backup Strategy
```yaml
PostgreSQL:
  - Full backup: Daily at 2 AM
  - Incremental: Every 6 hours
  - Retention: 30 days
  - Encrypted backups

MongoDB:
  - Continuous backup with point-in-time recovery
  - Snapshot: Every 6 hours
  - Retention: 14 days
  - Replica set with 3 nodes
```

---

## Database Schemas

### PostgreSQL Schema

#### Users Table
```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    role VARCHAR(50) NOT NULL DEFAULT 'USER',
    is_active BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    email_verified_at TIMESTAMP,
    last_login_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    CONSTRAINT valid_role CHECK (role IN ('SUPER_ADMIN', 'ADMIN', 'USER', 'VIEWER'))
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_role ON users(role) WHERE is_active = TRUE;
```

#### WhatsApp Connections Table
```sql
CREATE TABLE whatsapp_connections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    phone_number VARCHAR(20),
    device_name VARCHAR(255),
    connection_status VARCHAR(50) NOT NULL DEFAULT 'disconnected',
    qr_code_url TEXT,
    qr_generated_at TIMESTAMP,
    qr_expires_at TIMESTAMP,
    session_data JSONB,
    last_connected_at TIMESTAMP,
    last_disconnected_at TIMESTAMP,
    disconnect_reason VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    CONSTRAINT valid_status CHECK (
        connection_status IN ('disconnected', 'connecting', 'connected', 'error')
    ),
    CONSTRAINT one_connection_per_user UNIQUE(user_id)
);

CREATE INDEX idx_whatsapp_user_id ON whatsapp_connections(user_id);
CREATE INDEX idx_whatsapp_status ON whatsapp_connections(connection_status);
```

#### Scheduled Messages Table
```sql
CREATE TABLE scheduled_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    message_template TEXT NOT NULL,
    recipients JSONB NOT NULL, -- [{phone: "xxx", name: "yyy"}]
    schedule_type VARCHAR(50) NOT NULL,
    scheduled_at TIMESTAMP NOT NULL,
    timezone VARCHAR(50) DEFAULT 'UTC',
    recurrence_pattern JSONB, -- {freq: "daily", interval: 1, until: "date"}
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    sent_count INTEGER DEFAULT 0,
    failed_count INTEGER DEFAULT 0,
    total_recipients INTEGER,
    sent_at TIMESTAMP,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    CONSTRAINT valid_schedule_type CHECK (
        schedule_type IN ('once', 'recurring')
    ),
    CONSTRAINT valid_status CHECK (
        status IN ('pending', 'processing', 'sent', 'partially_sent', 'failed', 'cancelled')
    )
);

CREATE INDEX idx_schedule_user_id ON scheduled_messages(user_id);
CREATE INDEX idx_schedule_status ON scheduled_messages(status) WHERE status IN ('pending', 'processing');
CREATE INDEX idx_schedule_time ON scheduled_messages(scheduled_at) WHERE status = 'pending';
```

#### Message Templates Table
```sql
CREATE TABLE message_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    variables JSONB, -- ["name", "company", "date"]
    category VARCHAR(100),
    usage_count INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    CONSTRAINT unique_template_name_per_user UNIQUE(user_id, name)
);

CREATE INDEX idx_template_user_id ON message_templates(user_id);
CREATE INDEX idx_template_category ON message_templates(category) WHERE is_active = TRUE;
```

#### Contact Groups Table
```sql
CREATE TABLE contact_groups (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    contacts JSONB NOT NULL, -- [{phone: "xxx", name: "yyy", custom_fields: {}}]
    contact_count INTEGER DEFAULT 0,
    tags VARCHAR(255)[],
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    CONSTRAINT unique_group_name_per_user UNIQUE(user_id, name)
);

CREATE INDEX idx_contact_group_user_id ON contact_groups(user_id);
CREATE INDEX idx_contact_group_tags ON contact_groups USING GIN(tags);
```

#### Audit Log Table
```sql
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(100),
    resource_id UUID,
    ip_address INET,
    user_agent TEXT,
    details JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_audit_user_id ON audit_logs(user_id);
CREATE INDEX idx_audit_action ON audit_logs(action);
CREATE INDEX idx_audit_created_at ON audit_logs(created_at DESC);
```

### MongoDB Schema

#### Chats Collection
```javascript
{
  _id: ObjectId,
  user_id: String, // UUID from PostgreSQL
  chat_jid: String, // WhatsApp JID (unique per user)
  name: String,
  chat_type: String, // 'individual', 'group'
  last_message: {
    id: String,
    content: String,
    timestamp: ISODate,
    is_from_me: Boolean
  },
  last_message_time: ISODate,
  unread_count: Number,
  is_pinned: Boolean,
  is_archived: Boolean,
  is_muted: Boolean,
  labels: [String],
  metadata: {
    avatar_url: String,
    status: String,
    phone_number: String,
    // For groups
    group_info: {
      group_id: String,
      owner_jid: String,
      participant_count: Number,
      is_admin: Boolean,
      is_announce: Boolean,
      is_locked: Boolean
    }
  },
  created_at: ISODate,
  updated_at: ISODate
}

// Indexes
db.chats.createIndex({ user_id: 1, chat_jid: 1 }, { unique: true })
db.chats.createIndex({ user_id: 1, last_message_time: -1 })
db.chats.createIndex({ user_id: 1, is_pinned: 1, last_message_time: -1 })
db.chats.createIndex({ user_id: 1, name: "text" })
```

#### Messages Collection
```javascript
{
  _id: ObjectId,
  user_id: String,
  chat_jid: String,
  message_id: String, // WhatsApp message ID
  sender_jid: String,
  content: String,
  message_type: String, // 'text', 'image', 'video', 'audio', 'document', 'contact', 'location', 'poll'
  media: {
    url: String,
    filename: String,
    mime_type: String,
    file_size: Number,
    thumbnail_url: String,
    width: Number,
    height: Number,
    duration: Number // For audio/video
  },
  is_from_me: Boolean,
  timestamp: ISODate,
  status: String, // 'pending', 'sent', 'delivered', 'read', 'failed'
  metadata: {
    quoted_message_id: String,
    quoted_content: String,
    mentions: [String], // JIDs of mentioned users
    reactions: [{
      jid: String,
      emoji: String,
      timestamp: ISODate
    }],
    is_forwarded: Boolean,
    is_view_once: Boolean,
    is_ephemeral: Boolean,
    ephemeral_duration: Number
  },
  created_at: ISODate,
  indexed_at: ISODate
}

// Indexes
db.messages.createIndex({ user_id: 1, chat_jid: 1, timestamp: -1 })
db.messages.createIndex({ user_id: 1, message_id: 1 }, { unique: true })
db.messages.createIndex({ user_id: 1, chat_jid: 1, message_type: 1 })
db.messages.createIndex({ user_id: 1, content: "text" })
db.messages.createIndex({ timestamp: 1 }, { expireAfterSeconds: 7776000 }) // 90 days TTL
```

#### Message Analytics Collection
```javascript
{
  _id: ObjectId,
  user_id: String,
  date: ISODate, // Date without time (for daily aggregation)
  metrics: {
    messages_sent: Number,
    messages_received: Number,
    unique_contacts_messaged: Number,
    unique_contacts_received: Number,
    media_sent: {
      image: Number,
      video: Number,
      audio: Number,
      document: Number
    },
    scheduled_messages: Number,
    scheduled_messages_sent: Number,
    scheduled_messages_failed: Number
  },
  hourly_breakdown: [{
    hour: Number, // 0-23
    messages_sent: Number,
    messages_received: Number
  }],
  created_at: ISODate,
  updated_at: ISODate
}

// Indexes
db.message_analytics.createIndex({ user_id: 1, date: -1 }, { unique: true })
```

---

## API Endpoints

### Base URL Structure
```
Production: https://api.yourdomain.com
Development: http://localhost:8000
API Version: /api/v1
WebSocket: ws://localhost:8000/ws
```

### Authentication Endpoints
**Base Path:** `/api/v1/auth`

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/register` | Register new user | No |
| POST | `/login` | User login (returns JWT) | No |
| POST | `/refresh` | Refresh access token | Yes (Refresh) |
| POST | `/logout` | Logout user | Yes |
| GET | `/me` | Get current user profile | Yes |
| PATCH | `/me` | Update user profile | Yes |
| POST | `/verify-email` | Verify email address | No |
| POST | `/forgot-password` | Request password reset | No |
| POST | `/reset-password` | Reset password with token | No |
| POST | `/change-password` | Change password (authenticated) | Yes |

#### Request/Response Examples

**POST /api/v1/auth/register**
```json
// Request
{
  "email": "user@example.com",
  "username": "johndoe",
  "password": "SecurePass123!",
  "full_name": "John Doe"
}

// Response (201 Created)
{
  "code": "SUCCESS",
  "message": "User registered successfully. Please verify your email.",
  "data": {
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "user@example.com",
    "username": "johndoe"
  }
}
```

**POST /api/v1/auth/login**
```json
// Request
{
  "email": "user@example.com",
  "password": "SecurePass123!"
}

// Response (200 OK)
{
  "code": "SUCCESS",
  "message": "Login successful",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "bearer",
    "expires_in": 900,
    "user": {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "email": "user@example.com",
      "username": "johndoe",
      "role": "USER"
    }
  }
}
```

### WhatsApp Connection Endpoints
**Base Path:** `/api/v1/whatsapp`

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/status` | Get connection status | Yes |
| POST | `/login/qr` | Generate QR code for login | Yes |
| POST | `/login/code` | Login with pairing code | Yes |
| POST | `/logout` | Disconnect WhatsApp | Yes |
| POST | `/reconnect` | Reconnect to WhatsApp | Yes |
| GET | `/devices` | List connected devices | Yes |

**POST /api/v1/whatsapp/login/qr**
```json
// Response (200 OK)
{
  "code": "SUCCESS",
  "message": "QR code generated",
  "data": {
    "qr_link": "http://localhost:3000/statics/images/qrcode/scan-qr-uuid.png",
    "qr_duration": 30,
    "expires_at": "2024-01-15T10:35:00Z"
  }
}
```

### Chat Endpoints
**Base Path:** `/api/v1/chats`

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/` | List all chats | Yes |
| GET | `/{chat_jid}` | Get specific chat details | Yes |
| POST | `/{chat_jid}/pin` | Pin/unpin chat | Yes |
| POST | `/{chat_jid}/archive` | Archive/unarchive chat | Yes |
| POST | `/{chat_jid}/mute` | Mute/unmute chat | Yes |
| GET | `/{chat_jid}/messages` | Get messages from chat | Yes |
| POST | `/{chat_jid}/messages` | Send message to chat | Yes |
| DELETE | `/{chat_jid}/messages/{msg_id}` | Delete message | Yes |
| POST | `/sync` | Sync chats from WhatsApp | Yes |

**GET /api/v1/chats?limit=25&offset=0&search=john**
```json
// Response (200 OK)
{
  "code": "SUCCESS",
  "message": "Chats retrieved successfully",
  "data": [
    {
      "chat_jid": "6289685028129@s.whatsapp.net",
      "name": "John Doe",
      "chat_type": "individual",
      "last_message": {
        "content": "Hello!",
        "timestamp": "2024-01-15T10:30:00Z",
        "is_from_me": false
      },
      "unread_count": 3,
      "is_pinned": true,
      "is_archived": false
    }
  ],
  "pagination": {
    "limit": 25,
    "offset": 0,
    "total": 150,
    "has_more": true
  }
}
```

### Message Endpoints
**Base Path:** `/api/v1/messages`

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/send` | Send text message | Yes |
| POST | `/send/bulk` | Send bulk messages | Yes |
| POST | `/send/media` | Send media message | Yes |
| GET | `/search` | Search messages | Yes |
| GET | `/{message_id}` | Get message details | Yes |
| DELETE | `/{message_id}` | Delete message | Yes |
| POST | `/{message_id}/react` | React to message | Yes |
| POST | `/{message_id}/star` | Star message | Yes |

### Schedule Endpoints
**Base Path:** `/api/v1/schedules`

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/` | List all scheduled messages | Yes |
| POST | `/` | Create scheduled message | Yes |
| GET | `/{schedule_id}` | Get schedule details | Yes |
| PATCH | `/{schedule_id}` | Update schedule | Yes |
| DELETE | `/{schedule_id}` | Cancel schedule | Yes |
| POST | `/{schedule_id}/pause` | Pause schedule | Yes |
| POST | `/{schedule_id}/resume` | Resume schedule | Yes |

**POST /api/v1/schedules**
```json
// Request
{
  "message_template": "Hello {{name}}, this is a scheduled message!",
  "recipients": [
    {"phone": "6289685028129@s.whatsapp.net", "name": "John"},
    {"phone": "6289685028130@s.whatsapp.net", "name": "Jane"}
  ],
  "schedule_type": "once",
  "scheduled_at": "2024-01-16T09:00:00Z",
  "timezone": "America/New_York"
}

// Response (201 Created)
{
  "code": "SUCCESS",
  "message": "Message scheduled successfully",
  "data": {
    "schedule_id": "650e8400-e29b-41d4-a716-446655440000",
    "total_recipients": 2,
    "scheduled_at": "2024-01-16T09:00:00Z",
    "status": "pending"
  }
}
```

### Template Endpoints
**Base Path:** `/api/v1/templates`

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/` | List message templates | Yes |
| POST | `/` | Create template | Yes |
| GET | `/{template_id}` | Get template | Yes |
| PATCH | `/{template_id}` | Update template | Yes |
| DELETE | `/{template_id}` | Delete template | Yes |

### Contact Endpoints
**Base Path:** `/api/v1/contacts`

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/` | List contacts | Yes |
| POST | `/import` | Import contacts (CSV) | Yes |
| GET | `/groups` | List contact groups | Yes |
| POST | `/groups` | Create contact group | Yes |
| GET | `/groups/{group_id}` | Get group details | Yes |
| PATCH | `/groups/{group_id}` | Update group | Yes |
| DELETE | `/groups/{group_id}` | Delete group | Yes |

### Analytics Endpoints
**Base Path:** `/api/v1/analytics`

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/dashboard` | Get dashboard metrics | Yes |
| GET | `/messages` | Message statistics | Yes |
| GET | `/contacts` | Contact engagement | Yes |
| GET | `/export` | Export analytics data | Yes |

### WebSocket Endpoints
**Base Path:** `/ws`

| Endpoint | Description | Auth Required |
|----------|-------------|---------------|
| `/ws/chats` | Real-time chat updates | Yes |
| `/ws/messages` | Real-time message updates | Yes |
| `/ws/connection` | Connection status updates | Yes |

**WebSocket Message Format**
```json
// Client → Server (Subscribe)
{
  "action": "subscribe",
  "channel": "chats",
  "token": "jwt_token_here"
}

// Server → Client (Update)
{
  "event": "new_message",
  "channel": "messages",
  "data": {
    "chat_jid": "6289685028129@s.whatsapp.net",
    "message": {
      "id": "3EB0B430B6F8F1D0E053AC120E0A9E5C",
      "content": "Hello!",
      "timestamp": "2024-01-15T10:30:00Z"
    }
  }
}
```

---

## Project Structure

```
painel-wpp/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                      # FastAPI application entry point
│   │   ├── config.py                    # Configuration management
│   │   ├── dependencies.py              # Dependency injection
│   │   │
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── v1/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── auth.py              # Authentication endpoints
│   │   │   │   ├── whatsapp.py          # WhatsApp connection endpoints
│   │   │   │   ├── chats.py             # Chat management endpoints
│   │   │   │   ├── messages.py          # Message endpoints
│   │   │   │   ├── schedules.py         # Scheduling endpoints
│   │   │   │   ├── templates.py         # Template endpoints
│   │   │   │   ├── contacts.py          # Contact endpoints
│   │   │   │   └── analytics.py         # Analytics endpoints
│   │   │   └── websocket.py             # WebSocket handlers
│   │   │
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── base.py                  # Base SQLAlchemy model
│   │   │   ├── user.py                  # User model
│   │   │   ├── whatsapp.py              # WhatsApp connection model
│   │   │   ├── schedule.py              # Scheduled message model
│   │   │   ├── template.py              # Template model
│   │   │   └── contact_group.py         # Contact group model
│   │   │
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── user.py                  # User Pydantic schemas
│   │   │   ├── auth.py                  # Auth request/response schemas
│   │   │   ├── whatsapp.py              # WhatsApp schemas
│   │   │   ├── chat.py                  # Chat schemas
│   │   │   ├── message.py               # Message schemas
│   │   │   ├── schedule.py              # Schedule schemas
│   │   │   ├── template.py              # Template schemas
│   │   │   └── common.py                # Common/shared schemas
│   │   │
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── auth_service.py          # Authentication logic
│   │   │   ├── whatsapp_client.py       # WhatsApp API client wrapper
│   │   │   ├── chat_service.py          # Chat business logic
│   │   │   ├── message_service.py       # Message business logic
│   │   │   ├── schedule_service.py      # Scheduling logic
│   │   │   ├── template_service.py      # Template management
│   │   │   └── analytics_service.py     # Analytics computation
│   │   │
│   │   ├── database/
│   │   │   ├── __init__.py
│   │   │   ├── postgres.py              # PostgreSQL connection & session
│   │   │   └── mongodb.py               # MongoDB connection
│   │   │
│   │   ├── celery_app/
│   │   │   ├── __init__.py
│   │   │   ├── celery.py                # Celery configuration
│   │   │   ├── tasks/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── message_tasks.py     # Message sending tasks
│   │   │   │   ├── schedule_tasks.py    # Schedule execution tasks
│   │   │   │   ├── sync_tasks.py        # WhatsApp sync tasks
│   │   │   │   └── analytics_tasks.py   # Analytics computation tasks
│   │   │   └── beat_schedule.py         # Celery Beat schedule config
│   │   │
│   │   ├── middleware/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py                  # JWT authentication middleware
│   │   │   ├── rate_limit.py            # Rate limiting middleware
│   │   │   ├── logging.py               # Request/response logging
│   │   │   └── error_handler.py         # Global error handling
│   │   │
│   │   ├── utils/
│   │   │   ├── __init__.py
│   │   │   ├── security.py              # Password hashing, JWT utils
│   │   │   ├── validators.py            # Custom validators
│   │   │   ├── helpers.py               # Helper functions
│   │   │   └── exceptions.py            # Custom exceptions
│   │   │
│   │   └── alembic/
│   │       ├── versions/                # Migration files
│   │       ├── env.py                   # Alembic environment
│   │       └── script.py.mako           # Migration template
│   │
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py                  # Pytest fixtures
│   │   ├── test_auth.py
│   │   ├── test_chats.py
│   │   ├── test_messages.py
│   │   └── test_schedules.py
│   │
│   ├── requirements.txt                 # Python dependencies
│   ├── pyproject.toml                   # Ruff & tool configuration
│   ├── alembic.ini                      # Alembic configuration
│   ├── Dockerfile
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx               # Root layout
│   │   │   ├── page.tsx                 # Home page
│   │   │   ├── globals.css              # Global styles
│   │   │   │
│   │   │   ├── (auth)/
│   │   │   │   ├── login/
│   │   │   │   │   └── page.tsx
│   │   │   │   └── register/
│   │   │   │       └── page.tsx
│   │   │   │
│   │   │   ├── dashboard/
│   │   │   │   ├── layout.tsx           # Dashboard layout
│   │   │   │   ├── page.tsx             # Dashboard home
│   │   │   │   │
│   │   │   │   ├── chats/
│   │   │   │   │   ├── page.tsx         # Chat list
│   │   │   │   │   └── [chatId]/
│   │   │   │   │       └── page.tsx     # Chat details
│   │   │   │   │
│   │   │   │   ├── messages/
│   │   │   │   │   └── page.tsx
│   │   │   │   │
│   │   │   │   ├── schedule/
│   │   │   │   │   ├── page.tsx         # Schedule list
│   │   │   │   │   ├── create/
│   │   │   │   │   │   └── page.tsx     # Create schedule
│   │   │   │   │   └── [scheduleId]/
│   │   │   │   │       └── page.tsx     # Edit schedule
│   │   │   │   │
│   │   │   │   ├── templates/
│   │   │   │   │   └── page.tsx
│   │   │   │   │
│   │   │   │   └── analytics/
│   │   │   │       └── page.tsx
│   │   │   │
│   │   │   └── whatsapp/
│   │   │       └── connect/
│   │   │           └── page.tsx         # QR code page
│   │   │
│   │   ├── components/
│   │   │   ├── auth/
│   │   │   │   ├── LoginForm.tsx
│   │   │   │   └── RegisterForm.tsx
│   │   │   │
│   │   │   ├── chat/
│   │   │   │   ├── ChatList.tsx
│   │   │   │   ├── ChatItem.tsx
│   │   │   │   └── ChatDetails.tsx
│   │   │   │
│   │   │   ├── message/
│   │   │   │   ├── MessageList.tsx
│   │   │   │   ├── MessageItem.tsx
│   │   │   │   └── MessageInput.tsx
│   │   │   │
│   │   │   ├── schedule/
│   │   │   │   ├── ScheduleForm.tsx
│   │   │   │   ├── ScheduleList.tsx
│   │   │   │   └── ScheduleItem.tsx
│   │   │   │
│   │   │   ├── whatsapp/
│   │   │   │   ├── QRCodeDisplay.tsx
│   │   │   │   ├── ConnectionStatus.tsx
│   │   │   │   └── PairingCodeInput.tsx
│   │   │   │
│   │   │   └── common/
│   │   │       ├── Button.tsx
│   │   │       ├── Input.tsx
│   │   │       ├── Modal.tsx
│   │   │       └── Navbar.tsx
│   │   │
│   │   ├── lib/
│   │   │   ├── api.ts                   # API client (axios)
│   │   │   ├── websocket.ts             # WebSocket client
│   │   │   ├── auth.ts                  # Auth utilities
│   │   │   └── utils.ts                 # Utility functions
│   │   │
│   │   ├── hooks/
│   │   │   ├── useAuth.ts
│   │   │   ├── useChats.ts
│   │   │   ├── useMessages.ts
│   │   │   ├── useWebSocket.ts
│   │   │   └── useSchedules.ts
│   │   │
│   │   ├── store/
│   │   │   ├── authStore.ts             # Zustand auth store
│   │   │   ├── chatStore.ts
│   │   │   └── messageStore.ts
│   │   │
│   │   └── types/
│   │       ├── auth.ts
│   │       ├── chat.ts
│   │       ├── message.ts
│   │       └── schedule.ts
│   │
│   ├── public/
│   │   ├── images/
│   │   └── icons/
│   │
│   ├── package.json
│   ├── tsconfig.json
│   ├── next.config.js
│   ├── tailwind.config.ts
│   ├── postcss.config.js
│   ├── Dockerfile
│   └── .env.example
│
├── docker-compose.yml
├── .gitignore
├── README.md
├── ARCHITECTURE.md                      # This file
└── TODO.md                              # Task breakdown
```

---

## Technology Stack

### Backend Technologies

#### Core Framework
- **FastAPI** (0.104+)
  - High-performance async API framework
  - Automatic OpenAPI documentation
  - Built-in data validation with Pydantic
  - WebSocket support
  - Dependency injection

#### Database & ORM
- **PostgreSQL** (15+)
  - Primary relational database
  - JSONB support for flexible data
  - Row-level security
  - Full-text search

- **SQLAlchemy** (2.0+)
  - Async ORM
  - Type-safe queries
  - Relationship management

- **Alembic**
  - Database migration tool
  - Version control for schema

- **MongoDB** (7+)
  - Document storage for messages
  - High-throughput writes
  - Flexible schema

- **Motor**
  - Async MongoDB driver
  - Integrates with asyncio

#### Task Queue
- **Celery** (5.3+)
  - Distributed task queue
  - Async task execution
  - Retry mechanisms

- **Celery Beat**
  - Periodic task scheduler
  - Cron-like scheduling

- **RabbitMQ** (3.12+)
  - Message broker
  - Task routing
  - High reliability

#### Authentication & Security
- **python-jose**
  - JWT token creation/validation
  - RS256 algorithm support

- **passlib**
  - Password hashing (bcrypt)
  - Secure password verification

- **python-multipart**
  - File upload handling

#### HTTP Client
- **httpx**
  - Async HTTP client
  - HTTP/2 support
  - Connection pooling

#### Utilities
- **Pydantic** (2.0+)
  - Data validation
  - Settings management
  - Serialization

- **Ruff**
  - Fast Python linter
  - Code formatting
  - Import sorting

### Frontend Technologies

#### Core Framework
- **Next.js** (14+)
  - React framework
  - App Router
  - Server-side rendering
  - API routes
  - Image optimization

#### Language
- **TypeScript** (5.0+)
  - Type safety
  - Better IDE support
  - Compile-time error checking

#### Styling
- **Tailwind CSS** (3.4+)
  - Utility-first CSS
  - Responsive design
  - Custom themes

- **shadcn/ui**
  - Accessible components
  - Customizable
  - Built on Radix UI

#### State Management
- **TanStack Query** (React Query)
  - Server state management
  - Caching
  - Automatic refetching
  - Optimistic updates

- **Zustand**
  - Client state management
  - Simple API
  - TypeScript support

#### Real-time Communication
- **Socket.io-client**
  - WebSocket client
  - Auto-reconnection
  - Event-based messaging

#### HTTP Client
- **Axios**
  - HTTP client
  - Interceptors
  - Request/response transformation

#### Forms
- **React Hook Form**
  - Form state management
  - Validation
  - Performance optimization

- **Zod**
  - Schema validation
  - TypeScript-first
  - Runtime type checking

#### UI Components
- **Radix UI**
  - Unstyled, accessible components
  - Keyboard navigation
  - Screen reader support

- **Lucide React**
  - Icon library
  - Consistent design

### Infrastructure

#### Containerization
- **Docker** (24+)
  - Container runtime
  - Image building
  - Multi-stage builds

- **Docker Compose**
  - Multi-container orchestration
  - Service dependencies
  - Environment management

#### Caching (Optional)
- **Redis** (7+)
  - In-memory cache
  - Session storage
  - Rate limiting

#### Monitoring (Optional)
- **Prometheus**
  - Metrics collection
  - Time-series database

- **Grafana**
  - Metrics visualization
  - Alerting

---

## Data Flow Examples

### 1. QR Code Login Flow

```
User Action: Click "Connect WhatsApp"
    ↓
Frontend: Navigate to /whatsapp/connect
    ↓
Frontend: POST /api/v1/whatsapp/login/qr
    ↓
Backend: Validate user authentication
    ↓
Backend: Call WhatsApp API GET /app/login
    ↓
WhatsApp API: Generate QR code & return URL
    ↓
Backend: Store connection record in PostgreSQL
    - user_id
    - status: "connecting"
    - qr_code_url
    - expires_at
    ↓
Backend: Return QR data to frontend
    ↓
Frontend: Display QR code image
    ↓
Backend: Open WebSocket connection
    ↓
Backend: Poll WhatsApp API for connection status (every 2s)
    ↓
[User scans QR with phone]
    ↓
WhatsApp API: Confirms connection
    ↓
Backend: Update connection status to "connected"
Backend: Store session data
    ↓
Backend: Send WebSocket message to frontend
    {
      "event": "connection_status",
      "data": { "status": "connected" }
    }
    ↓
Frontend: Receive WebSocket update
Frontend: Redirect to /dashboard
    ↓
Backend: Trigger Celery task to sync chats
```

### 2. Send Message Flow

```
User Action: Type message & click Send
    ↓
Frontend: POST /api/v1/chats/{chat_jid}/messages
    {
      "content": "Hello!",
      "message_type": "text"
    }
    ↓
Backend: Validate user has active WhatsApp connection
    ↓
Backend: Call WhatsApp API POST /send/message
    {
      "phone": "6289685028129@s.whatsapp.net",
      "message": "Hello!"
    }
    ↓
WhatsApp API: Send message via WhatsApp
WhatsApp API: Return message_id
    ↓
Backend: Store message in MongoDB
    {
      "user_id": "user_uuid",
      "chat_jid": "6289685028129@s.whatsapp.net",
      "message_id": "3EB0B430...",
      "content": "Hello!",
      "is_from_me": true,
      "timestamp": "2024-01-15T10:30:00Z",
      "status": "sent"
    }
    ↓
Backend: Update chat last_message in MongoDB
    ↓
Backend: Send WebSocket message to all user's connections
    {
      "event": "new_message",
      "channel": "messages",
      "data": { message object }
    }
    ↓
Frontend: Receive WebSocket update
Frontend: Append message to chat UI
    ↓
Backend: Trigger analytics update (async)
```

### 3. Schedule Message Flow

```
User Action: Fill schedule form & submit
    ↓
Frontend: POST /api/v1/schedules
    {
      "message_template": "Hello {{name}}!",
      "recipients": [
        {"phone": "xxx", "name": "John"}
      ],
      "schedule_type": "once",
      "scheduled_at": "2024-01-16T09:00:00Z"
    }
    ↓
Backend: Validate schedule data
Backend: Check user has active connection
    ↓
Backend: Store schedule in PostgreSQL
    {
      "id": "schedule_uuid",
      "user_id": "user_uuid",
      "status": "pending",
      ...
    }
    ↓
Backend: Calculate personalized messages
    [
      {"phone": "xxx", "message": "Hello John!"}
    ]
    ↓
Backend: Queue Celery task with ETA
    send_scheduled_message.apply_async(
      args=[schedule_id],
      eta=scheduled_at
    )
    ↓
Backend: Return success to frontend
    ↓
Frontend: Show success message
Frontend: Redirect to schedules list
    ↓
[Wait until scheduled time]
    ↓
Celery Beat: Detects task ready to execute
    ↓
Celery Worker: Pick up task from RabbitMQ queue
    ↓
Worker: Load schedule from PostgreSQL
Worker: Update status to "processing"
    ↓
Worker: For each recipient:
    - Call WhatsApp API to send message
    - Store sent message in MongoDB
    - Update sent_count
    - Wait 2 seconds (rate limiting)
    ↓
Worker: Update schedule status
    - If all sent: status = "sent"
    - If partial: status = "partially_sent"
    - If failed: status = "failed"
    ↓
Worker: Send WebSocket notification
    {
      "event": "schedule_completed",
      "data": { schedule_id, status, sent_count }
    }
    ↓
Frontend: Receive notification
Frontend: Update UI with status
```

### 4. Real-time Chat Sync Flow

```
Backend: Celery Beat scheduled task (every 5 minutes)
    ↓
Celery Worker: Execute sync_chats_task(user_id)
    ↓
Worker: Load user's WhatsApp connection
    ↓
Worker: Call WhatsApp API GET /chats
    ↓
WhatsApp API: Return list of chats
    ↓
Worker: For each chat:
    - Check if exists in MongoDB
    - If new: Insert chat document
    - If exists: Update last_message_time, unread_count
    ↓
Worker: Call WhatsApp API GET /chat/{jid}/messages
    for chats with new messages
    ↓
WhatsApp API: Return messages since last sync
    ↓
Worker: Insert new messages into MongoDB
    ↓
Worker: Send WebSocket updates to frontend
    {
      "event": "chats_synced",
      "data": { new_messages_count }
    }
    ↓
Frontend: Receive update
Frontend: Refresh chat list if user is viewing
```

### 5. User Registration & Email Verification Flow

```
User: Fill registration form
    ↓
Frontend: POST /api/v1/auth/register
    {
      "email": "user@example.com",
      "username": "johndoe",
      "password": "SecurePass123!",
      "full_name": "John Doe"
    }
    ↓
Backend: Validate input (Pydantic)
Backend: Check email/username not already registered
    ↓
Backend: Hash password with bcrypt
    ↓
Backend: Insert user into PostgreSQL
    {
      "id": "user_uuid",
      "email": "user@example.com",
      "password_hash": "hashed_password",
      "is_verified": false,
      ...
    }
    ↓
Backend: Generate verification token (JWT)
    {
      "user_id": "user_uuid",
      "email": "user@example.com",
      "exp": now + 24 hours
    }
    ↓
Backend: Queue Celery task to send email
    send_verification_email.delay(
      user_id, email, token
    )
    ↓
Backend: Return success to frontend
    ↓
Frontend: Show "Check your email" message
    ↓
Celery Worker: Execute email task
Worker: Send email with verification link
    https://yourdomain.com/verify-email?token=xxx
    ↓
[User clicks link in email]
    ↓
Frontend: Extract token from URL
Frontend: POST /api/v1/auth/verify-email
    { "token": "xxx" }
    ↓
Backend: Verify JWT token
Backend: Extract user_id from token
    ↓
Backend: Update user in PostgreSQL
    SET is_verified = true, email_verified_at = now()
    ↓
Backend: Return success
    ↓
Frontend: Show success message
Frontend: Redirect to login
```

---

## Monitoring & Logging

### Logging Strategy

#### Log Levels
```python
DEBUG:   Development debugging (disabled in production)
INFO:    General informational messages
WARNING: Something unexpected but not critical
ERROR:   Error occurred but application continues
CRITICAL: Critical error, application may stop
```

#### Log Format (JSON)
```json
{
  "timestamp": "2024-01-15T10:30:00.123Z",
  "level": "INFO",
  "service": "api",
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "user_uuid",
  "endpoint": "POST /api/v1/messages/send",
  "method": "POST",
  "status_code": 200,
  "duration_ms": 145,
  "message": "Message sent successfully",
  "metadata": {
    "chat_jid": "6289685028129@s.whatsapp.net",
    "message_id": "3EB0B430..."
  }
}
```

#### What to Log

**Always Log:**
- All API requests/responses (sanitized)
- Authentication attempts (success/failure)
- Database operations (queries, errors)
- External API calls (WhatsApp API)
- Celery task execution (start, end, errors)
- Security events (unauthorized access, rate limits)

**Never Log:**
- Passwords or password hashes
- JWT tokens (except last 4 chars for debugging)
- Full phone numbers (mask middle digits)
- Personal information (PII) in plain text

### Metrics to Track

#### Application Metrics
```yaml
API Performance:
  - Request latency (p50, p95, p99)
  - Requests per second
  - Error rate by endpoint
  - Response size

Database:
  - Query execution time
  - Connection pool utilization
  - Slow queries (>100ms)
  - Database size growth

Celery:
  - Task execution time
  - Task success/failure rate
  - Queue length
  - Worker utilization

WhatsApp API:
  - Request success rate
  - Average response time
  - Rate limit hits
  - Connection uptime
```

#### Business Metrics
```yaml
User Activity:
  - Active users (DAU, MAU)
  - New registrations per day
  - WhatsApp connections (active/total)
  - User retention rate

Messaging:
  - Messages sent per day
  - Messages received per day
  - Media messages vs text
  - Scheduled messages executed

Engagement:
  - Average messages per user
  - Most active chats
  - Peak usage hours
  - Feature adoption rates
```

### Error Tracking

#### Integration with Sentry
```python
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.celery import CeleryIntegration

sentry_sdk.init(
    dsn="your_sentry_dsn",
    integrations=[
        FastApiIntegration(),
        CeleryIntegration()
    ],
    traces_sample_rate=0.1,  # 10% of transactions
    environment="production"
)
```

#### Custom Error Contexts
```python
# Attach user context
sentry_sdk.set_user({
    "id": user.id,
    "email": user.email,
    "username": user.username
})

# Attach custom context
sentry_sdk.set_context("whatsapp", {
    "connection_status": connection.status,
    "phone_number": masked_phone
})

# Breadcrumbs for debugging
sentry_sdk.add_breadcrumb(
    category="whatsapp",
    message="Attempting to send message",
    level="info"
)
```

### Health Checks

#### Endpoint: GET /health
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "services": {
    "database": {
      "postgres": "healthy",
      "mongodb": "healthy"
    },
    "queue": {
      "rabbitmq": "healthy"
    },
    "cache": {
      "redis": "healthy"
    },
    "external": {
      "whatsapp_api": "healthy"
    }
  },
  "version": "1.0.0"
}
```

### Monitoring Tools (Recommended)

#### Prometheus + Grafana
- Metrics collection and visualization
- Custom dashboards
- Alerting rules

#### ELK Stack (Elasticsearch, Logstash, Kibana)
- Centralized logging
- Log search and analysis
- Real-time monitoring

#### APM (Application Performance Monitoring)
- New Relic / DataDog / Elastic APM
- Transaction tracing
- Performance bottleneck detection

---

## Deployment Considerations

### Environment Variables

```bash
# Application
APP_NAME=whatsapp-panel
APP_ENV=production
DEBUG=false
SECRET_KEY=your_secret_key_here

# Database
DATABASE_URL=postgresql://user:pass@postgres:5432/whatsapp_db
MONGODB_URL=mongodb://mongo:27017/whatsapp_db

# RabbitMQ
RABBITMQ_URL=amqp://user:pass@rabbitmq:5672/

# Redis (optional)
REDIS_URL=redis://redis:6379/0

# WhatsApp API
WHATSAPP_API_URL=http://whatsapp-api:3000
WHATSAPP_API_USERNAME=admin
WHATSAPP_API_PASSWORD=secure_password

# JWT
JWT_SECRET_KEY=your_jwt_secret_key
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=15
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# Email (for verification)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=noreply@yourdomain.com
SMTP_PASSWORD=email_password
SMTP_FROM=noreply@yourdomain.com

# Frontend
NEXT_PUBLIC_API_URL=https://api.yourdomain.com
NEXT_PUBLIC_WS_URL=wss://api.yourdomain.com/ws

# Monitoring
SENTRY_DSN=your_sentry_dsn
```

### Docker Compose Production Setup

```yaml
version: '3.8'

services:
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:
      - backend
      - frontend

  backend:
    build: ./backend
    command: gunicorn app.main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker
    environment:
      - APP_ENV=production
    depends_on:
      - postgres
      - mongodb
      - rabbitmq

  celery_worker:
    build: ./backend
    command: celery -A app.celery_app.celery worker --loglevel=info
    depends_on:
      - rabbitmq
      - postgres
      - mongodb

  celery_beat:
    build: ./backend
    command: celery -A app.celery_app.celery beat --loglevel=info
    depends_on:
      - rabbitmq
      - postgres

  postgres:
    image: postgres:15-alpine
    volumes:
      - postgres_data:/var/lib/postgresql/data
    environment:
      - POSTGRES_PASSWORD=secure_password

  mongodb:
    image: mongo:7
    volumes:
      - mongo_data:/data/db

  rabbitmq:
    image: rabbitmq:3.12-management-alpine
    volumes:
      - rabbitmq_data:/var/lib/rabbitmq

volumes:
  postgres_data:
  mongo_data:
  rabbitmq_data:
```

### Scaling Considerations

```yaml
Horizontal Scaling:
  - Backend: Run multiple instances behind load balancer
  - Celery Workers: Add more workers as needed
  - Database: Read replicas for PostgreSQL & MongoDB

Vertical Scaling:
  - Increase resources for database servers
  - More memory for Redis cache
  - Faster disks for database storage

Load Balancing:
  - Nginx/HAProxy for backend instances
  - Sticky sessions for WebSocket connections
  - Round-robin for stateless API requests
```

---

## Security Checklist

- [ ] All passwords hashed with bcrypt (cost factor ≥ 12)
- [ ] JWT tokens signed with strong secret (256+ bits)
- [ ] HTTPS enforced in production
- [ ] CORS properly configured
- [ ] Rate limiting on all endpoints
- [ ] Input validation with Pydantic
- [ ] SQL injection prevention (parameterized queries)
- [ ] XSS protection (Content Security Policy)
- [ ] CSRF tokens for state-changing operations
- [ ] Sensitive data encrypted at rest
- [ ] Environment variables for secrets
- [ ] Database backups automated
- [ ] Error messages don't leak sensitive info
- [ ] Logging doesn't include passwords/tokens
- [ ] API authentication required for all protected routes
- [ ] Row-level security in PostgreSQL
- [ ] MongoDB authentication enabled
- [ ] RabbitMQ authentication enabled
- [ ] Regular security updates applied
- [ ] Dependency vulnerability scanning (Snyk/Dependabot)
- [ ] API documentation requires authentication

---

## API Rate Limiting Rules

| Endpoint Category | Limit | Window |
|------------------|-------|--------|
| Authentication | 5 req | 5 min |
| Registration | 3 req | 1 hour |
| Read Operations | 100 req | 1 min |
| Write Operations | 30 req | 1 min |
| Bulk Operations | 10 req | 1 min |
| WhatsApp Send | 20 req | 1 min |
| Media Upload | 10 req | 1 min |

---

## Conclusion

This architecture provides a **solid foundation** for building a scalable, secure, and maintainable WhatsApp management platform. The separation of concerns, use of industry-standard tools, and comprehensive security measures ensure the system can grow with your needs.

For implementation details and task breakdown, see [TODO.md](./TODO.md).
