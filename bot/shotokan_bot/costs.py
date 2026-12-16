"""Token counts and an estimated cost per question (USD), summed over every API call one answer took.

Prices per million tokens. Claude Opus 5.5: $4 in, $20 out, cache reads $0.20, 5-minute cache writes $5 (the bot only uses
the 5-minute TTL). Claude Opus 5 is listed because a refused request can be re-run on it by `fallbacks: "default"`. A model
not in the table is priced as the configured model, so the figure is an estimate: the Console's usage page is the bill."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Price:
    input: float
    output: float
    cache_read: float
    cache_write: float


PRICES = {
    "claude-opus-5-5": Price(4.00, 20.00, 0.20, 5.00),
    "claude-opus-5": Price(5.00, 25.00, 0.50, 6.25),
}
MTOK = 1_000_000


def price_for(model, default_model):
    return PRICES.get(model) or PRICES.get(default_model) or PRICES["claude-opus-5-5"]


def call_cost(usage, price):
    """USD for one response's usage (input_tokens excludes the cached parts, as the API reports it)."""
    return (_n(usage, "input_tokens") * price.input + _n(usage, "output_tokens") * price.output
            + _n(usage, "cache_read_input_tokens") * price.cache_read
            + _n(usage, "cache_creation_input_tokens") * price.cache_write) / MTOK


def _n(usage, name):
    return int(getattr(usage, name, 0) or 0)


@dataclass
class Tally:
    """Usage over all the calls one answer needed (a paused turn is resumed with another call)."""
    default_model: str = "claude-opus-5-5"
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read: int = 0
    cache_write: int = 0
    calls: int = 0
    cost_usd: float = 0.0
    models: list = field(default_factory=list)

    def add(self, usage, model=None):
        model = model or self.default_model
        self.input_tokens += _n(usage, "input_tokens")
        self.output_tokens += _n(usage, "output_tokens")
        self.cache_read += _n(usage, "cache_read_input_tokens")
        self.cache_write += _n(usage, "cache_creation_input_tokens")
        self.cost_usd += call_cost(usage, price_for(model, self.default_model))
        self.calls += 1
        if model not in self.models:
            self.models.append(model)

    @property
    def prompt_tokens(self):
        """Everything the last requests read: uncached + cache reads + cache writes."""
        return self.input_tokens + self.cache_read + self.cache_write
