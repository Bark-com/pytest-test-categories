"""A node ID must stay usable as a node ID.

The size label is appended to `item._nodeid` during collection. A node ID is
pytest's address for a test, not a display string, so anything keyed on it is
handed an address that no longer resolves:

- `pytest '<nodeid>'` no longer selects the test
- `--last-failed` and the cache record an ID that cannot be re-run
- coverage.py's dynamic contexts, xdist scheduling and junit-xml all record the
  decorated form
- any plugin reading `item.nodeid` sees a value pytest itself will not accept

The label is wanted in the terminal, and that is a display concern. Keeping it
out of the ID costs nothing and stops every consumer being handed a broken
address.
"""

from __future__ import annotations

import pytest

SIZED_TESTS = """
import pytest

@pytest.mark.small
def test_marked_small():
    assert True

@pytest.mark.medium
def test_marked_medium():
    assert True
"""


@pytest.fixture
def sized_test_file(pytester: pytest.Pytester) -> pytest.Pytester:
    pytester.makepyfile(test_sized=SIZED_TESTS)
    return pytester


class DescribeCollectedNodeIds:
    @pytest.mark.medium
    def it_reports_a_node_id_without_a_size_label(self, sized_test_file: pytest.Pytester) -> None:
        result = sized_test_file.runpytest_subprocess('--collect-only', '-q')
        collected = [line for line in result.outlines if 'test_marked_small' in line]
        assert collected
        assert all('[SMALL]' not in line for line in collected)

    @pytest.mark.medium
    def it_can_re_run_a_test_by_the_node_id_it_reported(self, sized_test_file: pytest.Pytester) -> None:
        """The round trip: whatever pytest prints, pytest must accept back."""
        collect = sized_test_file.runpytest_subprocess('--collect-only', '-q')
        node_id = next(line.strip() for line in collect.outlines if 'test_marked_small' in line)

        rerun = sized_test_file.runpytest(node_id)

        rerun.assert_outcomes(passed=1)


class DescribeTerminalOutput:
    @pytest.mark.medium
    def it_still_shows_the_size_label(self, sized_test_file: pytest.Pytester) -> None:
        result = sized_test_file.runpytest('-v')
        assert any('[SMALL]' in line and 'test_marked_small' in line for line in result.outlines)

    @pytest.mark.medium
    def it_shows_the_label_matching_each_test_size(self, sized_test_file: pytest.Pytester) -> None:
        result = sized_test_file.runpytest('-v')
        assert any('[MEDIUM]' in line and 'test_marked_medium' in line for line in result.outlines)


class DescribeTheDistributionSummary:
    @pytest.mark.medium
    def it_still_counts_every_sized_test(self, sized_test_file: pytest.Pytester) -> None:
        result = sized_test_file.runpytest()
        assert any('Small' in line and '1 test' in line for line in result.outlines)
