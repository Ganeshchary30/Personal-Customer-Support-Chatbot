# API Authentication Guide

## Overview

This guide covers all authentication mechanisms supported by our platform API. All API requests must be authenticated. Unauthenticated requests will return HTTP 401 Unauthorized.

## Authentication Methods

### 1. API Key Authentication

The simplest method for server-to-server integrations.

**How to Obtain:**
1. Log in to your dashboard.
2. Navigate to **Settings → API Keys**.
3. Click **Generate New Key**.
4. Copy and store the key securely — it is shown only once.

**Usage:**
Include the API key in the `Authorization` header:

```
Authorization: Bearer YOUR_API_KEY
```

**Example Request (curl):**
```bash
curl -X GET https://api.example.com/v1/users \
  -H "Authorization: Bearer sk_live_xxxxxxxxxxxx"
```

**Security Notes:**
- Never expose API keys in client-side code or public repositories.
- Rotate keys every 90 days as a best practice.
- Use separate keys for development and production environments.
- Revoke compromised keys immediately from the dashboard.

---

### 2. OAuth 2.0 (Authorization Code Flow)

Recommended for user-facing applications where end-users grant access.

**Step 1: Redirect to Authorization URL**
```
GET https://auth.example.com/oauth/authorize
  ?client_id=YOUR_CLIENT_ID
  &redirect_uri=https://yourapp.com/callback
  &response_type=code
  &scope=read:users write:data
  &state=RANDOM_STATE_STRING
```

**Step 2: Exchange Code for Token**
```bash
POST https://auth.example.com/oauth/token
Content-Type: application/x-www-form-urlencoded

grant_type=authorization_code
&code=AUTH_CODE_FROM_STEP_1
&redirect_uri=https://yourapp.com/callback
&client_id=YOUR_CLIENT_ID
&client_secret=YOUR_CLIENT_SECRET
```

**Step 3: Use the Access Token**
```
Authorization: Bearer ACCESS_TOKEN
```

**Token Expiry:**
- Access tokens expire after 1 hour.
- Use the refresh token to obtain new access tokens without re-authorization.

```bash
POST https://auth.example.com/oauth/token
grant_type=refresh_token
&refresh_token=YOUR_REFRESH_TOKEN
&client_id=YOUR_CLIENT_ID
&client_secret=YOUR_CLIENT_SECRET
```

---

### 3. JWT (JSON Web Token) Authentication

For stateless API authentication in microservices architectures.

**Token Structure:** Header.Payload.Signature

**Obtaining a JWT:**
```bash
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "your_password"
}
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJSUzI1NiJ9...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "refresh_token": "dGhpcyBpcyBhIHJlZnJlc2g..."
}
```

**Validation:** The platform validates JWTs using RS256 algorithm. Public keys available at:
```
GET https://api.example.com/.well-known/jwks.json
```

---

## Common API Authentication Errors

| Error Code | Meaning | Resolution |
|------------|---------|------------|
| 401 | Invalid or missing token | Check token format and expiry |
| 403 | Insufficient permissions | Verify token scopes/roles |
| 429 | Rate limit exceeded | Implement exponential backoff |

## Rate Limiting

- Default: 1000 requests per hour per API key.
- Enterprise: 10,000 requests per hour.
- Rate limit headers: `X-RateLimit-Remaining`, `X-RateLimit-Reset`

## SDK Support

Official SDKs available for: Python, Node.js, Java, Go, Ruby, PHP.
