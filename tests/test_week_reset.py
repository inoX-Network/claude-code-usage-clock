"""A weekly reset keeps the end of the week: the lower value must still arrive, and no idle session brings the old
one back."""
import pytest

import _usage

NOW = 1798146720.0
OLD5, NEW5, WEEK = NOW + 600, NOW + 18000, NOW + 300000


def block(used, resets_at):
    return {'used_percentage': used, 'resets_at': resets_at}


def report(five, week):
    return {'rate_limits': {'five_hour': five, 'seven_day': week}}


def week_after(old, status_input, now=NOW):
    return _usage.merge(old, status_input, now)['seven_day']['used_percentage']


BEFORE = {'five_hour': block(46, OLD5), 'seven_day': block(75, WEEK)}
AFTER = {'five_hour': block(0, NEW5), 'seven_day': block(0, WEEK)}


def test_a_new_five_hour_window_brings_the_lower_weekly_value():
    assert week_after(BEFORE, report(block(0, NEW5), block(0, WEEK))) == 0


@pytest.mark.parametrize('five', [block(46, OLD5), block(46, NOW - 60), None, {}, {'used_percentage': 3}, 'x'],
                         ids=['earlier window', 'expired window', 'none', 'empty', 'no end', 'not a dict'])
def test_an_idle_session_cannot_bring_the_old_weekly_value_back(five):
    assert week_after(AFTER, report(five, block(75, WEEK))) == 0


def test_a_stale_value_leaves_with_the_next_five_hour_window():
    stuck = {'five_hour': block(5, NEW5), 'seven_day': block(75, WEEK)}
    later = NEW5 + 60
    assert week_after(stuck, report(block(1, later + 18000), block(2, WEEK)), later) == 2


def test_an_idle_session_first_after_the_file_is_new_does_not_win():
    first = _usage.merge({}, report(None, block(75, WEEK)), NOW)
    assert first['seven_day']['used_percentage'] == 75
    assert week_after(first, report(block(1, NEW5), block(2, WEEK))) == 2


def test_the_higher_value_still_wins_within_one_five_hour_window():
    assert week_after(AFTER, report(block(3, NEW5), block(4, WEEK))) == 4
    ahead = {'five_hour': block(9, NEW5), 'seven_day': block(8, WEEK)}
    assert week_after(ahead, report(block(3, NEW5 + 5), block(4, WEEK))) == 8


def test_without_any_five_hour_window_the_higher_value_wins():
    old = {'five_hour': None, 'seven_day': block(10, WEEK)}
    assert week_after(old, report(None, block(12, WEEK))) == 12
    assert week_after(old, report(None, block(9, WEEK))) == 10


@pytest.mark.parametrize('week', [None, {}, block(5, NOW - 1)], ids=['none', 'empty', 'expired'])
def test_a_fresh_session_without_a_weekly_value_keeps_the_stored_one(week):
    assert week_after(BEFORE, report(block(0, NEW5), week)) == 75


def test_an_expired_stored_week_gives_way_to_any_valid_one():
    old = {'five_hour': block(0, NEW5), 'seven_day': block(75, NOW - 1)}
    assert week_after(old, report(None, block(3, WEEK))) == 3
