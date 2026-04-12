/**
 * timelineResize.js
 * Visual timeline drag (start time) and resize (duration) system.
 *
 * Layout model:
 *   - Timeline blocks use position:absolute inside .timeline-blocks
 *   - left = start_time * PX_PER_SECOND
 *   - width = duration * PX_PER_SECOND
 *   - Minimum width/duration enforced
 *   - Snaps to SNAP_INTERVAL (0.1s)
 *   - Overlap detection with visual warning
 */

import { editorState, updateAnimation } from './editorState.js';
import { syncAnimationsFromDOM } from './animationEngine.js';

// ── Constants ────────────────────────────────────────────────
const PX_PER_SECOND = 100;      // 100px = 1 second
const SNAP_INTERVAL = 0.1;      // Snap to 0.1s
const MIN_DURATION = 0.1;       // Minimum duration in seconds
const TIMELINE_TOTAL_SECONDS = 5; // Total visible timeline width
const RESIZE_HANDLE_WIDTH = 6;  // Pixels for left/right resize handle zone

// ── State ────────────────────────────────────────────────────
let activeBlock = null;    // Currently dragged/resized block
let mode = null;           // 'drag' | 'resize-left' | 'resize-right'
let startX = 0;            // Mouse X at interaction start
let origLeft = 0;          // Original left position (px)
let origWidth = 0;         // Original width position (px)
let tooltipEl = null;      // Time tooltip element

// ── Core Functions ───────────────────────────────────────────

/**
 * Initialize the timeline resize system.
 * Should be called after DOM is ready.
 */
export function initTimelineResize() {
    console.log('[TimelineResize] Initializing...');

    // Render time ruler
    renderTimeRuler();

    // Render all animations as positioned blocks
    renderTimelineBlocks();

    // Create shared tooltip
    tooltipEl = document.createElement('div');
    tooltipEl.className = 'tl-tooltip';
    tooltipEl.style.display = 'none';
    document.body.appendChild(tooltipEl);

    // Global mouse handlers (pointer events for touch support)
    document.addEventListener('pointermove', onPointerMove);
    document.addEventListener('pointerup', onPointerUp);
}

/**
 * Render the time ruler above tracks
 */
function renderTimeRuler() {
    const ruler = document.getElementById('timeline-ruler');
    if (!ruler) return;

    ruler.innerHTML = '';
    for (let t = 0; t <= TIMELINE_TOTAL_SECONDS; t += 0.5) {
        const mark = document.createElement('div');
        mark.className = 'tl-ruler-mark' + (t % 1 === 0 ? ' major' : '');
        mark.style.left = `${t * PX_PER_SECOND}px`;
        if (t % 1 === 0) {
            mark.textContent = `${t}s`;
        }
        ruler.appendChild(mark);
    }
}

/**
 * Re-render all timeline blocks from editorState.animations
 */
export function renderTimelineBlocks() {
    const tracksContainer = document.getElementById('tl-tracks');
    if (!tracksContainer) return;

    // Group animations by element
    const groupedByElement = {};
    editorState.animations.forEach((anim, idx) => {
        if (!groupedByElement[anim.element]) {
            groupedByElement[anim.element] = [];
        }
        groupedByElement[anim.element].push({ ...anim, _index: idx });
    });

    tracksContainer.innerHTML = '';

    Object.entries(groupedByElement).forEach(([elementId, anims]) => {
        const track = document.createElement('div');
        track.className = 'tl-track';
        track.dataset.element = elementId;

        // Element label
        const label = document.createElement('div');
        label.className = 'tl-track-label';
        const icon = document.createElement('div');
        icon.className = 'timeline-element-icon';
        icon.textContent = elementId.charAt(0).toUpperCase();
        label.appendChild(icon);
        const name = document.createElement('span');
        name.textContent = elementId.replace(/_\d+$/, '').replace(/_/g, ' ');
        name.style.textTransform = 'capitalize';
        label.appendChild(name);
        track.appendChild(label);

        // Blocks lane (position: relative container)
        const lane = document.createElement('div');
        lane.className = 'tl-lane';
        lane.style.width = `${TIMELINE_TOTAL_SECONDS * PX_PER_SECOND}px`;

        anims.forEach(anim => {
            const block = createBlock(anim);
            lane.appendChild(block);
        });

        track.appendChild(lane);

        // Add animation button
        const addBtn = document.createElement('button');
        addBtn.className = 'tl-add-btn';
        addBtn.textContent = '+';
        addBtn.title = 'Add animation';
        addBtn.addEventListener('click', () => addNewAnimation(elementId));
        track.appendChild(addBtn);

        tracksContainer.appendChild(track);
    });

    // Check overlaps after render
    checkOverlaps();
}

