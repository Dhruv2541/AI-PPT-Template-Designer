# Template Gallery UI - Documentation

Complete guide for the Template Gallery feature that displays and manages prebuilt templates.

## Overview

The Template Gallery is a responsive UI component that:
- Fetches prebuilt templates from the backend API
- Displays them in a beautiful, clean grid layout
- Handles downloads with loading states
- Shows appropriate error and empty states
- Provides toast notifications for user feedback

## Files Created

### Frontend
- **`js/templateGallery.js`** - Main gallery component
  - TemplateGallery class with all functionality
  - ~300 lines of well-documented code
  - Handles API calls, rendering, and user interactions

### Styling (added to `index.html`)
- Template card styles
- Preview image and overlay effects
- Download button states (loading, success, error)
- Loading spinner and states
- Toast notifications
- Responsive breakpoints for mobile

## Features

✅ **Responsive Grid Layout**
- Auto-fills with 300px minimum width on desktop
- 250px on tablet
- Single column on mobile

✅ **Image Preview**
- Displays template preview images
- Placeholder fallback for missing images
- Smooth hover overlay effect

✅ **Download Button**
- Fetches download URL from API
- Shows loading spinner while downloading
- Success/error feedback
- Automatically triggers file download

✅ **Loading States**
- Loading spinner during API calls
- Disabled download buttons while in progress
- Visual feedback for all state changes

✅ **Error Handling**
- Network error state with retry button
- Graceful fallback to error display
- Toast notifications for download errors

✅ **Empty State**
- Shows when no templates available
- User-friendly message

✅ **Toast Notifications**
- Bottom-right corner notifications
- Info, success, error, warning types
- Auto-dismiss after 3 seconds
- Smooth animations

## Component Structure

### TemplateGallery Class

```javascript
class TemplateGallery {
    constructor()           // Initialize
    async init()           // Load templates on init
    async loadTemplates()  // Fetch from API
    render()               // Render all templates
    createTemplateCard()   // Create card HTML
    async handleDownload() // Download handler
    triggerDownload()      // Trigger file download
    showLoading()          // Show loading state
    showEmpty()            // Show empty state
    showError()            // Show error state
    showToast()            // Show toast notification
    escapeHtml()           // Sanitize HTML
    async refresh()        // Refresh templates
}
```

## Usage

### Automatic Initialization

The gallery automatically initializes when the dashboard page is shown:

```javascript
function showDashboard() {
    showPage('dashboard-page');

    if (!window.templateGallery) {
        const gallery = new TemplateGallery();
        gallery.init();
        window.templateGallery = gallery;
    }
}
```

### Manual Initialization

```javascript
import { TemplateGallery } from './js/templateGallery.js';

const gallery = new TemplateGallery();
gallery.init();
```

### Refresh Templates

```javascript
// Refresh the gallery with latest templates
window.templateGallery.refresh();
```

## API Integration

The gallery uses these API functions from `js/api.js`:

### Fetch Templates
```javascript
getPrebuiltTemplates()
// Returns: Promise<Array<Template>>
```

Response format:
```json
{
  "id": 1,
  "name": "Startup Pitch Deck",
  "description": "Professional pitch deck for startups",
  "preview_image_url": "https://...",
  "ppt_file_url": "https://storage.supabase.co/..."
}
```

### Download Template
```javascript
downloadPrebuiltTemplate(templateId)
// Returns: Promise<{success, download_url, ...}>
```

Response:
```json
{
  "success": true,
  "template_id": 1,
  "template_name": "Startup Pitch Deck",
  "download_url": "https://...",
  "file_type": "application/vnd.openxmlformats-officedocument.presentationml.presentation"
}
```

## UI Elements

### Template Card Structure

```html
<div class="template-card">
  <div class="template-preview">
    <img class="template-preview-image" ... />
    <div class="template-preview-overlay">
      <button class="btn btn-primary btn-download">
        ⬇ Download
      </button>
    </div>
  </div>
  <div class="template-info">
    <h3 class="template-name">Template Name</h3>
    <p class="template-description">...</p>
    <div class="template-meta">
      <span class="template-badge">🎨 Template</span>
    </div>
  </div>
</div>
```

### Loading State

```html
<div class="gallery-loading">
  <div class="loading-spinner"></div>
  <p class="loading-text">Loading templates...</p>
</div>
```

### Empty State

```html
<div class="gallery-empty">
  <div class="empty-icon">📦</div>
  <h3>No Templates Available</h3>
  <p>Check back soon for prebuilt templates!</p>
</div>
```

### Error State

