import backtrader as bt
from .base import RiskManagedStrategy


class DonchianBreakoutStrategy(RiskManagedStrategy):
    params = dict(
        channel=20,
        exit_channel=10,
        initial_cash=100000.0,
        commission=0.0,
        risk_fraction=0.01,
        atr_period=14,
        atr_mult_stop=2.0,
    )

    def __init__(self):
        super().__init__()
        self.donchian_high = bt.ind.Highest(self.data.high, period=self.p.channel)
        self.donchian_low = bt.ind.Lowest(self.data.low, period=self.p.exit_channel)

    def next(self):
        super().next()
        if not self.position:
            if self.data.close[0] > self.donchian_high[-1]:
                size = self.compute_position_size()
                if size > 0:
                    self.buy(size=size)
        else:
            stop_price = self.data.close[0] - self.p.atr_mult_stop * self.atr[0]
            self.broker.cancel(self.stop_order) if hasattr(self, "stop_order") else None
            self.stop_order = self.sell(exectype=bt.Order.Stop, price=stop_price, size=self.position.size)
            if self.data.close[0] < self.donchian_low[-1]:
                self.close()