/**
 * Create a positioned timeline block element
 */
function createBlock(anim) {
    const startSec = anim.start ?? anim.delay ?? 0;
    const durSec = anim.duration ?? 0.6;

    const block = document.createElement('div');
    block.className = 'tl-block';
    block.dataset.animIndex = anim._index;
    block.dataset.element = anim.element;
    block.dataset.animation = anim.animation;
    block.dataset.trigger = anim.trigger || 'auto';

    // Position
    block.style.left = `${startSec * PX_PER_SECOND}px`;
    block.style.width = `${Math.max(durSec * PX_PER_SECOND, MIN_DURATION * PX_PER_SECOND)}px`;

    // Trigger color
    if (anim.trigger === 'click') {
        block.classList.add('trigger-click');
    } else {
        block.classList.add('trigger-auto');
    }

    // Label
    const label = document.createElement('span');
    label.className = 'tl-block-label';
    label.textContent = formatAnimName(anim.animation);
    block.appendChild(label);

    // Right resize handle
    const handleR = document.createElement('div');
    handleR.className = 'tl-handle tl-handle-right';
    block.appendChild(handleR);

    // Left resize handle
    const handleL = document.createElement('div');
    handleL.className = 'tl-handle tl-handle-left';
    block.appendChild(handleL);

    // Interaction
    block.addEventListener('pointerdown', onPointerDown);

    return block;
}

/**
 * Add a new animation to an element
 */
function addNewAnimation(elementId) {
    const types = ['fadeIn', 'slideUp', 'scaleIn', 'pulse', 'bounce'];
    const randomType = types[Math.floor(Math.random() * types.length)];

    // Find the latest end time for this element to place the new block after it
    const existingAnims = editorState.animations.filter(a => a.element === elementId);
    let maxEnd = 0;
    existingAnims.forEach(a => {
        const end = (a.start ?? a.delay ?? 0) + (a.duration ?? 0.6);
        if (end > maxEnd) maxEnd = end;
    });

    const newStart = snapToGrid(maxEnd);
    editorState.animations.push({
        element: elementId,
        animation: randomType,
        trigger: 'auto',
        start: newStart,
        delay: newStart,
        duration: 0.6
    });

    renderTimelineBlocks();
}

// ── Pointer Handlers ─────────────────────────────────────────

function onPointerDown(e) {
    const block = e.currentTarget;
    const rect = block.getBoundingClientRect();
    const offsetX = e.clientX - rect.left;

    activeBlock = block;
    startX = e.clientX;
    origLeft = parseFloat(block.style.left) || 0;
    origWidth = parseFloat(block.style.width) || 60;

    // Determine mode
    if (offsetX <= RESIZE_HANDLE_WIDTH) {
        mode = 'resize-left';
    } else if (offsetX >= rect.width - RESIZE_HANDLE_WIDTH) {
        mode = 'resize-right';
    } else {
        mode = 'drag';
    }

    block.classList.add('tl-active');
    block.setPointerCapture(e.pointerId);
    e.preventDefault();
}

