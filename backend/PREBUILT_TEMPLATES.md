# Prebuilt Templates System

A system for managing and distributing pre-designed PowerPoint templates to users.

## Features

- 📦 **Pre-designed Templates**: Ready-to-use presentation templates
- 🔓 **Public Access**: No authentication required to browse and download templates
- 📊 **Template Metadata**: Name, description, preview images, and download links
- ☁️ **Supabase Storage**: Templates stored in cloud with public URLs
- 🗂️ **Database Backed**: All template metadata stored in PostgreSQL

## Database Schema

### `prebuilt_templates` Table

```sql
CREATE TABLE prebuilt_templates (
    id INTEGER PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    description TEXT NOT NULL,
    preview_image_url VARCHAR(512),
    ppt_file_url VARCHAR(512) NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

**Indexes:**
- `name` (unique) - Fast template lookups

## API Endpoints

### 1. List All Prebuilt Templates

**Endpoint:** `GET /prebuilt-templates`

**Authentication:** None (public)

**Response:**
```json
{
  "success": true,
  "templates": [
    {
      "id": 1,
      "name": "Startup Pitch Deck",
      "description": "Professional pitch deck for startups...",
      "preview_image_url": "https://...",
      "ppt_file_url": "https://...",
      "created_at": "2026-03-18T10:00:00"
    }
  ],
  "count": 3
}
```

**Status Codes:**
- `200` - Success
- `500` - Server error

---

### 2. Get Single Template

**Endpoint:** `GET /prebuilt-templates/<id>`

**Authentication:** None (public)

**Parameters:**
- `id` (int, required) - Template ID

**Response:**
```json
{
  "success": true,
  "template": {
    "id": 1,
    "name": "Startup Pitch Deck",
    "description": "...",
    "preview_image_url": "...",
    "ppt_file_url": "...",
    "created_at": "2026-03-18T10:00:00"
  }
}
```

**Status Codes:**
- `200` - Success
- `404` - Template not found
- `500` - Server error

---

### 3. Download Template

**Endpoint:** `GET /download-template/<id>`

**Authentication:** None (public)

**Parameters:**
- `id` (int, required) - Template ID

**Response:**
```json
{
  "success": true,
  "template_id": 1,
  "template_name": "Startup Pitch Deck",
  "download_url": "https://storage.supabase.co/object/public/ppt-templates/...",
  "file_type": "application/vnd.openxmlformats-officedocument.presentationml.presentation"
}
```

**Status Codes:**
- `200` - Success
- `404` - Template not found
- `500` - Server error

## Setup Instructions

### 1. Run Database Migration

```bash
cd backend
flask db upgrade
```

This creates the `prebuilt_templates` table.

### 2. Seed Sample Templates

```bash
python seeds/seed_prebuilt_templates.py
```

This adds three sample templates:
- Startup Pitch Deck
- Marketing Presentation
- Education Slides

### 3. Configure Supabase Storage

Create the `ppt-templates` bucket in Supabase Storage:

1. Go to **Storage** in Supabase dashboard
2. Create new bucket: `ppt-templates`
3. Set to **Public** (read-only for public)
4. Upload template PPT files

### 4. Update Template URLs

After uploading files to Supabase, update the database with correct URLs:

```bash
python
>>> from app import create_app, db
>>> from models import PrebuiltTemplate
>>> app = create_app()
>>> with app.app_context():
...     template = PrebuiltTemplate.query.filter_by(name='Startup Pitch Deck').first()
...     template.ppt_file_url = 'https://storage.supabase.co/object/public/ppt-templates/startup-pitch-deck.pptx'
...     db.session.commit()
```

## Template File Locations

Templates are stored in Supabase Storage:

```
ppt-templates/
├── startup-pitch-deck.pptx
├── marketing-presentation.pptx
└── education-slides.pptx
```

URLs follow this pattern:
```
https://storage.supabase.co/object/public/ppt-templates/[filename].pptx
```

## Frontend Integration

### Fetch Templates

```javascript
import { getApiBaseUrl } from './js/apiConfig.js';

async function fetchPrebuiltTemplates() {
    const baseUrl = getApiBaseUrl();
    const response = await fetch(`${baseUrl}/prebuilt-templates`);
    const data = await response.json();
    return data.templates;
}
```

### Download Template

```javascript
async function downloadTemplate(templateId) {
    const baseUrl = getApiBaseUrl();
    const response = await fetch(`${baseUrl}/download-template/${templateId}`);
    const data = await response.json();

    if (data.success) {
        // Open in new tab or trigger download
        window.open(data.download_url, '_blank');
    }
}
```

## Adding New Templates

### Option 1: Via Python Shell

```python
from app import create_app, db
from models import PrebuiltTemplate

app = create_app()
with app.app_context():
    template = PrebuiltTemplate(
        name='Sales Presentation',
        description='Template for sales team presentations',
        preview_image_url='https://...',
        ppt_file_url='https://...'
    )
    db.session.add(template)
    db.session.commit()
```

### Option 2: Extend the Seed Script

Edit `seeds/seed_prebuilt_templates.py` and add to `SAMPLE_TEMPLATES`:

```python
{
    'name': 'Your Template Name',
    'description': 'Description here...',
    'preview_image_url': 'path/to/preview.png',
    'ppt_file_url': 'https://storage.supabase.co/object/public/ppt-templates/your-file.pptx'
}
```

Then run:
```bash
python seeds/seed_prebuilt_templates.py
```

## Error Handling

All endpoints return consistent JSON responses:

### Success Response
```json
{
  "success": true,
  "data": { ... }
}
```

### Error Response
```json
{
  "success": false,
  "error": "Descriptive error message"
}
```

### HTTP Status Codes
- `200` - Successful request
- `400` - Bad request
- `404` - Resource not found
- `500` - Server error

## Security Notes

✅ **Public Access**: Templates are publicly available (no JWT required)
✅ **Supabase Storage**: Files stored in cloud with public URLs
✅ **No User Attribution**: Templates are global, not user-specific
✅ **CORS Enabled**: Frontend can fetch templates directly
✅ **Logging**: Download events logged for analytics

## Rate Limiting

Prebuilt templates endpoints use the default rate limit:
- `100 requests/hour` per IP address

To adjust, modify in `config.py`:
```python
RATE_LIMIT_DEFAULT = '100/hour'
```

## Troubleshooting

### Templates Not Showing

1. **Check database migration:**
   ```bash
   flask db current  # Should show: 1a2b3c4d5e6f
   ```

2. **Check seed data:**
   ```bash
   python -c "from app import create_app, db; from models import PrebuiltTemplate; app = create_app(); [print(t.name) for t in PrebuiltTemplate.query.all()] if app.app_context() else None"
   ```

3. **Test endpoint:**
   ```bash
   curl http://localhost:5000/prebuilt-templates
   ```

### Download URLs Not Working

1. **Verify Supabase bucket exists** in your Supabase dashboard
2. **Check bucket is set to Public**
3. **Verify URLs in database** with correct format:
   ```
   https://[project-id].supabase.co/storage/v1/object/public/ppt-templates/[file].pptx
   ```

## Environment Variables

No new environment variables required. Uses existing:
- `SUPABASE_URL` - Supabase project URL
- `SUPABASE_KEY` - Supabase API key
- `DATABASE_URL` - Database connection string
