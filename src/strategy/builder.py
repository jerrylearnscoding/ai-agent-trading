"""Strategy Builder — Convert natural language to executable strategy trees.

This is the core of the system: you describe your trading logic in plain English,
and AI converts it into a structured, validated, backtestable strategy.
"""

import yaml
import json
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field
from enum import Enum


# ── Strategy Schema ──────────────────────────────────────────────

class Operator(str, Enum):
    LT = "<"
    GT = ">"
    LTE = "<="
    GTE = ">="
    EQ = "=="
    CROSSES_ABOVE = "crosses_above"
    CROSSES_BELOW = "crosses_below"


class Condition(BaseModel):
    """A single entry/exit condition."""
    indicator: str          # e.g., "RSI", "exchange_netflow", "fear_greed"
    params: dict = {}       # e.g., {"period": 14, "timeframe": "1D"}
    operator: Operator
    value: float
    description: str = ""   # Human-readable explanation


class EntryRule(BaseModel):
    """Entry rules with multiple conditions."""
    conditions: list[Condition]
    logic: str = "AND"      # AND = all must be true, OR = any
    

class PositionSizing(BaseModel):
    """How to size and scale into positions."""
    type: str = "fixed"     # fixed, scaled_entry, kelly
    batches: int = 1
    size_per_batch: str = "10%"  # percentage of portfolio
    interval: str = "0"     # time between batches


class StopLoss(BaseModel):
    """Stop loss configuration."""
    type: str = "percentage"  # percentage, atr, fixed_price
    value: float              # e.g., 8 for 8%
    reference: str = "entry_price"  # entry_price, average_entry, swing_low
    trailing: bool = False


class TakeProfit(BaseModel):
    """Take profit level."""
    level: str              # e.g., "15%"
    action: str             # e.g., "close_50%", "close_remaining"


class Filter(BaseModel):
    """Trade filter — conditions that prevent entry."""
    rule: str               # e.g., "no_entry_within: 24h_of_FOMC"
    description: str = ""


class Strategy(BaseModel):
    """Complete strategy definition."""
    name: str
    version: str = "1"
    asset: str = "BTC/USDT"
    timeframe: str = "1D"
    description: str = ""
    
    entry: EntryRule
    position: PositionSizing = PositionSizing()
    stop_loss: StopLoss
    take_profit: list[TakeProfit] = []
    filters: list[Filter] = []
    
    # Circuit breakers
    max_daily_loss: float = -0.03
    max_drawdown: float = -0.15
    max_consecutive_losses: int = 5
    
    # Meta
    created_at: str = ""
    natural_language_input: str = ""


# ── AI Strategy Builder ─────────────────────────────────────────

SYSTEM_PROMPT = """You are a trading strategy structuring assistant.

Your job: convert natural language trading descriptions into structured strategy definitions.

Rules:
1. Extract EVERY specific condition mentioned (indicators, thresholds, timeframes)
2. If a value is vague ("around 30"), pick the exact number mentioned or a reasonable default
3. Always include stop loss — if not mentioned, default to 8%
4. Always include position sizing — if not mentioned, default to 10% per trade
5. Flag any ambiguities as comments

Output format: JSON matching the Strategy schema.
Be precise. Traders' money depends on this being correct."""


