"""
tests/test_animations.py
Integration tests for animation XML generation: timeline mapping,
parallel/sequential grouping, overlap detection, and XML validation.
"""
import pytest
from lxml import etree


# ─── Namespace helper ──────────────────────────────────────────
NSMAP = {
    'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
}


def _ns(tag):
    prefix, local = tag.split(':')
    return f'{{{NSMAP[prefix]}}}{local}'


class TestAnimationXMLBuilding:
    """Test build_animation_xml with various timeline configurations."""

    @pytest.fixture
    def build_xml(self, app):
        """Import build function within app context."""
        with app.app_context():
            from services.animation_xml import build_animation_xml
            return build_animation_xml

    def test_single_animation(self, build_xml):
        anims = [{
            'element_id': 'title_1',
            'animation_type': 'fadeIn',
            'trigger': 'auto',
            'start_time': 0.0,
            'duration': 0.6
        }]
        shape_map = {'title_1': 4}
        xml = build_xml(anims, shape_map)

        assert xml is not None
        assert 'timing' in xml.tag

        # Should have mainSeq
        main_seq = xml.find(f'.//{_ns("p:seq")}')
        assert main_seq is not None

    def test_sequential_animations(self, build_xml):
        """Non-overlapping animations → separate sequential groups."""
        anims = [
            {'element_id': 'a', 'animation_type': 'fadeIn', 'trigger': 'auto', 'start_time': 0.0, 'duration': 0.5},
            {'element_id': 'b', 'animation_type': 'slideUp', 'trigger': 'auto', 'start_time': 1.0, 'duration': 0.5},
        ]
        shape_map = {'a': 4, 'b': 5}
        xml = build_xml(anims, shape_map)

        assert xml is not None
        # Should have 2 sequential groups (each as p:par under mainSeq)
        seq_ctn = xml.find(f'.//{_ns("p:seq")}/{_ns("p:cTn")}')
        child_lst = seq_ctn.find(_ns('p:childTnLst'))
        top_pars = child_lst.findall(_ns('p:par'))
        assert len(top_pars) == 2

    def test_overlapping_parallel_group(self, build_xml):
        """Overlapping animations → grouped into single parallel container."""
        anims = [
            {'element_id': 'a', 'animation_type': 'fadeIn', 'trigger': 'auto', 'start_time': 0.0, 'duration': 0.8},
            {'element_id': 'b', 'animation_type': 'slideUp', 'trigger': 'auto', 'start_time': 0.3, 'duration': 0.6},
        ]
        shape_map = {'a': 4, 'b': 5}
        xml = build_xml(anims, shape_map)

        assert xml is not None
        # Should have 1 top-level group (parallel)
        seq_ctn = xml.find(f'.//{_ns("p:seq")}/{_ns("p:cTn")}')
        child_lst = seq_ctn.find(_ns('p:childTnLst'))
        top_pars = child_lst.findall(_ns('p:par'))
        assert len(top_pars) == 1

        # Inside that group, there should be 2 inner animations
        group_ctn = top_pars[0].find(_ns('p:cTn'))
        group_child = group_ctn.find(_ns('p:childTnLst'))
        inner_pars = group_child.findall(_ns('p:par'))
        assert len(inner_pars) == 2

    def test_mixed_parallel_sequential(self, build_xml):
        """A overlaps B, C is separate → 2 groups (PAR + SEQ)."""
        anims = [
            {'element_id': 'a', 'animation_type': 'fadeIn', 'trigger': 'auto', 'start_time': 0.0, 'duration': 0.6},
            {'element_id': 'b', 'animation_type': 'slideUp', 'trigger': 'auto', 'start_time': 0.3, 'duration': 0.6},
            {'element_id': 'c', 'animation_type': 'scaleIn', 'trigger': 'auto', 'start_time': 1.5, 'duration': 0.5},
        ]
        shape_map = {'a': 4, 'b': 5, 'c': 6}
        xml = build_xml(anims, shape_map)

        seq_ctn = xml.find(f'.//{_ns("p:seq")}/{_ns("p:cTn")}')
        child_lst = seq_ctn.find(_ns('p:childTnLst'))
        top_pars = child_lst.findall(_ns('p:par'))
        assert len(top_pars) == 2  # One parallel group + one sequential

    def test_click_trigger_separated(self, build_xml):
        """Click-triggered anims get evt='onClick' condition."""
        anims = [
            {'element_id': 'a', 'animation_type': 'fadeIn', 'trigger': 'auto', 'start_time': 0.0, 'duration': 0.5},
            {'element_id': 'b', 'animation_type': 'slideUp', 'trigger': 'click', 'start_time': 0.0, 'duration': 0.5},
        ]
        shape_map = {'a': 4, 'b': 5}
        xml = build_xml(anims, shape_map)

        # Find all stCondLst conditions
        conditions = xml.findall(f'.//{_ns("p:cond")}')
        click_conds = [c for c in conditions if c.get('evt') == 'onClick']
        assert len(click_conds) >= 1

    def test_duration_converted_to_ms(self, build_xml):
        """Duration in seconds → milliseconds in XML."""
        anims = [{
            'element_id': 'a',
            'animation_type': 'fadeIn',
            'trigger': 'auto',
            'start_time': 0.0,
            'duration': 1.2
        }]
        shape_map = {'a': 4}
        xml = build_xml(anims, shape_map)

        # Find inner cTn with dur attribute (not the root ones)
        all_ctns = xml.findall(f'.//{_ns("p:cTn")}')
        dur_values = [c.get('dur') for c in all_ctns if c.get('dur') and c.get('dur') != 'indefinite']
        assert '1200' in dur_values

    def test_empty_animations_returns_none(self, build_xml):
        xml = build_xml([], {})
        assert xml is None

    def test_unknown_shape_id_skipped(self, build_xml):
        anims = [{
            'element_id': 'nonexistent',
            'animation_type': 'fadeIn',
            'trigger': 'auto',
            'start_time': 0,
            'duration': 0.5
        }]
        xml = build_xml(anims, {'other': 4})
        assert xml is None

    def test_unknown_animation_type_skipped(self, build_xml):
        anims = [{
            'element_id': 'a',
            'animation_type': 'unknownAnimation',
            'trigger': 'auto',
            'start_time': 0,
            'duration': 0.5
        }]
        xml = build_xml(anims, {'a': 4})
        assert xml is None

    def test_multiple_anims_per_element(self, build_xml):
        """Same element, two different animations."""
        anims = [
            {'element_id': 'a', 'animation_type': 'fadeIn', 'trigger': 'auto', 'start_time': 0.0, 'duration': 0.5},
            {'element_id': 'a', 'animation_type': 'pulse', 'trigger': 'auto', 'start_time': 1.0, 'duration': 0.4},
        ]
        shape_map = {'a': 4}
        xml = build_xml(anims, shape_map)

        assert xml is not None
        # Both should reference spid=4
        sp_tgts = xml.findall(f'.//{_ns("p:spTgt")}')
        spids = [s.get('spid') for s in sp_tgts]
        assert spids.count('4') >= 2


