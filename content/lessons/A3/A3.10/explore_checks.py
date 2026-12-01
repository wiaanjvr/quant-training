from qcheck import check, expect


@check("losses are not meaningful")
def e1(s):
    pe = s.var("pe")
    expect.true(hasattr(pe, "isna") and hasattr(pe, "min"), "`pe` should still be the Series of P/Es")
    expect.true(int(pe.isna().sum()) == 6 and float(pe.min()) > 0, "build `pe` with `.where(net_income > 0)`")


@check("a box plot by sector with the companies on top")
def e2(s):
    expect.true(s.uses_call("boxplot") or s.uses_call("violinplot"), "draw `sns.boxplot` (or `sns.violinplot`) by sector")
    expect.true(s.uses_call("stripplot") or s.uses_call("swarmplot"), "put the companies on top with `sns.stripplot`")
    expect.true(s.error is None, "run it without an error")


@check("the heatmap's colour scale is fixed and centred")
def e3(s):
    ax = s.var("ax_heat")
    meshes = [c for c in getattr(ax, "collections", []) if hasattr(c, "norm")]
    expect.true(meshes, "draw the heatmap on `ax_heat`")
    norm = meshes[0].norm
    expect.true(abs(norm.vmin + 1) < 1e-9 and abs(norm.vmax - 1) < 1e-9, "pass `vmin=-1, vmax=1, center=0` to `sns.heatmap`")


@check("an interactive chart that names the companies")
def e4(s):
    names = set()
    for value in s.ns.values():
        if hasattr(value, "data") and hasattr(value, "layout") and hasattr(value, "to_json"):
            for trace in value.data:
                hover = getattr(trace, "hovertext", None)
                if hover is not None:
                    names.update(str(item) for item in hover)
    expect.true({"Sable Therapeutics", "Aldermoor Systems"} & names or len(names) > 20, "build `px.scatter(..., hover_name=\"name\")`")