class StrategyBuilder:
    """Convert natural language to structured strategy trees using AI."""
    
    def __init__(self, ai_client=None, model: str = "claude-sonnet-4-20250514"):
        self.ai_client = ai_client
        self.model = model
        self.strategies_dir = Path("strategies")
        self.strategies_dir.mkdir(exist_ok=True)
    
    def build_from_description(self, description: str, asset: str = "BTC/USDT") -> Strategy:
        """Convert a natural language strategy description to a Strategy object.
        
        Args:
            description: Plain English strategy description
            asset: Trading pair
            
        Returns:
            Validated Strategy object
        """
        if self.ai_client is None:
            raise ValueError("AI client required. Set ANTHROPIC_API_KEY or OPENAI_API_KEY.")
        
        prompt = f"""Convert this trading strategy description into a structured JSON strategy:

DESCRIPTION:
{description}

ASSET: {asset}

Output a JSON object with these fields:
- name: snake_case strategy name
- asset: "{asset}"
- timeframe: main timeframe
- description: one-line summary
- entry: {{ conditions: [{{indicator, params, operator, value, description}}], logic: "AND"|"OR" }}
- position: {{ type, batches, size_per_batch, interval }}
- stop_loss: {{ type, value, reference, trailing }}
- take_profit: [{{ level, action }}]
- filters: [{{ rule, description }}]

Be precise with numbers. If something is ambiguous, make a reasonable assumption and note it in the description."""

        response = self.ai_client.messages.create(
            model=self.model,
            max_tokens=2000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}]
        )
        
        # Parse AI response
        response_text = response.content[0].text
        
        # Extract JSON from response
        json_str = self._extract_json(response_text)
        strategy_data = json.loads(json_str)
        strategy_data['natural_language_input'] = description
        
        # Validate with Pydantic
        strategy = Strategy(**strategy_data)
        return strategy
    
    def save_strategy(self, strategy: Strategy, filename: str = None) -> Path:
        """Save strategy to YAML file."""
        if filename is None:
            filename = f"{strategy.name}.yaml"
        
        filepath = self.strategies_dir / filename
        
        with open(filepath, 'w') as f:
            yaml.dump(
                strategy.model_dump(),
                f,
                default_flow_style=False,
                allow_unicode=True
            )
        
        return filepath
    
    def load_strategy(self, filepath: str) -> Strategy:
        """Load strategy from YAML file."""
        with open(filepath) as f:
            data = yaml.safe_load(f)
        return Strategy(**data)
    
    def _extract_json(self, text: str) -> str:
        """Extract JSON from AI response (handles markdown code blocks)."""
        if '```json' in text:
            start = text.index('```json') + 7
            end = text.index('```', start)
            return text[start:end].strip()
        elif '```' in text:
            start = text.index('```') + 3
            end = text.index('```', start)
            return text[start:end].strip()
        return text.strip()
    
    def review_strategy(self, strategy: Strategy) -> str:
        """Generate a human-readable review of the strategy."""
        lines = [
            f"═══ Strategy Review: {strategy.name} ═══",
            f"Asset: {strategy.asset} | Timeframe: {strategy.timeframe}",
            f"Description: {strategy.description}",
            "",
            "── Entry Conditions ({}) ──".format(strategy.entry.logic),
        ]
        
        for i, cond in enumerate(strategy.entry.conditions, 1):
            lines.append(f"  {i}. {cond.indicator}({cond.params}) {cond.operator.value} {cond.value}")
            if cond.description:
                lines.append(f"     → {cond.description}")
        
        lines.extend([
            "",
            "── Position Sizing ──",
            f"  Type: {strategy.position.type}",
            f"  Batches: {strategy.position.batches} × {strategy.position.size_per_batch}",
        ])
        
        lines.extend([
            "",
            "── Risk Management ──",
            f"  Stop Loss: {strategy.stop_loss.value}% ({strategy.stop_loss.type})",
            f"  Reference: {strategy.stop_loss.reference}",
            f"  Trailing: {'Yes' if strategy.stop_loss.trailing else 'No'}",
        ])
        
        if strategy.take_profit:
            lines.append("")
            lines.append("── Take Profit ──")
            for tp in strategy.take_profit:
                lines.append(f"  At {tp.level}: {tp.action}")
        
        if strategy.filters:
            lines.append("")
            lines.append("── Filters ──")
            for f in strategy.filters:
                lines.append(f"  • {f.rule}")
        
        lines.extend([
            "",
            "── Circuit Breakers ──",
            f"  Max daily loss: {strategy.max_daily_loss:.0%}",
            f"  Max drawdown: {strategy.max_drawdown:.0%}",
            f"  Max consecutive losses: {strategy.max_consecutive_losses}",
        ])
        
        return '\n'.join(lines)


# ── CLI Interface ────────────────────────────────────────────────

def main():
    """Interactive strategy builder CLI."""
    from rich.console import Console
    from rich.panel import Panel
    
    console = Console()
    
    console.print(Panel.fit(
        "[bold]🤖 AI Trading Strategy Builder[/bold]\n"
        "Describe your trading strategy in plain English.\n"
        "AI will convert it to an executable strategy tree.",
        border_style="blue"
    ))
    
    console.print("\n📝 [bold]Describe your trading strategy:[/bold]\n")
    
    lines = []
    console.print("[dim](Type your strategy. Press Enter twice to submit)[/dim]")
    
    while True:
        line = input()
        if line == "" and lines and lines[-1] == "":
            break
        lines.append(line)
    
    description = '\n'.join(lines).strip()
    
    if not description:
        console.print("[red]No strategy provided. Exiting.[/red]")
        return
    
    console.print(f"\n[dim]Processing: \"{description[:80]}...\"[/dim]\n")
    
    # Build strategy
    try:
        import anthropic
        import os
        
        client = anthropic.Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
        builder = StrategyBuilder(ai_client=client)
        strategy = builder.build_from_description(description)
        
        # Show review
        review = builder.review_strategy(strategy)
        console.print(Panel(review, title="Strategy Review", border_style="green"))
        
        # Save
        save = input("\n💾 Save this strategy? (y/n): ").strip().lower()
        if save == 'y':
            path = builder.save_strategy(strategy)
            console.print(f"\n[green]✅ Strategy saved to: {path}[/green]")
            console.print(f"[dim]Run backtest: python -m src.backtest.run {path}[/dim]")
        
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        console.print("[dim]Make sure ANTHROPIC_API_KEY is set in .env[/dim]")


if __name__ == "__main__":
    main()
