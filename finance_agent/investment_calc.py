"""Investment calculations — pure functions, no network, no API key.

This is the one piece of the finance pillar that needs nothing external:
no market data feed, no broker, no LLM. It answers "how much should I put
into this trade" and "where does this portfolio end up", given numbers a
human already has. Nothing here places an order or touches an account.
"""

from dataclasses import dataclass


@dataclass
class PositionSize:
    account_balance: float
    risk_pct: float
    entry_price: float
    stop_loss_price: float
    shares: float
    amount_at_risk: float
    position_value: float


def position_size(
    account_balance: float,
    risk_pct: float,
    entry_price: float,
    stop_loss_price: float,
) -> PositionSize:
    """Computes how many shares to buy so a stop-loss hit costs at most risk_pct of the account.

    Args:
        account_balance: Total account value, must be positive.
        risk_pct: Fraction of the account to risk on this trade, e.g. 0.01
            for "never risk more than 1% of the account on one trade".
            Must be in (0, 1].
        entry_price: Planned entry price, must be positive.
        stop_loss_price: Planned stop-loss price, must be positive and
            different from entry_price.

    Returns:
        A PositionSize with the computed share count, amount at risk and
        total position value.

    Raises:
        ValueError: If any input is out of the ranges described above, or
            if entry_price equals stop_loss_price.
    """
    if account_balance <= 0:
        raise ValueError("account_balance must be positive")
    if not 0 < risk_pct <= 1:
        raise ValueError("risk_pct must be between 0 and 1 (e.g. 0.01 = 1%)")
    if entry_price <= 0 or stop_loss_price <= 0:
        raise ValueError("prices must be positive")
    per_share_risk = abs(entry_price - stop_loss_price)
    if per_share_risk == 0:
        raise ValueError("entry_price and stop_loss_price can't be equal")

    amount_at_risk = account_balance * risk_pct
    shares = amount_at_risk / per_share_risk
    return PositionSize(
        account_balance=account_balance,
        risk_pct=risk_pct,
        entry_price=entry_price,
        stop_loss_price=stop_loss_price,
        shares=round(shares, 4),
        amount_at_risk=round(amount_at_risk, 2),
        position_value=round(shares * entry_price, 2),
    )


def risk_reward_ratio(entry_price: float, stop_loss_price: float, take_profit_price: float) -> float:
    """Computes the reward-to-risk ratio for one trade.

    Args:
        entry_price: Planned entry price.
        stop_loss_price: Planned stop-loss price, must differ from
            entry_price.
        take_profit_price: Planned take-profit price.

    Returns:
        reward / risk, rounded to 2 decimals. A value of 2 or more is a
        common rule-of-thumb minimum before taking a trade.

    Raises:
        ValueError: If entry_price equals stop_loss_price.
    """
    risk = abs(entry_price - stop_loss_price)
    reward = abs(take_profit_price - entry_price)
    if risk == 0:
        raise ValueError("entry_price and stop_loss_price can't be equal")
    return round(reward / risk, 2)


@dataclass
class CompoundProjection:
    final_value: float
    total_contributed: float
    total_growth: float
    yearly: list[dict]


def compound_growth(
    principal: float,
    monthly_contribution: float,
    annual_rate_pct: float,
    years: int,
) -> CompoundProjection:
    """Projects balance growth year by year with monthly contributions and compounding.

    This is a projection from assumed numbers, not a forecast — the rate
    is an input, never invented or looked up.

    Args:
        principal: Starting balance.
        monthly_contribution: Amount added at the end of each month.
        annual_rate_pct: Assumed annual growth rate as a percentage, e.g.
            7 for 7% per year.
        years: Number of years to project, must be positive.

    Returns:
        A CompoundProjection with the final value, total contributed,
        total growth, and a year-by-year balance breakdown.

    Raises:
        ValueError: If years is not positive.
    """
    if years <= 0:
        raise ValueError("years must be positive")
    monthly_rate = (annual_rate_pct / 100) / 12
    balance = principal
    total_contributed = principal
    yearly = []
    for year in range(1, years + 1):
        for _ in range(12):
            balance += monthly_contribution
            balance *= 1 + monthly_rate
            total_contributed += monthly_contribution
        yearly.append({"year": year, "balance": round(balance, 2)})

    return CompoundProjection(
        final_value=round(balance, 2),
        total_contributed=round(total_contributed, 2),
        total_growth=round(balance - total_contributed, 2),
        yearly=yearly,
    )


@dataclass
class DCAResult:
    total_invested: float
    total_units: float
    average_cost: float
    final_price: float
    final_value: float
    gain_loss: float
    gain_loss_pct: float


def dca_simulation(prices: list[float], amount_per_period: float) -> DCAResult:
    """Simulates investing a fixed amount at each price in prices, in order.

    Args:
        prices: One price per period (e.g. monthly close), oldest first.
            Must be non-empty and all positive.
        amount_per_period: Amount invested at each price, must be positive.

    Returns:
        A DCAResult with total invested, total units bought, average cost,
        final value and gain/loss.

    Raises:
        ValueError: If prices is empty, contains a non-positive value, or
            amount_per_period is not positive.
    """
    if not prices:
        raise ValueError("prices must not be empty")
    if any(p <= 0 for p in prices):
        raise ValueError("all prices must be positive")
    if amount_per_period <= 0:
        raise ValueError("amount_per_period must be positive")

    total_invested = 0.0
    total_units = 0.0
    for price in prices:
        total_units += amount_per_period / price
        total_invested += amount_per_period

    final_price = prices[-1]
    final_value = total_units * final_price
    average_cost = total_invested / total_units

    return DCAResult(
        total_invested=round(total_invested, 2),
        total_units=round(total_units, 6),
        average_cost=round(average_cost, 4),
        final_price=final_price,
        final_value=round(final_value, 2),
        gain_loss=round(final_value - total_invested, 2),
        gain_loss_pct=round((final_value - total_invested) / total_invested * 100, 2),
    )
