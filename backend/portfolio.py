from decimal import Decimal
from typing import List, Dict, Any


def calculate_portfolio_summary(transactions: List[Any], latest_prices: Dict[int, Decimal]) -> Dict[str, Any]:
  """
    Ingests an ordered array of transaction records and a map of current asset prices.
    Computes real-time holding balances, moving-average costs, and live portfolio P&L metrics.
  """

  # Phase A: Aggregate the transactional ledger history
  portfolio_state = {}

  for tx in transactions:
    asset_id = tx.asset_id
    tx_type = tx.transaction_type.upper()
    qty = tx.quantity
    price = tx.price

    # Initialize tracking space if this is the first time encountering the stock
    if asset_id not in portfolio_state:
      portfolio_state[asset_id] = {
        "ticker": tx.asset.ticker if tx.asset else "UNKNOWN",
        "company_name": tx.asset.company_name if tx.asset else "Unknown Asset",
        "total_quantity": 0,
        "average_cost": Decimal("0.00")
      }

    state = portfolio_state[asset_id]

    if tx_type == "BUY":
      old_qty = state["total_quantity"]
      old_cost = state["average_cost"]
      new_qty = old_qty + qty

      # Recalculate moving average cost basis
      if new_qty > 0:
          total_invested_value = (old_qty * old_cost) + (qty * price)
          state["average_cost"] = (total_invested_value / new_qty).quantize(Decimal("0.01"))
      
      state["total_quantity"] = new_qty

    elif tx_type == "SELL":
      # Safety check to prevent short-selling calculation errors
      if state["total_quantity"] >= qty:
          state["total_quantity"] -= qty
      else:
          state["total_quantity"] = 0

  # Phase B: Map against live market prices and calculate performance totals
    holdings_list = []
    total_portfolio_cost = Decimal("0.00")
    total_portfolio_value = Decimal("0.00")

  for asset_id, state in portfolio_state.items():
    # Skip displaying assets that the user has completely liquidated
    if state["total_quantity"] == 0:
        continue

    qty = state["total_quantity"]
    avg_cost = state["average_cost"]
    
    # Pull the latest scraped price from the map (default to purchase cost if network is down)
    current_price = latest_prices.get(asset_id, avg_cost)

    # Individual position metrics
    total_cost = (qty * avg_cost).quantize(Decimal("0.01"))
    current_value = (qty * current_price).quantize(Decimal("0.01"))
    unrealized_pl = current_value - total_cost

    return_pct = Decimal("0.00")
    if total_cost > 0:
        return_pct = ((unrealized_pl / total_cost) * 100).quantize(Decimal("0.01"))

    # Add tracking position to the holdings display array
    holdings_list.append({
        "asset_id": asset_id,
        "ticker": state["ticker"],
        "company_name": state["company_name"],
        "quantity": qty,
        "average_cost": avg_cost,
        "current_price": current_price,
        "total_cost": total_cost,
        "current_value": current_value,
        "unrealized_pl": unrealized_pl,
        "return_percentage": return_pct
    })

    # Accumulate global portfolio totals
    total_portfolio_cost += total_cost
    total_portfolio_value += current_value

  # Compute global macro performance metrics
  global_unrealized_pl = total_portfolio_value - total_portfolio_cost
  global_return_pct = Decimal("0.00")
  if total_portfolio_cost > 0:
      global_return_pct = ((global_unrealized_pl / total_portfolio_cost) * 100).quantize(Decimal("0.01"))

  # Return the unified architectural dashboard payload structure
  return {
      "totals": {
          "total_cost": total_portfolio_cost,
          "current_value": total_portfolio_value,
          "unrealized_pl": global_unrealized_pl,
          "return_percentage": global_return_pct
      },
      "holdings": holdings_list
  }