# Prebuilt Templates System - Setup Guide

Complete guide for implementing the prebuilt templates feature in your PPT Template Designer application.

## What Was Created

### Backend
- ✅ `models.py` - Added `PrebuiltTemplate` model
- ✅ `routes/prebuilt_templates.py` - API endpoints for templates
- ✅ `migrations/versions/1a2b3c4d5e6f_add_prebuilt_templates_table.py` - Database migration
- ✅ `seeds/seed_prebuilt_templates.py` - Sample data seeding script
- ✅ `config.py` - Added SUPABASE_BUCKET_TEMPLATES setting
- ✅ `app.py` - Registered prebuilt templates blueprint

### Frontend
- ✅ `js/api.js` - Added prebuilt template API functions:
  - `getPrebuiltTemplates()` - Fetch all templates
  - `getPrebuiltTemplate(id)` - Get single template
  - `downloadPrebuiltTemplate(id)` - Download template

### Documentation
- ✅ `backend/PREBUILT_TEMPLATES.md` - Complete API documentation
- ✅ `backend/SETUP_GUIDE.md` - This file

## Implementation Steps

### Step 1: Database Setup

1. **Run Migration**
   ```bash
   cd backend
   flask db upgrade
   ```

   This creates the `prebuilt_templates` table with the following schema:
   - `id` (Integer, Primary Key)
   - `name` (String, Unique)
   - `description` (Text)
   - `preview_image_url` (String, Optional)
   - `ppt_file_url` (String, Required)
   - `created_at` (DateTime, Auto-timestamped)

2. **Verify Migration**
   ```bash
   flask db current
   # Should output: 1a2b3c4d5e6f (add prebuilt_templates table)
   ```

### Step 2: Supabase Storage Configuration

