from . import clamp, is_adult, mean


def test_below():
    assert clamp(-1, 0, 10) == 0


def test_low():
    assert clamp(0, 0, 10) == 0


def test_inside():
    assert clamp(5, 0, 10) == 5


def test_high():
    assert clamp(10, 0, 10) == 10


def test_above():
    assert clamp(11, 0, 10) == 10


def test_three():
    assert mean([1, 2, 3]) == 2


def test_one():
    assert mean([4]) == 4


def test_adult():
    assert is_adult(30) is True


def test_child():
    assert is_adult(5) is False