```html
<div class="gallery-error">
  <div class="error-icon">⚠️</div>
  <h3>Failed to Load Templates</h3>
  <p>[error message]</p>
  <button class="btn btn-secondary" onclick="location.reload()">Retry</button>
</div>
```

## Styling Classes

### Gallery Container
- `.templates-grid` - Main container, auto-fill grid layout
- `.template-card` - Individual template card
- `.template-card:hover` - Hover state with effects

### Preview Section
- `.template-preview` - Image container
- `.template-preview-image` - Image element
- `.template-preview-overlay` - Overlay on hover

### Info Section
- `.template-info` - Text content area
- `.template-name` - Template title
- `.template-description` - Template description
- `.template-meta` - Meta information
- `.template-badge` - Badge/tag element

### Button States
- `.btn-download` - Download button
- `.btn-download.loading` - Loading state
- `.btn-download.success` - Success state
- `.btn-download.error` - Error state

### States
- `.gallery-loading` - Loading state container
- `.gallery-empty` - Empty state container
- `.gallery-error` - Error state container

### Notifications
- `.toast` - Base toast element
- `.toast.show` - Visible state
- `.toast-info` - Info notification
- `.toast-success` - Success notification
- `.toast-error` - Error notification
- `.toast-warning` - Warning notification

## Responsive Breakpoints

### Desktop (>1024px)
- 3-column grid with 300px min-width
- Full overlay on hover
- Normal spacing

### Tablet (768px - 1024px)
- 2-column grid with 250px min-width
- Adjusted padding

### Mobile (<768px)
- Single column layout
- 1rem padding
- Touch-friendly buttons

### Extra Small (<480px)
- Full width cards
- 0.75rem padding
- Smaller loading spinner (40px)
- Smaller icons (2.5rem)

## Error Handling

### Network Errors
- Shows error state with retry button
- Logs errors to console for debugging
- Toast notifications for failed downloads

### Missing Images
- Fallback to placeholder.png
- Graceful degradation

### Invalid Data
- HTML escaping for XSS prevention
- Safe JSON parsing
- Type validation

## Performance Optimizations

- No duplicate renders
- Efficient event delegation
- CSS transitions instead of JavaScript animations
- Minimal reflow/repaint
- Lazy image loading ready

## Browser Support

- Chrome/Edge (latest 2 versions)
- Firefox (latest 2 versions)
- Safari (latest 2 versions)
- Mobile Safari (iOS 12+)
- Chrome Android

## Accessibility

- Semantic HTML structure
- Clear button labels with icons
- Proper color contrast
- Keyboard navigation support
- ARIA labels where needed

## Debugging

Enable debug logs:
```javascript
// Logs are automatically output to console with [TemplateGallery] prefix
```

Common issues:

**Templates not loading:**
1. Check browser console for API errors
2. Verify API endpoint is correct
3. Check network tab in DevTools

**Images not showing:**
1. Verify preview_image_url is correct
2. Check image URL is accessible
3. Check CORS headers

**Downloads not working:**
1. Verify ppt_file_url is correct
2. Check file URL is publicly accessible
3. Test URL directly in browser

## Customization

### Change Grid Layout
Edit `.templates-grid` in CSS:
```css
.templates-grid {
    grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
}
```

### Change Colors
Edit CSS variables or override:
```css
.template-badge {
    background: rgba(16, 185, 129, 0.1);
    color: #10b981;
}
```

### Change Toast Position
Edit `.toast`:
```css
.toast {
    bottom: 1rem;
    right: 1rem;
    /* Change to: top: 1rem; left: 1rem; */
}
```

## Future Enhancements

- [ ] Template search/filter
- [ ] Category/tags system
- [ ] Template sorting (name, date, rating)
- [ ] Template ratings/reviews
- [ ] Pagination for large template lists
- [ ] Template preview modal
- [ ] Favorite/bookmark templates
- [ ] Share templates
- [ ] Template upload (admin feature)

## Testing

### Unit Tests
```javascript
// Test data fetching
const gallery = new TemplateGallery();
gallery.loadTemplates();

// Test rendering
gallery.templates = [...];
gallery.render();

// Test download
gallery.handleDownload(1, 'Template Name');
```

### Integration Tests
- Test with real API endpoints
- Test network errors
- Test missing data
- Test browser storage

## Support

For issues or improvements:
1. Check browser console for errors
2. Review network requests
3. Check API endpoint responses
4. Test with sample data

## Summary

The Template Gallery is a complete, production-ready feature that seamlessly integrates prebuilt templates into your dashboard. It provides excellent UX with loading states, error handling, and responsive design across all devices.
