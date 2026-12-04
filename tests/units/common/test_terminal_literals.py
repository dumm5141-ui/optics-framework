"""Terminal recording must never replay a verified label as a variable."""
import pytest

from optics_framework.common.agent_core import Recorder
from optics_framework.common.screen_snapshot import Row, Snapshot


def assert_presence(elements: str, timeout_str: str = '30', rule: str = 'any',
                    event_name: str | None = None, fail: bool | str = True):
    """Signature of the replay keyword, without starting a driver."""


def record(labels, existing=None, *, terminal=True):
    rows = tuple(Row(f'e{i}', label, 'Text', ()) for i, label in enumerate(labels, 1))
    recorder = Recorder({'assert_presence': assert_presence}, existing)
    notes = recorder.add_check(1, labels, [], Snapshot(rows, 'test', rows), terminal=terminal)
    return recorder.steps, notes


@pytest.mark.parametrize('label', ['${total}', 'Receipt ${total}', '$${total}',
                                  'rule=${total}', '$${}', '${unclosed', '${unknown}'])
def test_terminal_variable_syntax_requires_manual_assertion(label):
    steps, notes = record([label], {'total': ['wrong']})
    assert steps == []
    assert any('variable syntax' in note for note in notes)


def test_terminal_safe_labels_still_recorded():
    assert record(['Receipt ready', 'Order saved']) == (
        [('assert_presence', ['Receipt ready|Order saved', 'rule=all'])], [])


def test_terminal_mixed_labels_keep_safe_check_and_note_omission():
    steps, notes = record(['Receipt ready', '${total}'], {'total': ['wrong']})
    assert steps == [('assert_presence', ['Receipt ready', 'rule=all'])]
    assert any('variable syntax' in note for note in notes)


def test_nonterminal_recording_unchanged():
    assert record(['${total}'], {'total': ['wrong']}, terminal=False) == (
        [('assert_presence', ['${total}', 'rule=all'])], [])
