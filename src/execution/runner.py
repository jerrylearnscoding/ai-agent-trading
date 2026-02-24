"""Live/Paper execution runner with circuit breakers."""

import time
import logging
from datetime import datetime, timedelta
from typing import Optional
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class CircuitBreakers:
    """Safety limits that halt trading when breached."""
    max_daily_loss: float = -0.03        # -3% daily
    max_weekly_loss: float = -0.07       # -7% weekly
    max_drawdown: float = -0.15          # -15% total
    max_consecutive_losses: int = 5
    max_position_size: float = 0.10      # 10% per trade
    
    # State tracking
    daily_pnl: float = 0.0
    weekly_pnl: float = 0.0
    total_pnl: float = 0.0
    peak_equity: float = 0.0
    consecutive_losses: int = 0
    halted: bool = False
    halt_reason: str = ""
    
    def check(self, equity: float) -> bool:
        """Check all circuit breakers. Returns True if trading should halt."""
        # Update peak
        if equity > self.peak_equity:
            self.peak_equity = equity
        
        # Max drawdown
        drawdown = (equity - self.peak_equity) / self.peak_equity
        if drawdown <= self.max_drawdown:
            self.halted = True
            self.halt_reason = f"Max drawdown breached: {drawdown:.1%}"
            return True
        
        # Daily loss
        if self.daily_pnl <= self.max_daily_loss:
            self.halted = True
            self.halt_reason = f"Max daily loss breached: {self.daily_pnl:.1%}"
            return True
        
        # Weekly loss
        if self.weekly_pnl <= self.max_weekly_loss:
            self.halted = True
            self.halt_reason = f"Max weekly loss breached: {self.weekly_pnl:.1%}"
            return True
        
        # Consecutive losses
        if self.consecutive_losses >= self.max_consecutive_losses:
            self.halted = True
            self.halt_reason = f"Max consecutive losses: {self.consecutive_losses}"
            return True
        
        return False
    
    def record_trade(self, pnl_pct: float):
        """Record a completed trade."""
        self.daily_pnl += pnl_pct
        self.weekly_pnl += pnl_pct
        self.total_pnl += pnl_pct
        
        if pnl_pct < 0:
            self.consecutive_losses += 1
        else:
            self.consecutive_losses = 0
    
    def reset_daily(self):
        self.daily_pnl = 0.0
    
    def reset_weekly(self):
        self.weekly_pnl = 0.0


class ExecutionRunner:
    """Main execution loop for paper and live trading.
    
    Modes:
    - paper: Execute against live data with simulated orders
    - live: Execute real orders via exchange API
    """
    
    def __init__(
        self,
        strategy_config: dict,
        market_feed,
        mode: str = 'paper',
        initial_capital: float = 100_000,
        exchange=None,
    ):
        self.strategy = strategy_config
        self.market = market_feed
        self.mode = mode
        self.capital = initial_capital
        self.exchange = exchange
        
        self.circuit_breakers = CircuitBreakers(
            max_daily_loss=strategy_config.get('max_daily_loss', -0.03),
            max_drawdown=strategy_config.get('max_drawdown', -0.15),
            max_consecutive_losses=strategy_config.get('max_consecutive_losses', 5),
            peak_equity=initial_capital,
        )
        
        self.position = None
        self.trades_log = []
        self.running = False
        
        logger.info(f"ExecutionRunner initialized | mode={mode} | capital=${initial_capital:,.0f}")
    
    def start(self, interval_seconds: int = 60):
        """Start the execution loop.
        
        Args:
            interval_seconds: How often to check signals (default: 60s)
        """
        self.running = True
        asset = self.strategy.get('asset', 'BTC/USDT')
        
        logger.info(f"Starting {self.mode} execution for {asset}")
        logger.info(f"Checking every {interval_seconds}s")
        
        last_daily_reset = datetime.now().date()
        last_weekly_reset = datetime.now().isocalendar()[1]
        
        while self.running:
            try:
                now = datetime.now()
                
                # Daily/weekly resets
                if now.date() != last_daily_reset:
                    self.circuit_breakers.reset_daily()
                    last_daily_reset = now.date()
                
                if now.isocalendar()[1] != last_weekly_reset:
                    self.circuit_breakers.reset_weekly()
                    last_weekly_reset = now.isocalendar()[1]
                
                # Check circuit breakers
                if self.circuit_breakers.check(self.capital):
                    logger.warning(f"🚨 CIRCUIT BREAKER: {self.circuit_breakers.halt_reason}")
                    self._send_alert(f"🚨 Trading halted: {self.circuit_breakers.halt_reason}")
                    self.running = False
                    break
                
                # Get current price
                price = self.market.get_latest_price(asset)
                
                # Check exits
                if self.position:
                    self._check_and_exit(price, now)
                
                # Check entries
                if not self.position:
                    self._check_and_enter(price, now)
                
                time.sleep(interval_seconds)
                
            except KeyboardInterrupt:
                logger.info("Execution stopped by user")
                self.running = False
            except Exception as e:
                logger.error(f"Execution error: {e}")
                time.sleep(interval_seconds)
    
    def stop(self):
        """Stop the execution loop."""
        self.running = False
        logger.info("Execution stopped")
    
    def _check_and_enter(self, price: float, timestamp: datetime):
        """Check entry conditions and open position if met."""
        # Simplified: delegate to strategy evaluator
        # In production, this would evaluate all conditions from the strategy YAML
        logger.debug(f"Checking entry at ${price:,.2f}")
    
    def _check_and_exit(self, price: float, timestamp: datetime):
        """Check exit conditions and close position if met."""
        logger.debug(f"Checking exit at ${price:,.2f}")
    
    def _execute_order(self, side: str, size: float, price: float):
        """Execute an order (paper or live)."""
        if self.mode == 'paper':
            logger.info(f"[PAPER] {side.upper()} ${size:,.2f} at ${price:,.2f}")
        elif self.mode == 'live':
            if self.exchange is None:
                raise ValueError("Exchange required for live trading")
            # Real order execution would go here
            logger.info(f"[LIVE] {side.upper()} ${size:,.2f} at ${price:,.2f}")
    
    def _send_alert(self, message: str):
        """Send alert via Telegram or webhook."""
        logger.info(f"ALERT: {message}")
        # In production: send to Telegram, Discord, email, etc.
    
    def get_status(self) -> dict:
        """Get current execution status."""
        return {
            'mode': self.mode,
            'running': self.running,
            'capital': self.capital,
            'position': self.position is not None,
            'total_trades': len(self.trades_log),
            'circuit_breaker_halted': self.circuit_breakers.halted,
            'daily_pnl': f"{self.circuit_breakers.daily_pnl:+.2%}",
            'total_pnl': f"{self.circuit_breakers.total_pnl:+.2%}",
        }
