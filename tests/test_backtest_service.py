import pytest

from app.services.backtest_service import _select_strategy
from app.strategies.sma_cross import SmaCrossStrategy
from app.strategies.donchian import DonchianBreakoutStrategy
from app.strategies.momentum import MomentumStrategy


@pytest.mark.parametrize(
    "stype,cls",
    [
        ("sma_cross", SmaCrossStrategy),
        ("donchian", DonchianBreakoutStrategy),
        ("momentum", MomentumStrategy),
    ],
)
def test_select_strategy_valid(stype, cls):
    assert _select_strategy(stype) is cls


def test_select_strategy_invalid():
    with pytest.raises(ValueError):
        _select_strategy("unknown")

