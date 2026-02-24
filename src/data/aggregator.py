"""Multi-source data aggregator with cross-signal detection."""

import asyncio
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, field


@dataclass
class MarketSnapshot:
    """Point-in-time snapshot of all market signals."""
    timestamp: datetime
    
    # Price data
    price: float = 0.0
    price_change_24h: float = 0.0
    volume_24h: float = 0.0
    
    # Technical indicators
    rsi_1d: float = 50.0
    rsi_4h: float = 50.0
    ma_20: float = 0.0
    ma_50: float = 0.0
    ma_200: float = 0.0
    
    # Sentiment
    fear_greed: int = 50
    fear_greed_label: str = 'neutral'
    
    # On-chain (if available)
    exchange_netflow_24h: Optional[float] = None
    
    # Macro (if available)
    dxy: Optional[float] = None
    us10y: Optional[float] = None
    
    # Meta
    signals: dict = field(default_factory=dict)
    alerts: list = field(default_factory=list)


class DataAggregator:
    """Combine multiple data sources into unified market snapshots."""
    
    def __init__(self, sources: dict = None):
        self.sources = sources or {}
        self.latest_snapshot: Optional[MarketSnapshot] = None
        self.anomaly_thresholds = {
            'rsi_oversold': 30,
            'rsi_overbought': 70,
            'fear_extreme': 20,
            'greed_extreme': 80,
            'volume_spike_multiplier': 2.0,
        }
    
    def detect_cross_signals(self, snapshot: MarketSnapshot) -> list[dict]:
        """Detect cross-signal resonance patterns.
        
        These patterns are more meaningful than any single indicator:
        - RSI oversold + extreme fear + exchange outflow = accumulation signal
        - RSI overbought + extreme greed + exchange inflow = distribution signal
        """
        signals = []
        
        # Accumulation signal: oversold + fear + outflow
        accumulation_score = 0
        if snapshot.rsi_1d < self.anomaly_thresholds['rsi_oversold']:
            accumulation_score += 1
        if snapshot.fear_greed < self.anomaly_thresholds['fear_extreme']:
            accumulation_score += 1
        if snapshot.exchange_netflow_24h and snapshot.exchange_netflow_24h < -3000:
            accumulation_score += 1
        
        if accumulation_score >= 2:
            signals.append({
                'type': 'accumulation',
                'strength': accumulation_score,
                'max_strength': 3,
                'description': f'Accumulation signal: {accumulation_score}/3 conditions met',
                'conditions': {
                    'rsi_oversold': snapshot.rsi_1d < 30,
                    'extreme_fear': snapshot.fear_greed < 20,
                    'exchange_outflow': (snapshot.exchange_netflow_24h or 0) < -3000,
                }
            })
        
        # Distribution signal: overbought + greed + inflow
        distribution_score = 0
        if snapshot.rsi_1d > self.anomaly_thresholds['rsi_overbought']:
            distribution_score += 1
        if snapshot.fear_greed > self.anomaly_thresholds['greed_extreme']:
            distribution_score += 1
        if snapshot.exchange_netflow_24h and snapshot.exchange_netflow_24h > 5000:
            distribution_score += 1
        
        if distribution_score >= 2:
            signals.append({
                'type': 'distribution',
                'strength': distribution_score,
                'max_strength': 3,
                'description': f'Distribution signal: {distribution_score}/3 conditions met',
            })
        
        # Trend confirmation: price above 200MA + rising volume
        if snapshot.price > snapshot.ma_200 and snapshot.ma_20 > snapshot.ma_50:
            signals.append({
                'type': 'trend_bullish',
                'description': 'Bullish trend: Price > 200MA, 20MA > 50MA',
            })
        
        return signals
    
    def generate_alert(self, signals: list[dict]) -> Optional[str]:
        """Generate human-readable alert from detected signals."""
        if not signals:
            return None
        
        lines = ["🚨 Cross-Signal Alert\n"]
        for sig in signals:
            emoji = '🟢' if 'accumulation' in sig['type'] or 'bullish' in sig['type'] else '🔴'
            lines.append(f"{emoji} {sig['description']}")
        
        return '\n'.join(lines)
