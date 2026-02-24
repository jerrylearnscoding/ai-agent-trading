"""Weekly auto-review — AI-generated performance analysis and optimization suggestions."""

from datetime import datetime
from typing import Optional


class WeeklyReviewer:
    """Generate weekly performance reviews with AI-powered optimization suggestions."""
    
    def __init__(self, ai_client=None):
        self.ai_client = ai_client
    
    def generate_review(self, trades: list, strategy_config: dict) -> str:
        """Generate a comprehensive weekly review.
        
        Args:
            trades: List of Trade objects from the past week
            strategy_config: Current strategy configuration
            
        Returns:
            Formatted markdown review
        """
        if not trades:
            return "## Weekly Review\n\nNo trades executed this week."
        
        # Calculate stats
        total = len(trades)
        winners = [t for t in trades if t.pnl > 0]
        losers = [t for t in trades if t.pnl <= 0]
        total_pnl = sum(t.pnl for t in trades)
        total_pnl_pct = sum(t.pnl_pct for t in trades)
        
        win_rate = len(winners) / total if total > 0 else 0
        avg_win = sum(t.pnl_pct for t in winners) / len(winners) if winners else 0
        avg_loss = sum(t.pnl_pct for t in losers) / len(losers) if losers else 0
        
        # Find max drawdown within the week
        max_dd = min(t.pnl_pct for t in trades) if trades else 0
        
        # Build review
        review = f"""## Weekly Performance Review — {datetime.now().strftime('%Y-%m-%d')}

### 📊 Stats
| Metric | Value |
|--------|-------|
| Trades executed | {total} |
| Win rate | {win_rate:.0%} ({len(winners)}W / {len(losers)}L) |
| Net P&L | {total_pnl_pct:+.2%} |
| Avg winning trade | {avg_win:+.2%} |
| Avg losing trade | {avg_loss:.2%} |
| Worst single trade | {max_dd:.2%} |

### 📈 Trade Log
"""
        for i, t in enumerate(trades, 1):
            emoji = '✅' if t.pnl > 0 else '❌'
            review += f"{emoji} Trade {i}: {t.pnl_pct:+.2%} | {t.exit_reason} | Hold: {self._format_hold_time(t)}\n"
        
        # AI-powered analysis
        if self.ai_client:
            analysis = self._ai_analysis(trades, strategy_config)
            review += f"\n### 🧠 AI Analysis\n{analysis}\n"
        
        review += "\n### ⚡ Action Required\n- [ ] Review suggested adjustments\n- [ ] Approve / reject changes\n- [ ] Update strategy if needed\n"
        
        return review
    
    def _ai_analysis(self, trades: list, strategy_config: dict) -> str:
        """Use AI to analyze trade patterns and suggest improvements."""
        trade_summary = []
        for t in trades:
            trade_summary.append({
                'pnl_pct': f"{t.pnl_pct:+.2%}",
                'exit_reason': t.exit_reason,
                'hold_hours': (t.exit_time - t.entry_time).total_seconds() / 3600 if t.exit_time else 0,
            })
        
        prompt = f"""Analyze these trades and suggest improvements:

Strategy: {strategy_config.get('name', 'unknown')}
Trades this week: {trade_summary}

Provide:
1. What worked well (patterns in winning trades)
2. What didn't work (patterns in losing trades)  
3. 2-3 specific, actionable adjustments to the strategy
4. Any market regime observations

Be concise and specific. Use data from the trades."""
        
        try:
            response = self.ai_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        except Exception as e:
            return f"AI analysis unavailable: {e}"
    
    def _format_hold_time(self, trade) -> str:
        """Format hold time as human-readable string."""
        if not trade.exit_time or not trade.entry_time:
            return "N/A"
        
        hours = (trade.exit_time - trade.entry_time).total_seconds() / 3600
        if hours < 1:
            return f"{hours * 60:.0f}m"
        elif hours < 24:
            return f"{hours:.1f}h"
        else:
            return f"{hours / 24:.1f}d"
