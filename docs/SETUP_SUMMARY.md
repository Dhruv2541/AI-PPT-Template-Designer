# Frontend API Configuration Update - Summary

## ✅ Changes Completed

### 1. Created `js/apiConfig.js`
New configuration module that handles:
- **Environment Detection**: Automatically detects production vs. development
- **Multiple Configuration Sources** (in priority order):
  1. `window.API_URL` (globally injected in HTML)
  2. `localStorage.API_BASE_URL` (persistent user setting)
  3. Production detection (uses same host if not localhost)
  4. Fallback to `http://localhost:5000` (development default)

**Key Functions:**
- `getApiBaseUrl()` - Get current API URL
- `setApiBaseUrl(url)` - Override API URL
- `clearApiBaseUrl()` - Reset to defaults

### 2. Updated `js/api.js`
- Replaced hardcoded `'http://localhost:5000'` with dynamic `getApiBaseUrl()`
- JWT token handling already in place:
  - Tokens stored in `localStorage` as `ppt_auth_token`
  - All authenticated requests include `Authorization: Bearer <token>` header
  - Token management functions: `setToken()`, `getToken()`, `clearToken()`

### 3. Updated `index.html`
- Added configuration script block before module loading
- Allows injecting `window.API_URL` for production deployments

### 4. Documentation Files Created

**`API_CONFIG.md`** - Comprehensive guide with:
- Auto-configuration behavior
- Manual configuration options (3 methods)
- JWT authentication details
- Deployment checklist
- Debugging tips

**`HTML_CONFIG_EXAMPLE.html`** - Example HTML configurations:
- Same-host deployment (recommended)
- Different host deployment
- Local development setup

## 🚀 Usage

### Development (No Changes Needed)
```javascript
// Automatically uses http://localhost:5000
```

### Production (Choose One)

**Option A: Same Host (Recommended)**
```html
<script>
    window.API_URL = window.location.protocol + '//' + window.location.host;
</script>
<script type="module" src="js/editorEvents.js"></script>
```

**Option B: Different Host**
```html
<script>
    window.API_URL = 'https://api.yourdomain.com';
</script>
<script type="module" src="js/editorEvents.js"></script>
```

**Option C: Runtime Configuration**
```javascript
import { setApiBaseUrl } from './js/apiConfig.js';
setApiBaseUrl('https://api.yourdomain.com');
```

## 🔐 JWT Authentication

All authenticated API endpoints automatically include:
```
Authorization: Bearer <jwt_token>
```

Token is:
- Stored in browser `localStorage`
- Sent with every authenticated request
- Set during login/register
- Cleared on logout

## ✨ Features

✅ Environment-aware configuration
✅ No hardcoded URLs in production
✅ JWT token automatically sent in Authorization header
✅ Proper Bearer token format
✅ localStorage fallback for persistence
✅ Easy to test different API endpoints
✅ Production-ready deployment strategy
✅ Backward compatible (existing code unchanged)

## 📋 All API Calls Using JWT

The following endpoints automatically include JWT auth header:
- `POST /save-template`
- `GET /templates`
- `GET /template/<id>`
- `POST /generate-template`
- `POST /generate-image`
- `POST /export-ppt`
- `POST /ai-edit`
- `GET /templates/library`
- `POST /templates/library/<id>/generate`

Note: Login/Register do NOT include token (they return it)
