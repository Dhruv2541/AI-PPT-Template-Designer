"""
services/animation_xml.py
Converts timeline animation JSON to PowerPoint animation XML.

python-pptx does NOT support animations natively. This module directly
manipulates the slide XML to inject <p:timing> blocks with entrance
and emphasis animations.

Timeline-based mapping:
  - Uses start_time and duration for precise animation placement
  - Detects overlapping animations → groups into p:par (parallel)
  - Sequential animations → p:seq (sequential)
  - Supports multiple animations per element
  - Validates final XML structure before injection

PowerPoint animation XML structure:
  <p:timing>
    <p:tnLst>
      <p:par>  (timing root)
        <p:cTn>
          <p:childTnLst>
            <p:seq>  (main sequence)
              <p:cTn>
                <p:childTnLst>
                  <p:par>  (click/auto group)
                    <p:cTn>
                      <p:childTnLst>
                        <p:par>  (parallel group — overlapping anims)
                        <p:par>  (sequential — non-overlapping)
"""
from copy import deepcopy
from lxml import etree

# PowerPoint XML namespaces
NSMAP = {
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
}

# Animation type to PowerPoint preset class mapping
ANIMATION_PRESETS = {
    'fadeIn':    {'presetClass': 'entr', 'presetID': '10', 'presetSubtype': '0'},
    'fadeOut':   {'presetClass': 'exit', 'presetID': '10', 'presetSubtype': '0'},
    'slideUp':   {'presetClass': 'entr', 'presetID': '2',  'presetSubtype': '4'},
    'slideDown': {'presetClass': 'entr', 'presetID': '2',  'presetSubtype': '8'},
    'slideLeft': {'presetClass': 'entr', 'presetID': '2',  'presetSubtype': '2'},
    'slideRight':{'presetClass': 'entr', 'presetID': '2',  'presetSubtype': '1'},
    'scaleIn':   {'presetClass': 'entr', 'presetID': '53', 'presetSubtype': '0'},
    'scaleOut':  {'presetClass': 'exit', 'presetID': '53', 'presetSubtype': '0'},
    'pulse':     {'presetClass': 'emph', 'presetID': '26', 'presetSubtype': '0'},
    'bounce':    {'presetClass': 'entr', 'presetID': '26', 'presetSubtype': '0'},
    'spin':      {'presetClass': 'emph', 'presetID': '8',  'presetSubtype': '0'},
}


# ─── Timeline Grouping ───────────────────────────────────────

def _compute_timeline_groups(animations):
    """
    Sort animations by start_time and group overlapping ones into
    parallel groups, sequential ones into separate groups.

    Returns a list of groups. Each group is:
        {'type': 'par' | 'seq', 'animations': [list of anim dicts]}

    Overlap detection: two animations overlap if their time ranges
    [start, start+duration) intersect.
    """
    if not animations:
        return []

    # Sort by start_time (treat delay as start_time for backwards compat)
    sorted_anims = sorted(animations, key=lambda a: a.get('start_time', a.get('delay', 0)))

    groups = []
    current_group = [sorted_anims[0]]
    current_end = _anim_end(sorted_anims[0])

    for anim in sorted_anims[1:]:
        anim_start = anim.get('start_time', anim.get('delay', 0))
        anim_end = _anim_end(anim)

        if anim_start < current_end:
            # Overlaps with current group → add to parallel group
            current_group.append(anim)
            current_end = max(current_end, anim_end)
        else:
            # No overlap → finalize current group, start new one
            groups.append(_finalize_group(current_group))
            current_group = [anim]
            current_end = anim_end

    # Don't forget the last group
    groups.append(_finalize_group(current_group))

    return groups


def _anim_end(anim):
    """Calculate end time of an animation."""
    start = anim.get('start_time', anim.get('delay', 0))
    dur = anim.get('duration', 0.6)
    return start + dur


def _finalize_group(anims):
    """Determine if a group is parallel or sequential."""
    if len(anims) > 1:
        return {'type': 'par', 'animations': anims}
    else:
        return {'type': 'seq', 'animations': anims}


# ─── XML Building ────────────────────────────────────────────

