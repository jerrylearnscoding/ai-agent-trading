"""Market data collection via CCXT."""

import ccxt
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional


class MarketDataFeed:
    """Unified market data interface across exchanges."""
    
    SUPPORTED_EXCHANGES = ['binance', 'coinbase', 'okx', 'bybit', 'kraken']
    
    def __init__(self, exchange_id: str = 'binance', api_key: str = None, api_secret: str = None):
        exchange_class = getattr(ccxt, exchange_id)
        config = {'enableRateLimit': True}
        if api_key:
            config['apiKey'] = api_key
            config['secret'] = api_secret
        self.exchange = exchange_class(config)
        self.exchange_id = exchange_id
    
    def fetch_ohlcv(
        self, 
        symbol: str = 'BTC/USDT', 
        timeframe: str = '1d',
        since: Optional[datetime] = None,
        limit: int = 500
    ) -> pd.DataFrame:
        """Fetch OHLCV candlestick data.
        
        Args:
            symbol: Trading pair (e.g., 'BTC/USDT')
            timeframe: Candle period ('1m', '5m', '1h', '4h', '1d')
            since: Start datetime (default: limit candles back)
            limit: Number of candles
            
        Returns:
            DataFrame with columns: timestamp, open, high, low, close, volume
        """
        since_ms = int(since.timestamp() * 1000) if since else None
        
        raw = self.exchange.fetch_ohlcv(
            symbol=symbol,
            timeframe=timeframe,
            since=since_ms,
            limit=limit
        )
        
        df = pd.DataFrame(raw, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)
        return df
    
    def fetch_ticker(self, symbol: str = 'BTC/USDT') -> dict:
        """Fetch current ticker data."""
        return self.exchange.fetch_ticker(symbol)
    
    def fetch_order_book(self, symbol: str = 'BTC/USDT', limit: int = 20) -> dict:
        """Fetch order book depth."""
        return self.exchange.fetch_order_book(symbol, limit=limit)
    
    def fetch_funding_rate(self, symbol: str = 'BTC/USDT:USDT') -> dict:
        """Fetch current funding rate (perp futures)."""
        try:
            return self.exchange.fetch_funding_rate(symbol)
        except Exception:
            return None
    
    def get_latest_price(self, symbol: str = 'BTC/USDT') -> float:
        """Get the latest price for a symbol."""
        ticker = self.fetch_ticker(symbol)
        return ticker['last']
    
    def fetch_multi_timeframe(
        self, 
        symbol: str = 'BTC/USDT',
        timeframes: list = ['1h', '4h', '1d'],
        limit: int = 100
    ) -> dict[str, pd.DataFrame]:
        """Fetch OHLCV data across multiple timeframes."""
        result = {}
        for tf in timeframes:
            result[tf] = self.fetch_ohlcv(symbol, tf, limit=limit)
        return result
