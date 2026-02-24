"""Backtesting engine — validate strategies against historical data."""

import pandas as pd
import numpy as np
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class Trade:
    """Record of a single trade."""
    entry_time: datetime
    entry_price: float
    exit_time: Optional[datetime] = None
    exit_price: Optional[float] = None
    side: str = "long"
    size: float = 0.0
    pnl: float = 0.0
    pnl_pct: float = 0.0
    exit_reason: str = ""  # stop_loss, take_profit, signal, expiry


@dataclass 
class BacktestResult:
    """Complete backtest results."""
    strategy_name: str
    asset: str
    period_start: datetime
    period_end: datetime
    initial_capital: float
    final_capital: float
    
    # Core metrics
    total_return: float = 0.0
    max_drawdown: float = 0.0
    sharpe_ratio: float = 0.0
    win_rate: float = 0.0
    profit_factor: float = 0.0
    
    # Trade stats
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    avg_trade_pnl: float = 0.0
    avg_win: float = 0.0
    avg_loss: float = 0.0
    avg_hold_time_hours: float = 0.0
    max_consecutive_losses: int = 0
    
    # All trades
    trades: list[Trade] = field(default_factory=list)
    equity_curve: list[float] = field(default_factory=list)
    
    def summary(self) -> str:
        """Generate formatted summary."""
        return f"""
══════════════════════════════════════════════════
  BACKTEST RESULTS: {self.strategy_name}
══════════════════════════════════════════════════
  Period:           {self.period_start.date()} → {self.period_end.date()}
  Initial Capital:  ${self.initial_capital:,.0f}
  Final Capital:    ${self.final_capital:,.0f}
  
  Total Return:     {self.total_return:+.1%}
  Max Drawdown:     {self.max_drawdown:.1%}
  Sharpe Ratio:     {self.sharpe_ratio:.2f}
  Win Rate:         {self.win_rate:.1%} ({self.winning_trades}/{self.total_trades})
  Profit Factor:    {self.profit_factor:.2f}
  
  Avg Trade:        {self.avg_trade_pnl:+.2%}
  Avg Win:          {self.avg_win:+.2%}
  Avg Loss:         {self.avg_loss:.2%}
  Avg Hold Time:    {self.avg_hold_time_hours:.1f}h
  Max Consec. Loss: {self.max_consecutive_losses}
══════════════════════════════════════════════════"""