def build_animation_xml(animations, shape_id_map):
    """
    Build a <p:timing> XML element from animation data using timeline-based
    grouping (parallel for overlapping, sequential otherwise).

    Args:
        animations (list): List of animation dicts with keys:
            - element_id (str): element identifier (e.g. "title_1")
            - animation_type (str): animation name (e.g. "fadeIn")
            - trigger (str): "auto" or "click"
            - start_time (float): absolute start time in seconds
            - delay (float): fallback for start_time
            - duration (float): duration in seconds
        shape_id_map (dict): Maps element_id → PowerPoint shape spId (int)

    Returns:
        lxml.etree.Element: <p:timing> element, or None if no valid animations.
    """
    if not animations:
        return None

    # Filter to only animations with known shapes and presets
    valid_anims = []
    for anim in animations:
        elem_id = anim.get('element_id', '')
        anim_type = anim.get('animation_type', '')
        if elem_id in shape_id_map and anim_type in ANIMATION_PRESETS:
            # Normalize: ensure start_time exists
            normalized = dict(anim)
            if 'start_time' not in normalized:
                normalized['start_time'] = float(normalized.get('delay', 0))
            normalized['start_time'] = max(0.0, float(normalized['start_time']))
            normalized['duration'] = max(0.1, float(normalized.get('duration', 0.6)))
            valid_anims.append(normalized)

    if not valid_anims:
        return None

    # Separate click-triggered from auto-triggered
    click_anims = [a for a in valid_anims if a.get('trigger') == 'click']
    auto_anims = [a for a in valid_anims if a.get('trigger') != 'click']

    # Group auto animations by timeline overlap
    auto_groups = _compute_timeline_groups(auto_anims) if auto_anims else []

    # Build the timing XML tree
    timing = _make_element('p:timing')
    tn_lst = _make_sub(timing, 'p:tnLst')

    # Main parallel container (timing root)
    main_par = _make_sub(tn_lst, 'p:par')
    main_ctn = _make_sub(main_par, 'p:cTn', attrib={
        'id': '1',
        'dur': 'indefinite',
        'restart': 'never',
        'nodeType': 'tmRoot'
    })
    main_child = _make_sub(main_ctn, 'p:childTnLst')

    # Main sequence container
    seq = _make_sub(main_child, 'p:seq', attrib={'concurrent': '1', 'nextAc': 'seek'})
    seq_ctn = _make_sub(seq, 'p:cTn', attrib={
        'id': '2',
        'dur': 'indefinite',
        'nodeType': 'mainSeq'
    })
    seq_child = _make_sub(seq_ctn, 'p:childTnLst')

    node_id = [3]  # Using list for mutable reference in nested functions

    # ── Auto-triggered animations (timeline-based) ─────────
    if auto_groups:
        # First group starts on slide enter (afterPrevious with delay=0)
        for group_idx, group in enumerate(auto_groups):
            # Calculate the delay from the previous group's end
            if group_idx == 0:
                group_delay_ms = 0
            else:
                # Delay is relative to previous group
                prev_group = auto_groups[group_idx - 1]
                prev_end = max(_anim_end(a) for a in prev_group['animations'])
                current_start = min(
                    a.get('start_time', 0) for a in group['animations']
                )
                group_delay_ms = max(0, int((current_start - prev_end) * 1000))

            # Outer par for this group
            group_par = _make_sub(seq_child, 'p:par')
            group_ctn = _make_sub(group_par, 'p:cTn', attrib={
                'id': str(node_id[0]),
                'fill': 'hold'
            })
            node_id[0] += 1

            # Start condition
            st_cond_lst = _make_sub(group_ctn, 'p:stCondLst')
            _make_sub(st_cond_lst, 'p:cond', attrib={'delay': str(group_delay_ms)})

            group_child = _make_sub(group_ctn, 'p:childTnLst')

            if group['type'] == 'par':
                # Multiple overlapping animations → all run in parallel
                # Each gets its own inner par with relative delay
                group_start = min(
                    a.get('start_time', 0) for a in group['animations']
                )
                for anim in group['animations']:
                    # Relative delay within this parallel group
                    rel_delay_ms = int(
                        (anim.get('start_time', 0) - group_start) * 1000
                    )
                    _build_single_animation(
                        group_child, anim, shape_id_map, node_id,
                        delay_ms=rel_delay_ms, node_type='afterEffect'
                    )
            else:
                # Single animation (sequential)
                anim = group['animations'][0]
                _build_single_animation(
                    group_child, anim, shape_id_map, node_id,
                    delay_ms=0, node_type='afterEffect'
                )

    # ── Click-triggered animations ─────────────────────────
    for anim in click_anims:
        click_par = _make_sub(seq_child, 'p:par')
        click_ctn = _make_sub(click_par, 'p:cTn', attrib={
            'id': str(node_id[0]),
            'fill': 'hold'
        })
        node_id[0] += 1

        # Click start condition
        st_cond_lst = _make_sub(click_ctn, 'p:stCondLst')
        _make_sub(st_cond_lst, 'p:cond', attrib={'evt': 'onClick', 'delay': '0'})

        click_child = _make_sub(click_ctn, 'p:childTnLst')
        _build_single_animation(
            click_child, anim, shape_id_map, node_id,
            delay_ms=0, node_type='clickEffect'
        )

    # Sequence prev/next conditions
    prev_cond = _make_sub(seq, 'p:prevCondLst')
    _make_sub(prev_cond, 'p:cond', attrib={'evt': 'onPrev', 'delay': '0'})
    next_cond = _make_sub(seq, 'p:nextCondLst')
    _make_sub(next_cond, 'p:cond', attrib={'evt': 'onNext', 'delay': '0'})

    # Validate before returning
    if not _validate_timing_xml(timing):
        return None

    return timing