class TestXMLValidation:
    """Test XML structure validation."""

    @pytest.fixture
    def validate_fn(self, app):
        with app.app_context():
            from services.animation_xml import _validate_timing_xml
            return _validate_timing_xml

    @pytest.fixture
    def build_xml(self, app):
        with app.app_context():
            from services.animation_xml import build_animation_xml
            return build_animation_xml

    def test_valid_xml_passes(self, build_xml, validate_fn):
        anims = [{
            'element_id': 'a',
            'animation_type': 'fadeIn',
            'trigger': 'auto',
            'start_time': 0.0,
            'duration': 0.5
        }]
        xml = build_xml(anims, {'a': 4})
        assert validate_fn(xml) is True

    def test_all_spids_are_numeric(self, build_xml):
        anims = [
            {'element_id': 'x', 'animation_type': 'fadeIn', 'trigger': 'auto', 'start_time': 0.0, 'duration': 0.5},
            {'element_id': 'y', 'animation_type': 'slideUp', 'trigger': 'auto', 'start_time': 0.5, 'duration': 0.5},
        ]
        xml = build_xml(anims, {'x': 10, 'y': 20})
        sp_tgts = xml.findall(f'.//{_ns("p:spTgt")}')
        for sp in sp_tgts:
            assert sp.get('spid').isdigit()

    def test_node_ids_are_unique(self, build_xml):
        """All cTn id attributes must be unique."""
        anims = [
            {'element_id': 'a', 'animation_type': 'fadeIn', 'trigger': 'auto', 'start_time': 0.0, 'duration': 0.5},
            {'element_id': 'b', 'animation_type': 'slideUp', 'trigger': 'auto', 'start_time': 0.3, 'duration': 0.5},
            {'element_id': 'c', 'animation_type': 'scaleIn', 'trigger': 'auto', 'start_time': 1.0, 'duration': 0.5},
        ]
        xml = build_xml(anims, {'a': 4, 'b': 5, 'c': 6})
        all_ctns = xml.findall(f'.//{_ns("p:cTn")}')
        ids = [c.get('id') for c in all_ctns if c.get('id')]
        assert len(ids) == len(set(ids)), f'Duplicate cTn IDs: {ids}'


class TestAnimationPresets:
    """Test all preset types produce valid XML."""

    @pytest.fixture
    def build_xml(self, app):
        with app.app_context():
            from services.animation_xml import build_animation_xml
            return build_animation_xml

    @pytest.mark.parametrize('anim_type,preset_class', [
        ('fadeIn', 'entr'),
        ('fadeOut', 'exit'),
        ('slideUp', 'entr'),
        ('slideDown', 'entr'),
        ('slideLeft', 'entr'),
        ('slideRight', 'entr'),
        ('scaleIn', 'entr'),
        ('scaleOut', 'exit'),
        ('pulse', 'emph'),
        ('bounce', 'entr'),
        ('spin', 'emph'),
    ])
    def test_preset_generates_valid_xml(self, build_xml, anim_type, preset_class):
        anims = [{
            'element_id': 'el',
            'animation_type': anim_type,
            'trigger': 'auto',
            'start_time': 0.0,
            'duration': 0.5
        }]
        xml = build_xml(anims, {'el': 4})
        assert xml is not None

        # Check presetClass matches
        ctns = xml.findall(f'.//{_ns("p:cTn")}')
        preset_classes = [c.get('presetClass') for c in ctns if c.get('presetClass')]
        assert preset_class in preset_classes
