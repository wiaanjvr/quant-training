import pandas as pd
import plotly.express as px

holdings = pd.read_csv("holdings.csv")
securities = pd.read_csv("securities.csv")


def positions_view(holdings, securities, account_id):
    """Interactive scatter of one account's positions: weight against gain since purchase, named on hover."""
    account = holdings[holdings["account_id"] == account_id].merge(securities[["ticker", "name"]], on="ticker")
    account["weight_pct"] = 100 * account["market_value"] / account["market_value"].sum()
    account["gain_pct"] = 100 * (account["market_value"] / (account["quantity"] * account["average_cost"]) - 1)
    fig = px.scatter(account, x="weight_pct", y="gain_pct", hover_name="name", hover_data=["ticker"],
                     title=f"Positions in {account_id}: size against gain since purchase")
    fig.update_layout(xaxis_title="Weight in account (%)", yaxis_title="Gain since purchase (%)")
    return fig


# Try it on the Hartwell Family Office's dollar account.
fig = positions_view(holdings, securities, "ACC0002")