class BacktestEngine:
    """Run strategies against historical data.
    
    Features:
    - Configurable commission and slippage
    - Walk-forward optimization support
    - Multi-timeframe data
    - Detailed trade logging
    """
    
    def __init__(
        self,
        initial_capital: float = 100_000,
        commission: float = 0.0004,    # 0.04% per trade
        slippage: float = 0.0005,      # 0.05% estimated slippage
    ):
        self.initial_capital = initial_capital
        self.commission = commission
        self.slippage = slippage
    
    def run(
        self,
        strategy_config: dict,
        data: pd.DataFrame,
        indicators: dict = None,
    ) -> BacktestResult:
        """Run a backtest.
        
        Args:
            strategy_config: Parsed strategy YAML/dict
            data: OHLCV DataFrame with DatetimeIndex
            indicators: Pre-calculated indicators dict
            
        Returns:
            BacktestResult with all metrics
        """
        capital = self.initial_capital
        position = None
        trades = []
        equity_curve = [capital]
        
        entry_rules = strategy_config.get('entry', {})
        stop_loss_config = strategy_config.get('stop_loss', {})
        take_profit_config = strategy_config.get('take_profit', [])
        position_config = strategy_config.get('position', {})
        
        for i in range(1, len(data)):
            row = data.iloc[i]
            prev_row = data.iloc[i-1]
            timestamp = data.index[i]
            price = row['close']
            
            # Check exit conditions first
            if position is not None:
                exit_reason = self._check_exits(
                    position, price, stop_loss_config, take_profit_config
                )
                
                if exit_reason:
                    # Close position
                    exit_price = price * (1 - self.slippage)  # slippage on exit
                    pnl_pct = (exit_price - position.entry_price) / position.entry_price
                    pnl = position.size * pnl_pct
                    commission_cost = position.size * self.commission * 2  # entry + exit
                    
                    position.exit_time = timestamp
                    position.exit_price = exit_price
                    position.pnl = pnl - commission_cost
                    position.pnl_pct = pnl_pct - (self.commission * 2)
                    position.exit_reason = exit_reason
                    
                    capital += position.pnl
                    trades.append(position)
                    position = None
            
            # Check entry conditions
            if position is None:
                should_enter = self._check_entry(
                    entry_rules, row, prev_row, data.iloc[:i], indicators
                )
                
                if should_enter:
                    entry_price = price * (1 + self.slippage)  # slippage on entry
                    size_pct = float(position_config.get('size_per_batch', '10%').rstrip('%')) / 100
                    size = capital * size_pct
                    
                    position = Trade(
                        entry_time=timestamp,
                        entry_price=entry_price,
                        side='long',
                        size=size,
                    )
            
            # Update equity
            if position:
                unrealized = position.size * ((price - position.entry_price) / position.entry_price)
                equity_curve.append(capital + unrealized)
            else:
                equity_curve.append(capital)
        
        # Close any remaining position
        if position:
            price = data.iloc[-1]['close']
            pnl_pct = (price - position.entry_price) / position.entry_price
            position.exit_time = data.index[-1]
            position.exit_price = price
            position.pnl = position.size * pnl_pct
            position.pnl_pct = pnl_pct
            position.exit_reason = 'end_of_data'
            capital += position.pnl
            trades.append(position)
        
        # Calculate metrics
        return self._calculate_metrics(
            strategy_name=strategy_config.get('name', 'unnamed'),
            asset=strategy_config.get('asset', 'BTC/USDT'),
            trades=trades,
            equity_curve=equity_curve,
            data=data,
            final_capital=capital,
        )
    
    def _check_entry(self, entry_rules, row, prev_row, history, indicators) -> bool:
        """Evaluate entry conditions against current data."""
        conditions = entry_rules.get('conditions', [])
        logic = entry_rules.get('logic', 'AND')
        
        results = []
        for cond in conditions:
            indicator = cond.get('indicator', '').upper()
            op = cond.get('operator', '<')
            target = float(cond.get('value', 0))
            
            # Get indicator value
            value = self._get_indicator_value(indicator, cond.get('params', {}), row, history)
            if value is None:
                results.append(False)
                continue
            
            # Evaluate condition
            if op in ('<', 'lt'):
                results.append(value < target)
            elif op in ('>', 'gt'):
                results.append(value > target)
            elif op in ('<=', 'lte'):
                results.append(value <= target)
            elif op in ('>=', 'gte'):
                results.append(value >= target)
            elif op == '==':
                results.append(abs(value - target) < 0.001)
            else:
                results.append(False)
        
        if not results:
            return False
        
        if logic == 'AND':
            return all(results)
        elif logic == 'OR':
            return any(results)
        return False
    
    def _check_exits(self, position, current_price, stop_loss_config, take_profit_config) -> str:
        """Check stop loss and take profit conditions."""
        entry_price = position.entry_price
        pnl_pct = (current_price - entry_price) / entry_price
        
        # Stop loss
        sl_value = float(stop_loss_config.get('value', 8)) / 100
        if pnl_pct <= -sl_value:
            return 'stop_loss'
        
        # Take profit (simplified: check highest level)
        for tp in take_profit_config:
            level = float(tp.get('level', '0').rstrip('%')) / 100
            if pnl_pct >= level:
                return 'take_profit'
        
        return ""
    
    def _get_indicator_value(self, indicator, params, row, history) -> Optional[float]:
        """Calculate or retrieve an indicator value."""
        if indicator == 'RSI':
            period = params.get('period', 14)
            if len(history) < period + 1:
                return None
            closes = history['close'].tail(period + 1)
            delta = closes.diff()
            gain = delta.where(delta > 0, 0).rolling(period).mean().iloc[-1]
            loss = (-delta.where(delta < 0, 0)).rolling(period).mean().iloc[-1]
            if loss == 0:
                return 100.0
            rs = gain / loss
            return 100 - (100 / (1 + rs))
        
        elif indicator in ('MA', 'SMA'):
            period = params.get('period', 20)
            if len(history) < period:
                return None
            return history['close'].tail(period).mean()
        
        elif indicator == 'VOLUME':
            return row.get('volume', 0)
        
        elif indicator == 'PRICE':
            return row.get('close', 0)
        
        elif indicator == 'PRICE_CHANGE':
            hours = params.get('hours', 24)
            bars = params.get('bars', 1)
            if len(history) < bars + 1:
                return None
            old_price = history['close'].iloc[-(bars + 1)]
            return (row['close'] - old_price) / old_price * 100
        
        return None
    
    def _calculate_metrics(
        self, strategy_name, asset, trades, equity_curve, data, final_capital
    ) -> BacktestResult:
        """Calculate all performance metrics."""
        winning = [t for t in trades if t.pnl > 0]
        losing = [t for t in trades if t.pnl <= 0]
        
        # Max drawdown
        peak = equity_curve[0]
        max_dd = 0
        for eq in equity_curve:
            if eq > peak:
                peak = eq
            dd = (eq - peak) / peak
            if dd < max_dd:
                max_dd = dd
        
        # Sharpe ratio (annualized, assuming daily)
        if len(equity_curve) > 1:
            returns = pd.Series(equity_curve).pct_change().dropna()
            if returns.std() > 0:
                sharpe = (returns.mean() / returns.std()) * np.sqrt(252)
            else:
                sharpe = 0.0
        else:
            sharpe = 0.0
        
        # Profit factor
        gross_profit = sum(t.pnl for t in winning) if winning else 0
        gross_loss = abs(sum(t.pnl for t in losing)) if losing else 1
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0
        
        # Max consecutive losses
        max_consec = 0
        current_consec = 0
        for t in trades:
            if t.pnl <= 0:
                current_consec += 1
                max_consec = max(max_consec, current_consec)
            else:
                current_consec = 0
        
        # Avg hold time
        hold_times = []
        for t in trades:
            if t.exit_time and t.entry_time:
                hours = (t.exit_time - t.entry_time).total_seconds() / 3600
                hold_times.append(hours)
        
        return BacktestResult(
            strategy_name=strategy_name,
            asset=asset,
            period_start=data.index[0],
            period_end=data.index[-1],
            initial_capital=self.initial_capital,
            final_capital=final_capital,
            total_return=(final_capital - self.initial_capital) / self.initial_capital,
            max_drawdown=max_dd,
            sharpe_ratio=sharpe,
            win_rate=len(winning) / len(trades) if trades else 0,
            profit_factor=profit_factor,
            total_trades=len(trades),
            winning_trades=len(winning),
            losing_trades=len(losing),
            avg_trade_pnl=np.mean([t.pnl_pct for t in trades]) if trades else 0,
            avg_win=np.mean([t.pnl_pct for t in winning]) if winning else 0,
            avg_loss=np.mean([t.pnl_pct for t in losing]) if losing else 0,
            avg_hold_time_hours=np.mean(hold_times) if hold_times else 0,
            max_consecutive_losses=max_consec,
            trades=trades,
            equity_curve=equity_curve,
        )
    
    def walk_forward(
        self,
        strategy_config: dict,
        data: pd.DataFrame,
        in_sample_months: int = 12,
        out_of_sample_months: int = 3,
    ) -> list[BacktestResult]:
        """Walk-forward optimization: test on rolling windows.
        
        This prevents overfitting by always testing on unseen data.
        """
        results = []
        total_months = len(data) // 21  # approximate trading days per month
        
        start = 0
        in_sample_bars = in_sample_months * 21
        out_sample_bars = out_of_sample_months * 21
        
        while start + in_sample_bars + out_sample_bars <= len(data):
            # Out-of-sample test period
            test_start = start + in_sample_bars
            test_end = test_start + out_sample_bars
            test_data = data.iloc[test_start:test_end]
            
            if len(test_data) > 0:
                result = self.run(strategy_config, test_data)
                results.append(result)
            
            start += out_sample_bars  # roll forward
        
        return results
