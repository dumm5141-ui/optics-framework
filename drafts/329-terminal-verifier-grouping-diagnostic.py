"""Supplemental verifier grouping and CSV-to-locator-dispatch diagnostic."""
import inspect
import pytest
from test_mainframe_recording import Snapshot, screen_for, utils
from test_terminal_csv import CSVRecorder, csv_rows, modules_from_rows
from test_terminal_replay import assert_presence, split_store_as, split_params_by_signature, split_locators


class VerifierGrouping:
    def _group_elements_by_type(self, elements_list: list) -> dict:
        """Group elements by their type (Text, XPath, Image, Class).

        A group's key is the element type the strategies are chosen by, so CSS joins Text (one source
        lookup for both, and OCR skips a selector) while Class keeps its own: only a source's own class
        lookup answers it, and OCR must not read a class name as text on the screen.
        """
        types = {el: utils.determine_element_type(el) for el in elements_list}
        return {
            'Text': [el for el in elements_list if types[el] in ('Text', 'CSS')],
            'XPath': [el for el in elements_list if types[el] == 'XPath'],
            'Image': [el for el in elements_list if types[el] == 'Image'],
            'Class': [el for el in elements_list if types[el] == 'Class'],
        }


@pytest.mark.parametrize('label', [
    'Receipt.png', 'Receipt.JPEG', '/orders/receipt', '(Ready)',
    'css=#confirm', '#done', 'android.ready', 'XCUITest passed',
    'field=Receipt', 'text=Receipt', 'TEXT_ONLY:Receipt', 'region=1,1,2,3',
])
@pytest.mark.parametrize('multiple', [False, True])
def test_literal_goal_reaches_text_group_and_terminal_dispatch(label, multiple):
    recorder = CSVRecorder()
    present = ['text=' + label] + (['pos=2,3'] if multiple else [])
    assert not recorder.add_check(1, present, [], Snapshot(label), terminal=True)
    csv, _ = recorder.csv()
    [(step, tokens)] = modules_from_rows(csv_rows(csv.splitlines()))['recorded']
    assert step == 'Assert Presence'
    rest, stored = split_store_as(tokens)
    assert stored is None
    args, kwargs = split_params_by_signature(assert_presence, rest)
    bound = inspect.signature(assert_presence).bind(*args, **kwargs)
    assert bound.arguments['rule'] == 'all'
    locators = split_locators(bound.arguments['elements'])
    groups = VerifierGrouping()._group_elements_by_type(locators)
    assert groups == {'Text': ['text=' + label] + (['pos=2,3'] if multiple else []),
                      'XPath': [], 'Image': [], 'Class': []}
    screen = screen_for(label)
    assert screen.locate(groups['Text'][0], strict=True) == ['matching literal']
    screen._locate_by_text.assert_called_once_with(label, strict=True)
    screen.field_at.assert_not_called()
    if multiple:
        assert screen.locate(groups['Text'][1], strict=True) == ['wrong field']
        screen.field_at.assert_called_once_with(2, 3)
