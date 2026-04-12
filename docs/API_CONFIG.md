# Frontend API Configuration Guide

## Auto-Configuration (Recommended)

The frontend automatically detects the API endpoint based on your environment:

### Development
- When running on `localhost` or `127.0.0.1`
- Falls back to `http://localhost:5000`

### Production
- When running on any other hostname
- Uses the same protocol and host: `https://example.com` (for HTTPS)

## Manual Configuration

You can override the API URL in three ways:

### Option 1: Inject via HTML (Recommended for Production)

Add this before the module script in your HTML file:

```html
<script>
    window.API_URL = "https://api.example.com";
</script>
<script type="module" src="js/editorEvents.js"></script>
```

### Option 2: Environment Variable (with Build Tool)

If you're using a build tool (Vite, Webpack, etc.), set environment variables:

```bash
# .env.production
VITE_API_URL=https://api.example.com
```

Then update `apiConfig.js` to check:
```javascript
const url = import.meta.env.VITE_API_URL || getApiBaseUrl();
```

### Option 3: Runtime Configuration

Use the exported functions from `apiConfig.js`:

```javascript
import { setApiBaseUrl } from './js/apiConfig.js';

// Set custom API URL
setApiBaseUrl('https://api.example.com');

// Later, clear it to reset to defaults
// import { clearApiBaseUrl } from './js/apiConfig.js';
// clearApiBaseUrl();
```

## JWT Authentication

All authenticated API calls automatically include:

```
Authorization: Bearer <jwt_token>
```

The token is:
- Stored in `localStorage` as `ppt_auth_token`
- Set during login/register
- Sent with all authenticated endpoints
- Managed by the auth module

### Token Management

```javascript
import { setToken, getToken, clearToken } from './js/api.js';

// Set token after login
setToken(jwtToken);

// Retrieve current token
const token = getToken();

// Clear token on logout
clearToken();
```

## Deployment Checklist

- [ ] Set API URL before deploying (Option 1 recommended)
- [ ] Test CORS if API is on different domain
- [ ] Verify JWT token is being sent correctly
- [ ] Enable HTTPS in production
- [ ] Configure CORS headers on backend:
  ```
  Access-Control-Allow-Origin: https://frontend.example.com
  Access-Control-Allow-Credentials: true
  Access-Control-Allow-Headers: Authorization, Content-Type
  ```

## Debugging

Monitor the browser console for API configuration logs:

```javascript
// You'll see messages like:
// "[API Config] Using injected API_URL: https://api.example.com"
// "[API] saveTemplate: {...}"
// "[API] Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."
```