def _build_single_animation(parent, anim, shape_id_map, node_id, delay_ms=0, node_type='afterEffect'):
    """
    Build a single animation's XML nodes (inner par + animation behavior).

    Args:
        parent: parent lxml element to append to
        anim: animation dict
        shape_id_map: element_id → shape spId mapping
        node_id: mutable list with [current_id] for incrementing
        delay_ms: start delay in milliseconds
        node_type: 'afterEffect' or 'clickEffect'
    """
    elem_id = anim['element_id']
    anim_type = anim['animation_type']
    duration_ms = max(100, int(anim.get('duration', 0.6) * 1000))
    shape_id = shape_id_map[elem_id]
    preset = ANIMATION_PRESETS[anim_type]

    # Inner par for this animation
    inner_par = _make_sub(parent, 'p:par')
    inner_ctn = _make_sub(inner_par, 'p:cTn', attrib={
        'id': str(node_id[0]),
        'presetID': preset['presetID'],
        'presetClass': preset['presetClass'],
        'presetSubtype': preset['presetSubtype'],
        'fill': 'hold',
        'nodeType': node_type
    })
    node_id[0] += 1

    # Start condition with delay
    inner_st = _make_sub(inner_ctn, 'p:stCondLst')
    _make_sub(inner_st, 'p:cond', attrib={'delay': str(delay_ms)})

    inner_child = _make_sub(inner_ctn, 'p:childTnLst')

    # Animation behavior (set + animEffect)
    if preset['presetClass'] == 'entr':
        _add_entrance_animation(inner_child, node_id[0], shape_id, duration_ms)
    elif preset['presetClass'] == 'exit':
        _add_exit_animation(inner_child, node_id[0], shape_id, duration_ms)
    elif preset['presetClass'] == 'emph':
        _add_emphasis_animation(inner_child, node_id[0], shape_id, duration_ms)

    node_id[0] += 2  # Each animation behavior adds 2 nodes


# ─── Inject into Slide ────────────────────────────────────────

def inject_animations(slide, animations, shape_id_map):
    """
    Inject animation XML into a python-pptx slide.

    Args:
        slide: python-pptx Slide object
        animations (list): Animation data list
        shape_id_map (dict): Maps element_id → shape spId
    """
    timing_xml = build_animation_xml(animations, shape_id_map)
    if timing_xml is None:
        return

    # Remove existing timing element if present
    slide_element = slide._element
    existing = slide_element.find(
        '{http://schemas.openxmlformats.org/presentationml/2006/main}timing'
    )
    if existing is not None:
        slide_element.remove(existing)

    # Append the new timing element
    slide_element.append(timing_xml)


# ─── XML Validation ──────────────────────────────────────────

def _validate_timing_xml(timing_element):
    """
    Validate the timing XML structure has required children.

    Checks:
    - Root is p:timing
    - Has p:tnLst with at least one p:par
    - Main p:cTn has nodeType=tmRoot
    - Sequence p:cTn has nodeType=mainSeq
    - All spid references are integers
    """
    try:
        # Check root tag
        root_tag = timing_element.tag
        if 'timing' not in root_tag:
            return False

        # Check tnLst exists
        tn_lst = timing_element.find(_ns('p:tnLst'))
        if tn_lst is None:
            return False

        # Check main par exists
        main_par = tn_lst.find(_ns('p:par'))
        if main_par is None:
            return False

        # Check tmRoot node
        main_ctn = main_par.find(_ns('p:cTn'))
        if main_ctn is None or main_ctn.get('nodeType') != 'tmRoot':
            return False

        # Check mainSeq exists
        child_lst = main_ctn.find(_ns('p:childTnLst'))
        if child_lst is None:
            return False

        seq = child_lst.find(_ns('p:seq'))
        if seq is None:
            return False

        seq_ctn = seq.find(_ns('p:cTn'))
        if seq_ctn is None or seq_ctn.get('nodeType') != 'mainSeq':
            return False

        # Validate all shape IDs are numeric
        for sp_tgt in timing_element.iter(_ns('p:spTgt')):
            spid = sp_tgt.get('spid')
            if spid is None or not spid.isdigit():
                return False

        return True

    except Exception:
        return False


# ─── Animation Behaviors ─────────────────────────────────────

