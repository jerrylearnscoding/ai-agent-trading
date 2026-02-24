"""Sentiment data collection — Fear & Greed, social signals."""

import httpx
from datetime import datetime
from typing import Optional


class SentimentFeed:
    """Collect market sentiment indicators."""
    
    FEAR_GREED_URL = "https://api.alternative.me/fng/"
    
    async def fetch_fear_greed(self, limit: int = 1) -> dict:
        """Fetch Fear & Greed Index.
        
        Returns:
            {
                'value': 25,           # 0-100
                'label': 'Extreme Fear', # Extreme Fear / Fear / Neutral / Greed / Extreme Greed
                'timestamp': datetime
            }
        """
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{self.FEAR_GREED_URL}?limit={limit}")
            data = resp.json()['data'][0]
            
            return {
                'value': int(data['value']),
                'label': data['value_classification'],
                'timestamp': datetime.fromtimestamp(int(data['timestamp']))
            }
    
    async def fetch_fear_greed_history(self, days: int = 30) -> list[dict]:
        """Fetch historical Fear & Greed data."""
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{self.FEAR_GREED_URL}?limit={days}")
            data = resp.json()['data']
            
            return [
                {
                    'value': int(d['value']),
                    'label': d['value_classification'],
                    'timestamp': datetime.fromtimestamp(int(d['timestamp']))
                }
                for d in data
            ]
    
    def classify_sentiment(self, fear_greed: int) -> str:
        """Classify sentiment level for strategy use."""
        if fear_greed <= 10:
            return 'extreme_fear'
        elif fear_greed <= 25:
            return 'fear'
        elif fear_greed <= 45:
            return 'mild_fear'
        elif fear_greed <= 55:
            return 'neutral'
        elif fear_greed <= 75:
            return 'greed'
        elif fear_greed <= 90:
            return 'high_greed'
        else:
            return 'extreme_greed'
    
    def is_contrarian_signal(self, fear_greed: int, direction: str = 'long') -> bool:
        """Check if sentiment supports a contrarian entry.
        
        Contrarian logic:
        - Long when extreme fear (< 20)
        - Short when extreme greed (> 80)
        """
        if direction == 'long':
            return fear_greed < 20
        elif direction == 'short':
            return fear_greed > 80
        return False