1. **Create Bucket in Supabase Dashboard**
   - Log in to [Supabase Console](https://supabase.com)
   - Navigate to **Storage**
   - Click **Create new bucket**
   - Name: `ppt-templates`
   - Set to **Public** (read-only public access)

2. **Upload Template Files**
   - Create or prepare three PPT files:
     - `startup-pitch-deck.pptx`
     - `marketing-presentation.pptx`
     - `education-slides.pptx`
   - Upload each to the `ppt-templates` bucket

3. **Get File URLs**
   - For each file, Supabase generates a public URL:
   ```
   https://[project-id].supabase.co/storage/v1/object/public/ppt-templates/[filename]
   ```

### Step 3: Seed Sample Templates

1. **Run Seed Script**
   ```bash
   cd backend
   python seeds/seed_prebuilt_templates.py
   ```

   Output:
   ```
   PPT Template Designer - Prebuilt Templates Seeder

   → Added: Startup Pitch Deck
   → Added: Marketing Presentation
   → Added: Education Slides

   ✓ Successfully seeded 3 prebuilt templates
   ```

2. **Update URLs (if different from defaults)**

   If your Supabase URLs differ, update them in the database:
   ```bash
   python
   >>> from app import create_app, db
   >>> from models import PrebuiltTemplate
   >>> app = create_app()
   >>> with app.app_context():
   ...     template = PrebuiltTemplate.query.filter_by(name='Startup Pitch Deck').first()
   ...     template.ppt_file_url = 'YOUR_ACTUAL_URL_HERE'
   ...     db.session.commit()
   ```

### Step 4: Test Backend Endpoints

1. **Test List Templates**
   ```bash
   curl http://localhost:5000/prebuilt-templates
   ```

   Expected Response:
   ```json
   {
     "success": true,
     "templates": [
       {
         "id": 1,
         "name": "Startup Pitch Deck",
         "description": "Professional pitch deck...",
         "preview_image_url": "/static/previews/startup-pitch-deck.png",
         "ppt_file_url": "https://storage.supabase.co/...",
         "created_at": "2026-03-18T10:00:00"
       }
     ],
     "count": 3
   }
   ```

2. **Test Single Template**
   ```bash
   curl http://localhost:5000/prebuilt-templates/1
   ```

3. **Test Download**
   ```bash
   curl http://localhost:5000/download-template/1
   ```

### Step 5: Test Frontend Integration

1. **In Browser Console**
   ```javascript
   import { getPrebuiltTemplates, downloadPrebuiltTemplate } from './js/api.js';

   // Get all templates
   getPrebuiltTemplates().then(templates => console.log(templates));

   // Get single template
   getPrebuiltTemplate(1).then(template => console.log(template));

   // Download template
   downloadPrebuiltTemplate(1).then(data => {
     if (data.success) {
       console.log('Download URL:', data.download_url);
       window.open(data.download_url, '_blank');
     }
   });
   ```

2. **Or in Your Frontend Code**
   ```javascript
   // Show templates in UI
   async function showPrebuiltTemplates() {
     const templates = await getPrebuiltTemplates();
     templates.forEach(template => {
       console.log(`${template.name}: ${template.description}`);
     });
   }
   ```

## API Reference

### GET /prebuilt-templates
Get all available prebuilt templates (paginated, public).

**Response:**
```json
{
  "success": true,
  "templates": [...],
  "count": 3
}
```

### GET /prebuilt-templates/<id>
Get a specific template details.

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

### GET /download-template/<id>
Get the download URL for a template.

**Response:**
```json
{
  "success": true,
  "template_id": 1,
  "template_name": "Startup Pitch Deck",
  "download_url": "https://...",
  "file_type": "application/vnd.openxmlformats-officedocument.presentationml.presentation"
}
```

## Troubleshooting

### Issue: Migration fails

**Solution:**
```bash
# Check migration status
flask db current

# Try upgrading again
flask db upgrade

# Or downgrade and redo
flask db downgrade
flask db upgrade
```

### Issue: Templates not appearing

1. **Check database for data:**
   ```bash
   python -c "from app import create_app, db; from models import PrebuiltTemplate; app = create_app(); ctx = app.app_context(); ctx.push(); print([t.name for t in PrebuiltTemplate.query.all()])"
   ```

2. **Re-run seed:**
   ```bash
   python seeds/seed_prebuilt_templates.py
   # Choose 'yes' to re-seed if asked
   ```

### Issue: Download URLs return 404

1. **Verify files exist in Supabase Storage**
2. **Check bucket is set to Public**
3. **Verify URLs match database:**
   ```bash
   python -c "from app import create_app, db; from models import PrebuiltTemplate; app = create_app(); ctx = app.app_context(); ctx.push(); [print(t.ppt_file_url) for t in PrebuiltTemplate.query.all()]"
   ```

### Issue: CORS errors in frontend

**Solution:** Ensure Supabase Storage URLs are CORS-enabled (default for public buckets).

## Frontend Integration Example

```javascript
// Display templates in a dropdown or grid
async function loadTemplateLibrary() {
  const templates = await getPrebuiltTemplates();

  const html = templates.map(t => `
    <div class="template-card">
      <img src="${t.preview_image_url}" alt="${t.name}">
      <h3>${t.name}</h3>
      <p>${t.description}</p>
      <button onclick="useTemplate(${t.id})">Use Template</button>
    </div>
  `).join('');

  document.getElementById('templates-container').innerHTML = html;
}

// Download and use a template
async function useTemplate(templateId) {
  const result = await downloadPrebuiltTemplate(templateId);
  if (result.success) {
    // Load the template into editor
    // Or provide download link to user
    window.open(result.download_url);
  }
}
```

## Adding More Templates

### Method 1: Manual SQL
```sql
INSERT INTO prebuilt_templates (name, description, preview_image_url, ppt_file_url, created_at)
VALUES (
  'Sales Presentation',
  'Template for sales teams',
  '/static/previews/sales.png',
  'https://storage.supabase.co/...',
  CURRENT_TIMESTAMP
);
```

### Method 2: Python Shell
```python
from app import create_app, db
from models import PrebuiltTemplate

app = create_app()
with app.app_context():
    template = PrebuiltTemplate(
        name='Conference Talk',
        description='For conference presentations',
        preview_image_url='/static/previews/conference.png',
        ppt_file_url='https://storage.supabase.co/...'
    )
    db.session.add(template)
    db.session.commit()
    print('Added template:', template.name)
```

### Method 3: Extend Seed Script
Edit `seeds/seed_prebuilt_templates.py` and add to `SAMPLE_TEMPLATES`:
```python
{
    'name': 'Your New Template',
    'description': 'Description here',
    'preview_image_url': '/static/previews/new-template.png',
    'ppt_file_url': 'https://...'
}
```

Then run:
```bash
python seeds/seed_prebuilt_templates.py
```

## Environment Variables

Add to `.env` if not already present:

```bash
# Supabase
SUPABASE_URL=https://[project-id].supabase.co
SUPABASE_KEY=[your-public-key]

# Database
DATABASE_URL=postgresql://user:pass@localhost/ppt_designer

# Frontend
FRONTEND_ORIGIN=http://localhost:3000
```

## Summary

✅ **Database**: `prebuilt_templates` table created
✅ **Backend APIs**: Three endpoints for templates
✅ **Frontend**: Three API functions added
✅ **Sample Data**: Three templates seeded
✅ **Supabase**: Storage bucket configured
✅ **Documentation**: Complete API docs

## Next Steps

1. Create preview images for each template
2. Upload actual template files to Supabase
3. Add UI components to display templates in frontend
4. Create loading indicator for downloads
5. Add analytics tracking for template usage
6. Consider pagination for large template lists

## Support

For issues or questions:
- Check `backend/PREBUILT_TEMPLATES.md` for detailed API docs
- Review error logs: `flask logs`
- Check database: `sqlite3 ppt_designer.db` or your PostgreSQL client