def _add_entrance_animation(parent, node_id, shape_id, duration_ms):
    """Add entrance animation (set visibility + animEffect)."""
    # Set visibility to visible
    set_elem = _make_sub(parent, 'p:set')
    set_ctn = _make_sub(set_elem, 'p:cBhvr')
    _make_sub(set_ctn, 'p:cTn', attrib={'id': str(node_id), 'dur': '1', 'fill': 'hold'})
    tgt_el = _make_sub(set_ctn, 'p:tgtEl')
    _make_sub(tgt_el, 'p:spTgt', attrib={'spid': str(shape_id)})
    _make_sub(set_ctn, 'p:attrNameLst')
    attr_name = _make_sub(set_ctn.find(_ns('p:attrNameLst')), 'p:attrName')
    attr_name.text = 'style.visibility'
    to_elem = _make_sub(set_elem, 'p:to')
    _make_sub(to_elem, 'p:strVal', attrib={'val': 'visible'})

    # AnimEffect
    anim_effect = _make_sub(parent, 'p:animEffect', attrib={
        'transition': 'in',
        'filter': 'fade'
    })
    effect_ctn = _make_sub(anim_effect, 'p:cBhvr')
    _make_sub(effect_ctn, 'p:cTn', attrib={
        'id': str(node_id + 1),
        'dur': str(duration_ms),
        'fill': 'hold'
    })
    effect_tgt = _make_sub(effect_ctn, 'p:tgtEl')
    _make_sub(effect_tgt, 'p:spTgt', attrib={'spid': str(shape_id)})


def _add_exit_animation(parent, node_id, shape_id, duration_ms):
    """Add exit animation (animEffect out + set invisible)."""
    anim_effect = _make_sub(parent, 'p:animEffect', attrib={
        'transition': 'out',
        'filter': 'fade'
    })
    effect_ctn = _make_sub(anim_effect, 'p:cBhvr')
    _make_sub(effect_ctn, 'p:cTn', attrib={
        'id': str(node_id),
        'dur': str(duration_ms),
        'fill': 'hold'
    })
    effect_tgt = _make_sub(effect_ctn, 'p:tgtEl')
    _make_sub(effect_tgt, 'p:spTgt', attrib={'spid': str(shape_id)})

    # Set visibility to hidden
    set_elem = _make_sub(parent, 'p:set')
    set_ctn = _make_sub(set_elem, 'p:cBhvr')
    _make_sub(set_ctn, 'p:cTn', attrib={'id': str(node_id + 1), 'dur': '1', 'fill': 'hold'})
    tgt_el = _make_sub(set_ctn, 'p:tgtEl')
    _make_sub(tgt_el, 'p:spTgt', attrib={'spid': str(shape_id)})
    _make_sub(set_ctn, 'p:attrNameLst')
    attr_name = _make_sub(set_ctn.find(_ns('p:attrNameLst')), 'p:attrName')
    attr_name.text = 'style.visibility'
    to_elem = _make_sub(set_elem, 'p:to')
    _make_sub(to_elem, 'p:strVal', attrib={'val': 'hidden'})


def _add_emphasis_animation(parent, node_id, shape_id, duration_ms):
    """Add emphasis animation (pulse/spin via animEffect)."""
    anim_effect = _make_sub(parent, 'p:animEffect', attrib={
        'transition': 'in',
        'filter': 'fade'
    })
    effect_ctn = _make_sub(anim_effect, 'p:cBhvr')
    _make_sub(effect_ctn, 'p:cTn', attrib={
        'id': str(node_id),
        'dur': str(duration_ms),
        'fill': 'hold',
        'autoRev': '1',
        'repeatCount': '3000'
    })
    effect_tgt = _make_sub(effect_ctn, 'p:tgtEl')
    _make_sub(effect_tgt, 'p:spTgt', attrib={'spid': str(shape_id)})

    # No-op set for node count consistency
    set_elem = _make_sub(parent, 'p:set')
    set_ctn = _make_sub(set_elem, 'p:cBhvr')
    _make_sub(set_ctn, 'p:cTn', attrib={'id': str(node_id + 1), 'dur': '1', 'fill': 'hold'})
    tgt_el = _make_sub(set_ctn, 'p:tgtEl')
    _make_sub(tgt_el, 'p:spTgt', attrib={'spid': str(shape_id)})


# ─── XML Helpers ──────────────────────────────────────────────

def _ns(tag):
    """Convert prefixed tag to Clark notation."""
    prefix, local = tag.split(':')
    return f'{{{NSMAP[prefix]}}}{local}'


def _make_element(tag, attrib=None):
    """Create an XML element with proper namespace."""
    return etree.Element(_ns(tag), attrib=attrib or {}, nsmap=NSMAP)


def _make_sub(parent, tag, attrib=None):
    """Create and append a sub-element."""
    return etree.SubElement(parent, _ns(tag), attrib=attrib or {})
