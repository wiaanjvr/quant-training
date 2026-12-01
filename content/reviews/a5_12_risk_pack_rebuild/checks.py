import copy

from qcheck import check, expect

RISK_PACK = {
    "stg_prices": [], "stg_fx": [], "stg_positions": [],
    "returns_daily": ["stg_prices"],
    "vol_63d": ["returns_daily"],
    "var_95": ["returns_daily", "stg_positions", "stg_fx"],
    "liquidity": ["stg_prices", "stg_positions"],
    "risk_pack": ["vol_63d", "var_95", "liquidity"],
}


@check("A change to returns_daily rebuilds it and what is built from it", concept="sql.dbt_models",
       feedback="Follow the refs backwards: vol_63d and var_95 read returns_daily, and risk_pack reads them. "
       "liquidity reads prices, not returns, so it is not on the list.")
def returns_change(s):
    s.expect_call("rebuild_list", RISK_PACK, ["returns_daily"], returns=["returns_daily", "var_95", "vol_63d", "risk_pack"])


@check("Downstream however far, and in a working order", concept="sql.dbt_models",
       feedback="Collect everything reachable from the changed models, then order it: a model goes after anything it "
       "reads that is also being rebuilt, and the alphabetically first ready model goes next.")
def far_downstream(s):
    s.expect_call("rebuild_list", RISK_PACK, ["stg_prices"], returns=["stg_prices", "liquidity", "returns_daily", "var_95", "vol_63d", "risk_pack"])
    s.expect_call("rebuild_list", RISK_PACK, ["stg_fx"], returns=["stg_fx", "var_95", "risk_pack"])


@check("Several changed models give one list, each model once", category="edge", concept="sql.dbt_models")
def several(s):
    s.expect_call("rebuild_list", RISK_PACK, ["vol_63d", "stg_positions"], returns=["stg_positions", "liquidity", "var_95", "vol_63d", "risk_pack"])
    s.expect_call("rebuild_list", RISK_PACK, ["risk_pack"], returns=["risk_pack"])


@check("An unknown model raises KeyError, and deps is left alone", category="edge", concept="sql.dbt_models")
def unknown_and_untouched(s):
    expect.raises(KeyError, s.fn("rebuild_list"), copy.deepcopy(RISK_PACK), ["vol_252d"], what="rebuild_list(RISK_PACK, ['vol_252d'])")
    s.expect_no_mutation("rebuild_list", copy.deepcopy(RISK_PACK), ["returns_daily"])
