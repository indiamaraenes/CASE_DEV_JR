import backtrader as bt


class RiskManagedStrategy(bt.Strategy):
    params = dict(
        initial_cash=100000.0,
        commission=0.0,
        risk_fraction=0.01,  # 1% of total equity at risk per trade
        atr_period=14,
        atr_mult_stop=2.0,
    )

    def __init__(self):
        self.atr = bt.ind.ATR(period=self.p.atr_period)
        self._trades = []
        self._daily = []

    def notify_order(self, order):
        if order.status in [order.Completed]:
            side = "BUY" if order.isbuy() else "SELL"
            self._trades.append(
                dict(
                    datetime=bt.num2date(order.executed.dt),
                    side=side,
                    price=float(order.executed.price),
                    size=float(order.executed.size),
                    commission=float(order.executed.comm),
                )
            )

    def notify_trade(self, trade):
        if trade.isclosed:
            # add pnl to the last trade
            if self._trades:
                self._trades[-1]["pnl"] = float(trade.pnlcomm)

    def next(self):
        # record daily position/equity
        position_size = float(self.position.size)
        cash = float(self.broker.getcash())
        equity = float(self.broker.getvalue())
        self._daily.append(
            dict(datetime=bt.num2date(self.datas[0].datetime[0]), position_size=position_size, cash=cash, equity=equity)
        )

    def compute_position_size(self):
        atr = float(self.atr[0])
        if atr <= 0:
            return 0
        equity = float(self.broker.getvalue())
        risk_cap = self.p.risk_fraction * equity
        stop_distance = self.p.atr_mult_stop * atr
        size = int(risk_cap / stop_distance)  # integer shares
        return max(size, 0)


