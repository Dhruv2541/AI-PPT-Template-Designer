# Template Gallery - Quick Start Guide

Get the prebuilt template gallery up and running in minutes!

## What You Get

A beautiful, responsive template gallery that:
- Displays prebuilt presentation templates
- Shows preview images and descriptions
- Allows one-click downloads
- Has loading states and error handling
- Works on all devices

## Files Added

```
js/templateGallery.js          - Gallery component (NEW)
TEMPLATE_GALLERY.md            - Full documentation (NEW)
index.html                     - Enhanced CSS styles (MODIFIED)
js/editorEvents.js            - Gallery initialization (MODIFIED)
```

## Setup (1 minute)

### 1. Ensure Backend is Running

Make sure your Flask backend is up with the prebuilt templates:

```bash
cd backend
python seeds/seed_prebuilt_templates.py  # If not already done
flask run
```

### 2. Browser Loads Template Gallery Automatically

The gallery automatically loads when you visit the dashboard:

1. Navigate to dashboard
2. Gallery fetches templates from API
3. Templates display in grid

That's it! ✨

## Verification Checklist

- [ ] Backend running on localhost:5000
- [ ] Prebuilt templates seeded in database
- [ ] Dashboard page loads
- [ ] Gallery displays loading spinner (briefly)
- [ ] Templates appear in grid
- [ ] Hover over template shows download button
- [ ] Click download triggers file download
- [ ] Browser theme toggle works
- [ ] Mobile layout (F12 responsive mode) shows single column

## Testing Download

1. **Manual Test:**
   ```bash
   # In browser console:
   window.templateGallery.refresh()  # Force refresh
   ```

2. **Check Console:**
   - Look for `[TemplateGallery]` messages
   - Check for `[API]` messages
   - No errors should appear

3. **Test Download:**
   - Click "Download" button on any template
   - Should see "⏳ Downloading..."
   - Then "✓ Downloaded!"
   - File should download to Downloads folder

## Troubleshooting

### Gallery Not Showing

**Problem:** Grid is empty or loading spinner stays

**Solution:**
1. Open browser DevTools (F12)
2. Check Console for errors
3. Check Network tab for API calls
4. Verify backend is running: `curl http://localhost:5000/prebuilt-templates`

### API Connection Failed

**Problem:** "Failed to Load Templates" error

**Solution:**
```javascript
// In browser console, check API URL:
console.log(window.API_URL)

// Should be http://localhost:5000 (dev) or your production URL
```

### Images Not Showing

**Problem:** Template cards show but no preview images

**Solution:**
1. Check preview_image_url in database:
   ```bash
   sqlite3 backend/ppt_designer.db
   SELECT name, preview_image_url FROM prebuilt_templates;
   ```
2. Verify URL is accessible
3. Update if needed:
   ```python
   from app import create_app, db
   from models import PrebuiltTemplate
   app = create_app()
   with app.app_context():
       t = PrebuiltTemplate.query.first()
       t.preview_image_url = '/static/new-preview.png'
       db.session.commit()
   ```

### Download File Not Triggering

**Problem:** Button shows loading but file never downloads

**Solution:**
1. Check browser console for errors
2. Verify CORS headers:
   ```bash
   curl -I http://localhost:5000/prebuilt-templates
   ```
3. Check Supabase URL is valid:
   ```bash
   sqlite3 backend/ppt_designer.db
   SELECT name, ppt_file_url FROM prebuilt_templates;
   ```
4. Test URL directly in browser

## API Endpoints Reference

### List All Templates
```
GET /prebuilt-templates
```

Response:
```json
{
  "success": true,
  "templates": [
    {
      "id": 1,
      "name": "Startup Pitch Deck",
      "description": "...",
      "preview_image_url": "...",
      "ppt_file_url": "..."
    }
  ],
  "count": 3
}
```

### Download Template
```
GET /download-template/<id>
```

Response:
```json
{
  "success": true,
  "download_url": "https://..."
}
```

## Customization

### Add Your Own CSS

Edit gallery styles in `index.html`:

```css
/* Change grid columns */
.templates-grid {
    grid-template-columns: repeat(auto-fill, minmax(400px, 1fr));
}

/* Change card appearance */
.template-card {
    border-radius: 0.5rem;  /* Make more square */
}

/* Change button color */
.btn-primary {
    background: #your-color;
}
```

### Change Gallery Container

Edit `js/templateGallery.js`:

```javascript
constructor() {
    this.container = document.getElementById('templates-grid');
    // Or: this.container = document.querySelector('.my-gallery');
}
```

### Add Custom Handling

```javascript
// Refresh gallery every 30 seconds
setInterval(() => {
    window.templateGallery.refresh();
}, 30000);

// Listen for download events
const originalDownload = window.templateGallery.handleDownload;
window.templateGallery.handleDownload = async function(id, name) {
    console.log('Download started:', name);
    const result = await originalDownload.call(this, id, name);
    console.log('Download finished:', name);
};
```

## Environment Setup

For production deployment, ensure:

```bash
# Backend
export DATABASE_URL=postgresql://...
export SUPABASE_URL=https://your-project.supabase.co
export SUPABASE_KEY=your-public-key

# Frontend
# Set API_URL in HTML before module loads:
<script>
    window.API_URL = 'https://api.yourdomain.com';
</script>
```

## Performance Tips

1. **Templates Load Faster**
   - Optimize preview images (compress to <100KB)
   - Use modern formats (WebP with fallback)

2. **Smoother Animations**
   - Hardware acceleration enabled by default
   - Reduce motion for accessibility (prefers-reduced-motion)

3. **Better Mobile Experience**
   - Images load faster on good connections
   - Loading state shows immediately

## Mobile Testing

### iPhone
1. Open in Safari
2. Open Developer Tools  (Develop → Enable Web Inspector)
3. Toggle responsive design
4. Test at 375px width
5. Test download

### Android
1. Open in Chrome
2. Open DevTools (F12 or three-dots menu)
3. Toggle device toolbar
4. Test at 360px width

## Demo Data

Default prebuilt templates:

1. **Startup Pitch Deck**
   - For: Investor pitches, business presentations
   - Slides: 10-12
   - Style: Professional, modern

2. **Marketing Presentation**
   - For: Campaign planning, marketing reviews
   - Slides: 8-10
   - Style: Creative, colorful

3. **Education Slides**
   - For: Lectures, training, online courses
   - Slides: 15-20
   - Style: Clean, educational

## Next Steps

1. ✅ Gallery is showing
2. ✅ Templates are downloading
3. Next: Customize styling to match your brand
4. Next: Add more prebuilt templates
5. Next: Add search/filter functionality

## Support

For issues:

1. **Check logs:**
   - Browser console (F12)
   - Flask backend logs
   - Network tab (F12 → Network)

2. **Debug info to gather:**
   - Browser type and version
   - Template IDs
   - API responses
   - Error messages

3. **Common fixes:**
   - Hard refresh: Ctrl+Shift+R (Windows) or Cmd+Shift+R (Mac)
   - Clear cache: DevTools → Application → Clear storage
   - Restart backend: `flask run`

## Summary

You now have a fully functional Template Gallery that:

✅ Displays beautiful template cards
✅ Shows live data from your database
✅ Handles downloads seamlessly
✅ Provides great error handling
✅ Works on all devices
✅ Integrates with your dashboard

**The gallery is ready to use!** 🎉
