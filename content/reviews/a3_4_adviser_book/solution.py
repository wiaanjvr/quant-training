import pandas as pd


def uhnw_by_adviser(clients, accounts):
    """For UHNW families: number of families and of their accounts per adviser, most accounts first."""
    uhnw = clients.loc[clients["segment"] == "UHNW", ["client_id", "adviser"]]
    book = uhnw.merge(accounts[["account_id", "client_id"]], on="client_id", validate="one_to_many")
    table = book.groupby("adviser", as_index=False).agg(
        families=("client_id", "nunique"), accounts=("account_id", "size")
    )
    return table.sort_values(["accounts", "adviser"], ascending=[False, True], ignore_index=True)


clients = pd.read_csv("clients.csv")
accounts = pd.read_csv("accounts.csv")
print(uhnw_by_adviser(clients, accounts))
