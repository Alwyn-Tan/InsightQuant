# Compliance Design Document

This document describes the compliance-aware design of InsightQuant, including trading constraints, audit trails, and regulatory considerations.

---

## Table of Contents

1. [Compliance Philosophy](#compliance-philosophy)
2. [Trading Constraints](#trading-constraints)
3. [Rebalancing Tiers](#rebalancing-tiers)
4. [Audit Trail](#audit-trail)
5. [Position Monitoring](#position-monitoring)
6. [Pre-Trade Checks](#pre-trade-checks)
7. [Reporting](#reporting)
8. [Best Practices for Compliance](#best-practices-for-compliance)

---

## Compliance Philosophy

### Why Compliance Matters

If you work in the financial industry, your personal trading is subject to compliance rules. These typically include:

- **Pre-clearance requirements** — Trades must be approved before execution
- **Restricted lists** — You cannot trade certain securities (e.g., your firm's clients)
- **Holding periods** — Minimum holding periods (e.g., 30 days)
- **Reporting requirements** — All trades must be reported to compliance
- **Blackout periods** — No trading around earnings or other events
- **No HFT** — High-frequency trading is typically prohibited

### Design Principle: Compliance as Code

InsightQuant bakes compliance into the framework:

1. **Constraints are first-class** — Not optional parameters, but required properties
2. **Audit trails are automatic** — Every decision is logged without manual intervention
3. **Rebalancing tiers enforce frequency** — Strategies declare their speed; the framework enforces it
4. **Pre-trade checks are built-in** — Position limits, restricted lists, and exposure checks

---

## Trading Constraints

### Default Constraints

Every strategy inherits these constraints:

```python
class Strategy(ABC):
    @property
    def max_position_size(self) -> float:
        """Maximum weight for any single position."""
        return 0.05  # 5%
    
    @property
    def max_sector_exposure(self) -> float:
        """Maximum weight for any sector."""
        return 0.25  # 25%
    
    @property
    def max_turnover_annual(self) -> float:
        """Maximum annual turnover."""
        return 2.0  # 200%
    
    @property
    def min_holding_period(self) -> int:
        """Minimum holding period in trading days."""
        return 21  # 1 month
    
    @property
    def restricted_tickers(self) -> List[str]:
        """Tickers that cannot be traded."""
        return []
```

### Constraint Enforcement

Constraints are enforced at multiple levels:

```
┌─────────────────────────────────────────────────────────────┐
│                    CONSTRAINT LAYERS                         │
├─────────────────────────────────────────────────────────────┤
│ 1. STRATEGY LEVEL                                            │
│    - Strategy declares constraints                           │
│    - generate_target_weights() applies them                │
│    - Weights are clipped and renormalized                    │
├─────────────────────────────────────────────────────────────┤
│ 2. BACKTEST LEVEL                                            │
│    - Engine validates weights before execution               │
│    - Turnover is monitored and capped                        │
│    - Restricted tickers are filtered out                     │
├─────────────────────────────────────────────────────────────┤
│ 3. LIVE TRADING LEVEL (future)                              │
│    - Pre-trade checks with broker                           │
│    - Compliance API validation                              │
│    - Post-trade reporting                                   │
└─────────────────────────────────────────────────────────────┘
```

### Customizing Constraints

Override constraints in your strategy:

```python
class ConservativeStrategy(Strategy):
    """
    Conservative strategy with tight constraints.
    
    Designed for compliance environments with strict limits.
    """
    
    @property
    def max_position_size(self) -> float:
        return 0.03  # 3% max per stock
    
    @property
    def max_sector_exposure(self) -> float:
        return 0.15  # 15% max per sector
    
    @property
    def max_turnover_annual(self) -> float:
        return 1.0  # 100% annual turnover
    
    @property
    def min_holding_period(self) -> int:
        return 63  # 3 months minimum hold
```

### Restricted List Integration

```python
class ComplianceConfig:
    """Compliance configuration for a user."""
    
    def __init__(self):
        self.restricted_tickers = self._load_restricted_list()
        self.blackout_dates = self._load_blackout_dates()
        self.max_single_trade_value = 100_000  # $100k
    
    def is_trade_allowed(self, ticker: str, date: pd.Timestamp, 
                         value: float) -> Tuple[bool, str]:
        """
        Check if a trade is allowed.
        
        Returns
        -------
        (allowed, reason)
            allowed: True if trade is permitted
            reason: Explanation if not allowed
        """
        if ticker in self.restricted_tickers:
            return False, f"{ticker} is on restricted list"
        
        if date in self.blackout_dates:
            return False, f"Blackout period on {date}"
        
        if value > self.max_single_trade_value:
            return False, f"Trade value ${value:,.0f} exceeds limit"
        
        return True, "OK"
```

---

## Rebalancing Tiers

### Tier Definitions

| Tier | Frequency | Annual Turnover | Use Case | Compliance Risk |
|------|-----------|-----------------|----------|-----------------|
| **SLOW** | Monthly, Quarterly | < 100% | Strategic allocation, factor tilts | Low |
| **MEDIUM** | Weekly | 100-300% | Tactical rotation, risk management | Medium |
| **FAST** | Daily | 300-1000% | Vol targeting, stop-losses | Higher |

### Tier Enforcement

```python
class RebalancingTier:
    """Enforces rebalancing frequency and documents rationale."""
    
    TIERS = {
        "slow": {"min_days": 21, "max_turnover": 1.0},
        "medium": {"min_days": 5, "max_turnover": 3.0},
        "fast": {"min_days": 1, "max_turnover": 10.0},
    }
    
    def __init__(self, tier: str, rationale: str = ""):
        self.tier = tier
        self.rationale = rationale
        self.config = self.TIERS[tier]
    
    def validate(self, strategy: Strategy) -> bool:
        """Check if strategy complies with tier limits."""
        if strategy.max_turnover_annual > self.config["max_turnover"]:
            raise ComplianceError(
                f"Strategy turnover {strategy.max_turnover_annual:.1f}x "
                f"exceeds {self.tier} tier limit of {self.config['max_turnover']:.1f}x"
            )
        
        if self.tier in ["fast"] and not self.rationale:
            raise ComplianceError(
                "FAST tier strategies require documented rationale"
            )
        
        return True
```

### Recommended Tier by Strategy Type

| Strategy Type | Recommended Tier | Rationale |
|---------------|-----------------|-----------|
| Value tilt | SLOW | Value changes slowly; frequent trading adds cost |
| Quality tilt | SLOW | Quality is persistent; quarterly rebalancing sufficient |
| Momentum tilt | MEDIUM | Momentum decays over weeks; monthly may miss turning points |
| Risk parity | MEDIUM | Volatility changes require weekly updates |
| Trend following | MEDIUM | Trend changes are infrequent but require timely response |
| Mean reversion | FAST | Daily signals for short-term deviations |
| Vol targeting | FAST | Daily adjustment to target volatility |

**For compliance-sensitive users: Stick to SLOW and MEDIUM tiers.**

---

## Audit Trail

### What is Logged

Every rebalancing decision produces an immutable record:

```python
@dataclass
class RebalanceRecord:
    """Immutable record of a rebalancing decision."""
    
    timestamp: pd.Timestamp
    date: pd.Timestamp
    strategy_name: str
    
    # Portfolio state
    old_weights: pd.Series
    new_weights: pd.Series
    trades: pd.Series  # new - old
    
    # Factor values at decision time
    factor_exposures: Dict[str, pd.Series]
    
    # Costs
    transaction_costs: float
    slippage_estimate: float
    
    # Rationale
    rationale: str
    
    # Compliance
    compliance_checks: Dict[str, bool]  # e.g., {"position_limit": True}
    restricted_tickers_removed: List[str]
    
    # Metadata
    turnover: float
    rebalancing_frequency: str
```

### Audit Log Storage

```python
class AuditLog:
    """
    Structured audit logging for compliance and reproducibility.
    
    Stores records in append-only format (Parquet or JSONL).
    Records are immutable and timestamped.
    """
    
    def __init__(self, path: str):
        self.path = path
        self.records: List[RebalanceRecord] = []
    
    def log_rebalance(self, record: RebalanceRecord):
        """Append a rebalancing record."""
        self.records.append(record)
        self._flush()
    
    def _flush(self):
        """Write records to disk in append-only format."""
        # JSONL: one JSON object per line, append-only
        with open(self.path, "a") as f:
            for record in self.records:
                f.write(json.dumps(record.to_dict()) + "\n")
        self.records = []
    
    def query(self, 
              start: pd.Timestamp = None,
              end: pd.Timestamp = None,
              strategy: str = None) -> pd.DataFrame:
        """Query audit log for compliance review."""
        df = pd.read_json(self.path, lines=True)
        
        if start:
            df = df[df["date"] >= start]
        if end:
            df = df[df["date"] <= end]
        if strategy:
            df = df[df["strategy_name"] == strategy]
        
        return df
```

### Audit Log Format

```json
{
  "timestamp": "2024-01-15T09:30:00Z",
  "date": "2024-01-15",
  "strategy_name": "momentum_tilt_50",
  "old_weights": {"AAPL": 0.02, "MSFT": 0.02, ...},
  "new_weights": {"AAPL": 0.025, "MSFT": 0.015, ...},
  "trades": {"AAPL": 0.005, "MSFT": -0.005, ...},
  "factor_exposures": {
    "momentum": {"AAPL": 1.5, "MSFT": 0.8, ...}
  },
  "transaction_costs": 125.50,
  "slippage_estimate": 25.00,
  "rationale": "Monthly rebalance: top 50 momentum stocks",
  "compliance_checks": {
    "position_limit": true,
    "sector_limit": true,
    "restricted_list": true,
    "turnover_budget": true
  },
  "restricted_tickers_removed": [],
  "turnover": 0.15,
  "rebalancing_frequency": "monthly"
}
```

---

## Position Monitoring

### Real-Time Position Tracking

```python
class PositionMonitor:
    """Tracks current positions and checks compliance."""
    
    def __init__(self, compliance_config: ComplianceConfig):
        self.config = compliance_config
        self.positions: pd.Series = pd.Series(dtype=float)
        self.trade_history: List[Dict] = []
    
    def update_positions(self, trades: pd.Series, date: pd.Timestamp):
        """Update positions after trades and check limits."""
        new_positions = self.positions.add(trades, fill_value=0)
        
        # Check position limits
        for ticker, weight in new_positions.items():
            if abs(weight) > self.config.max_position_size:
                self._alert(
                    f"Position limit exceeded: {ticker} = {weight:.2%} "
                    f"(limit: {self.config.max_position_size:.2%})"
                )
        
        # Check holding periods
        for ticker in trades.index:
            if ticker in self.entry_dates:
                hold_days = (date - self.entry_dates[ticker]).days
                if hold_days < self.config.min_holding_period:
                    self._alert(
                        f"Minimum holding period not met: {ticker} "
                        f"held for {hold_days} days "
                        f"(minimum: {self.config.min_holding_period})"
                    )
        
        self.positions = new_positions
        self._log_trades(trades, date)
    
    def _alert(self, message: str):
        """Send compliance alert."""
        logging.warning(f"COMPLIANCE ALERT: {message}")
        # Could also send email, Slack, etc.
```

### Sector Exposure Monitoring

```python
def check_sector_exposure(positions: pd.Series, 
                          sector_map: pd.Series,
                          max_exposure: float = 0.25) -> Dict[str, float]:
    """
    Check sector exposure and return overweight sectors.
    
    Returns
    -------
    dict[str, float]
        Sector → exposure, only for sectors exceeding limit.
    """
    sector_weights = positions.groupby(sector_map).sum()
    overweight = sector_weights[sector_weights > max_exposure]
    
    if len(overweight) > 0:
        logging.warning(
            f"Sector exposure exceeded: "
            f"{overweight.to_dict()}"
        )
    
    return overweight.to_dict()
```

---

## Pre-Trade Checks

### Checklist

Before any trade is executed:

```python
class PreTradeChecklist:
    """Pre-trade compliance checklist."""
    
    CHECKS = [
        "restricted_list",
        "position_limit",
        "sector_limit",
        "turnover_budget",
        "blackout_period",
        "holding_period",
        "max_trade_value",
    ]
    
    def run(self, 
            ticker: str, 
            date: pd.Timestamp,
            trade_value: float,
            current_positions: pd.Series,
            strategy: Strategy) -> Dict[str, Tuple[bool, str]]:
        """
        Run all pre-trade checks.
        
        Returns
        -------
        dict[str, (bool, str)]
            Check name → (passed, reason).
        """
        results = {}
        
        # 1. Restricted list
        results["restricted_list"] = self._check_restricted(ticker)
        
        # 2. Position limit
        results["position_limit"] = self._check_position_limit(
            ticker, trade_value, current_positions, strategy
        )
        
        # 3. Sector limit
        results["sector_limit"] = self._check_sector_limit(
            ticker, trade_value, current_positions, strategy
        )
        
        # 4. Turnover budget
        results["turnover_budget"] = self._check_turnover(
            ticker, trade_value, current_positions, strategy
        )
        
        # 5. Blackout period
        results["blackout_period"] = self._check_blackout(date)
        
        # 6. Holding period
        results["holding_period"] = self._check_holding_period(ticker, date)
        
        # 7. Max trade value
        results["max_trade_value"] = self._check_trade_value(trade_value)
        
        return results
    
    def all_passed(self, results: Dict[str, Tuple[bool, str]]) -> bool:
        """Check if all pre-trade checks passed."""
        return all(passed for passed, _ in results.values())
```

### Integration with Strategy

```python
def generate_target_weights(self, ...):
    # ... compute target weights ...
    
    # Run pre-trade checks
    checklist = PreTradeChecklist()
    for ticker in target.index:
        trade_value = abs(target[ticker] - current_weights.get(ticker, 0))
        results = checklist.run(ticker, date, trade_value, current_positions, self)
        
        if not checklist.all_passed(results):
            # Remove ticker from target
            target = target.drop(ticker)
            self.logger.warning(
                f"Removed {ticker} due to failed checks: "
                f"{[k for k, (p, _) in results.items() if not p]}"
            )
    
    # Renormalize
    target = target / target.sum()
    
    return target
```

---

## Reporting

### Compliance Reports

```python
class ComplianceReporter:
    """Generate compliance reports from audit logs."""
    
    def generate_monthly_report(self, 
                                month: pd.Timestamp,
                                audit_log: AuditLog) -> Dict:
        """
        Generate monthly compliance summary.
        
        Returns
        -------
        dict
            - total_trades
            - total_turnover
            - max_position
            - max_sector_exposure
            - compliance_violations
            - restricted_trades_blocked
        """
        records = audit_log.query(
            start=month,
            end=month + pd.DateOffset(months=1)
        )
        
        return {
            "period": month.strftime("%Y-%m"),
            "total_trades": len(records),
            "total_turnover": records["turnover"].sum(),
            "max_position": records["new_weights"].apply(max).max(),
            "compliance_violations": (
                records["compliance_checks"].apply(
                    lambda x: sum(1 for v in x.values() if not v)
                ).sum()
            ),
            "restricted_trades_blocked": (
                records["restricted_tickers_removed"].apply(len).sum()
            ),
        }
```

### Report Format

```markdown
# Compliance Report: 2024-01

## Summary
- Total rebalancing events: 1
- Total turnover: 45%
- Compliance violations: 0
- Restricted trades blocked: 0

## Position Limits
- Maximum single position: 4.8% (AAPL)
- Limit: 5.0% ✓

## Sector Exposure
- Maximum sector exposure: 22% (Technology)
- Limit: 25% ✓

## Turnover
- Monthly turnover: 45%
- Annualized: 540%
- Budget: 300%
- Status: ⚠️ Exceeded (documented rationale: momentum crash hedge)

## Audit Trail
- All rebalancing decisions logged ✓
- Factor values recorded ✓
- Rationale documented ✓

## Compliance Officer Notes
None.
```

---

## Best Practices for Compliance

### 1. Document Everything

Every strategy should have a compliance section:

```python
class MyStrategy(Strategy):
    """
    My strategy.
    
    ## Compliance Notes
    
    - Rebalancing frequency: Monthly (SLOW tier)
    - Expected annual turnover: ~150%
    - Max position size: 5%
    - Max sector exposure: 25%
    - Minimum holding period: 21 days
    
    ## Rationale for Trading Activity
    
    This strategy rebalances monthly to capture the momentum
    premium while keeping turnover within compliance limits.
    Higher turnover would erode returns through transaction
    costs and increase compliance scrutiny.
    """
```

### 2. Start with Paper Trading

Before live trading:

```python
# Paper trading for 3 months
engine = PaperTradingEngine(
    strategy=strategy,
    broker=PaperBroker(),
    compliance=ComplianceConfig()
)

# Generate compliance report
reporter = ComplianceReporter()
report = reporter.generate_monthly_report(
    month=pd.Timestamp("2024-01"),
    audit_log=engine.audit_log
)

# Only proceed if no violations
assert report["compliance_violations"] == 0
```

### 3. Set Conservative Defaults

Default constraints should be conservative:

```python
# Default constraints (conservative)
MAX_POSITION_SIZE = 0.05  # 5%
MAX_SECTOR_EXPOSURE = 0.25  # 25%
MAX_TURNOVER_ANNUAL = 2.0  # 200%
MIN_HOLDING_PERIOD = 21  # 1 month
```

Users can relax them if their compliance allows, but defaults are safe.

### 4. Alert on Violations

Don't silently fix violations — alert the user:

```python
if turnover > self.max_turnover_annual / 12:
    logging.warning(
        f"TURNOVER ALERT: Monthly turnover {turnover:.1%} "
        f"exceeds budget {self.max_turnover_annual/12:.1%}. "
        f"Scaling down changes. Document rationale if intentional."
    )
```

### 5. Keep Restricted Lists Updated

```python
# Load restricted list from compliance department
restricted = pd.read_csv("compliance/restricted_list.csv")
strategy.restricted_tickers = restricted["ticker"].tolist()

# Check before every rebalance
for ticker in target.index:
    if ticker in strategy.restricted_tickers:
        logging.error(f"Cannot trade restricted ticker: {ticker}")
        target = target.drop(ticker)
```

### 6. Generate Reports Automatically

```python
# Monthly report generation
@monthly
def generate_compliance_report():
    reporter = ComplianceReporter()
    report = reporter.generate_monthly_report(
        month=pd.Timestamp.now(),
        audit_log=audit_log
    )
    
    # Save to compliance folder
    report_path = f"compliance/reports/{report['period']}.md"
    with open(report_path, "w") as f:
        f.write(format_report(report))
    
    # Email to compliance officer
    send_email(to="compliance@firm.com", subject="Monthly Trading Report", 
               attachment=report_path)
```

---

## Compliance Checklist for New Strategies

Before deploying any strategy:

- [ ] Rebalancing frequency documented and approved
- [ ] Turnover budget calculated and within limits
- [ ] Position limits set and tested
- [ ] Sector exposure limits set and tested
- [ ] Restricted list checked
- [ ] Blackout periods documented
- [ ] Minimum holding period documented
- [ ] Audit trail enabled
- [ ] Pre-trade checks implemented
- [ ] Paper trading completed (minimum 3 months)
- [ ] Compliance report generated and reviewed
- [ ] Rationale for strategy documented

---

## References

### Regulations

- SEC Rule 10b5-1: Trading plans for insiders
- FINRA Rule 3110: Supervision of trading activity
- Firm-specific compliance policies (consult your compliance department)

### Related Documentation

- [docs/ARCHITECTURE.md](ARCHITECTURE.md) — Design philosophy
- [docs/STRATEGIES.md](STRATEGIES.md) — Strategy implementation guide
- [docs/FACTORS.md](FACTORS.md) — Factor implementation guide
- [docs/DEVELOPMENT.md](DEVELOPMENT.md) — Development workflow