function onPointerMove(e) {
    if (!activeBlock) return;

    const dx = e.clientX - startX;
    let newLeft = origLeft;
    let newWidth = origWidth;

    if (mode === 'drag') {
        newLeft = Math.max(0, origLeft + dx);
        activeBlock.style.left = `${snapPx(newLeft)}px`;
    } else if (mode === 'resize-right') {
        newWidth = Math.max(MIN_DURATION * PX_PER_SECOND, origWidth + dx);
        activeBlock.style.width = `${snapPx(newWidth)}px`;
    } else if (mode === 'resize-left') {
        const maxShrink = origWidth - MIN_DURATION * PX_PER_SECOND;
        const cappedDx = Math.min(dx, maxShrink);
        newLeft = Math.max(0, origLeft + cappedDx);
        newWidth = origWidth - (newLeft - origLeft);
        activeBlock.style.left = `${snapPx(newLeft)}px`;
        activeBlock.style.width = `${snapPx(newWidth)}px`;
    }

    // Show tooltip
    const startSec = pxToTime(parseFloat(activeBlock.style.left));
    const durSec = pxToTime(parseFloat(activeBlock.style.width));
    showTooltip(e.clientX, e.clientY - 30, `${startSec.toFixed(1)}s → ${(startSec + durSec).toFixed(1)}s (${durSec.toFixed(1)}s)`);

    // Live overlap check
    checkOverlaps();
}

function onPointerUp(e) {
    if (!activeBlock) return;

    const animIndex = parseInt(activeBlock.dataset.animIndex);
    const newStart = snapToGrid(pxToTime(parseFloat(activeBlock.style.left)));
    const newDuration = snapToGrid(pxToTime(parseFloat(activeBlock.style.width)));

    // Update editor state
    updateAnimation(animIndex, {
        start: newStart,
        delay: newStart,  // Keep delay in sync for backwards compat
        duration: Math.max(MIN_DURATION, newDuration)
    });

    activeBlock.classList.remove('tl-active');
    activeBlock = null;
    mode = null;

    hideTooltip();
    checkOverlaps();

    console.log('[TimelineResize] Updated animation:', editorState.animations[animIndex]);
}

// ── Helpers ──────────────────────────────────────────────────

function pxToTime(px) {
    return px / PX_PER_SECOND;
}

function snapToGrid(seconds) {
    return Math.round(seconds / SNAP_INTERVAL) * SNAP_INTERVAL;
}

function snapPx(px) {
    const snapped = snapToGrid(pxToTime(px));
    return snapped * PX_PER_SECOND;
}

function formatAnimName(name) {
    return name.replace(/([A-Z])/g, ' $1').replace(/^./, c => c.toUpperCase()).trim();
}

function showTooltip(x, y, text) {
    if (!tooltipEl) return;
    tooltipEl.textContent = text;
    tooltipEl.style.left = `${x}px`;
    tooltipEl.style.top = `${y}px`;
    tooltipEl.style.display = 'block';
}

function hideTooltip() {
    if (tooltipEl) tooltipEl.style.display = 'none';
}

/**
 * Check for overlapping blocks within the same element track and mark them
 */
function checkOverlaps() {
    const tracks = document.querySelectorAll('.tl-lane');
    tracks.forEach(lane => {
        const blocks = Array.from(lane.querySelectorAll('.tl-block'));

        // Remove old overlap markers
        blocks.forEach(b => b.classList.remove('tl-overlap'));

        // Check each pair
        for (let i = 0; i < blocks.length; i++) {
            const aStart = parseFloat(blocks[i].style.left) || 0;
            const aEnd = aStart + (parseFloat(blocks[i].style.width) || 0);

            for (let j = i + 1; j < blocks.length; j++) {
                const bStart = parseFloat(blocks[j].style.left) || 0;
                const bEnd = bStart + (parseFloat(blocks[j].style.width) || 0);

                // Overlap if ranges intersect
                if (aStart < bEnd && bStart < aEnd) {
                    blocks[i].classList.add('tl-overlap');
                    blocks[j].classList.add('tl-overlap');
                }
            }
        }
    });
}
