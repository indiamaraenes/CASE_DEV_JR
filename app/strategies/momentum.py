import backtrader as bt
from .base import RiskManagedStrategy


class MomentumStrategy(RiskManagedStrategy):
    params = dict(
        lookback=60,
        quantile=0.7,
        initial_cash=100000.0,
        commission=0.0,
        risk_fraction=0.01,
        atr_period=14,
        atr_mult_stop=2.0,
    )

    def __init__(self):
        super().__init__()
        self.ret = bt.ind.PercentChange(self.data.close, period=self.p.lookback)
        self.threshold = None

    def next(self):
        super().next()
        # approximate rolling quantile via sorted window (simplified)
        if len(self) > self.p.lookback:
            window_vals = [float(self.ret[-i]) for i in range(self.p.lookback)]
            q_idx = int(self.p.quantile * len(window_vals))
            q_val = sorted(window_vals)[q_idx]
        else:
            q_val = 0.0

        if not self.position:
            if float(self.ret[0]) > q_val and float(self.ret[0]) > 0:
                size = self.compute_position_size()
                if size > 0:
                    self.buy(size=size)
        else:
            stop_price = self.data.close[0] - self.p.atr_mult_stop * self.atr[0]
            self.broker.cancel(self.stop_order) if hasattr(self, "stop_order") else None
            self.stop_order = self.sell(exectype=bt.Order.Stop, price=stop_price, size=self.position.size)
            if float(self.ret[0]) < 0:
                self.close()


