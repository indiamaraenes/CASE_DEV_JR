import backtrader as bt
from .base import RiskManagedStrategy


class SmaCrossStrategy(RiskManagedStrategy):
    params = dict(
        fast=50,
        slow=200,
        initial_cash=100000.0,
        commission=0.0,
        risk_fraction=0.01,
        atr_period=14,
        atr_mult_stop=2.0,
    )

    def __init__(self):
        super().__init__()
        self.sma_fast = bt.ind.SMA(period=self.p.fast)
        self.sma_slow = bt.ind.SMA(period=self.p.slow)
        self.cross = bt.ind.CrossOver(self.sma_fast, self.sma_slow)

    def next(self):
        super().next()
        if not self.position:
            if self.cross > 0:
                size = self.compute_position_size()
                if size > 0:
                    self.buy(size=size)
        else:
            # set stop based on ATR
            stop_price = self.data.close[0] - self.p.atr_mult_stop * self.atr[0]
            self.broker.cancel(self.stop_order) if hasattr(self, "stop_order") else None
            self.stop_order = self.sell(exectype=bt.Order.Stop, price=stop_price, size=self.position.size)
            if self.cross < 0:
                self.close()


