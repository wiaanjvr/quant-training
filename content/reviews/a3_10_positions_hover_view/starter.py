import pandas as pd
import plotly.express as px

holdings = pd.read_csv("holdings.csv")
securities = pd.read_csv("securities.csv")


def positions_view(holdings, securities, account_id):
    """Interactive scatter of one account's positions: weight against gain since purchase, named on hover."""
    ...


# Try it on the Hartwell Family Office's dollar account.
