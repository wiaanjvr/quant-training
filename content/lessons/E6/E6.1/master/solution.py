from math import isfinite

def assess_e6_1(extraction):
    """Validate a typed filing extraction and reconcile accounting identities."""
    if not isinstance(extraction,dict) or not {"company_id","period","currency","unit","fields","source_pages","tolerance"} <= extraction.keys():
        raise ValueError("extraction contract is incomplete")
    fields={}; exceptions=[]; required={"assets","liabilities","equity","operating_profit","revenue","cash_from_operations","capex"}
    for field in extraction["fields"]:
        if not isinstance(field,dict) or not {"name","value","confidence","page","source_kind"} <= field.keys():
            raise ValueError("field contract is incomplete")
        if field["name"] in fields: raise ValueError("field names must be unique")
        if isinstance(field["value"],bool) or not isinstance(field["value"],(int,float)) or not isfinite(float(field["value"])):
            raise ValueError("field values must be finite numbers")
        if not 0 <= field["confidence"] <= 1 or field["page"] not in extraction["source_pages"] or field["source_kind"] not in {"reported","derived"}:
            exceptions.append(field["name"])
        fields[field["name"]]=float(field["value"])
    missing=required-set(fields)
    if missing:
        raise ValueError("missing required accounting fields: "+",".join(sorted(missing)))
    residual=fields["assets"]-fields["liabilities"]-fields["equity"]
    balanced=abs(residual) <= extraction["tolerance"]
    if not balanced: exceptions.append("balance_residual")
    if fields["revenue"]==0: exceptions.append("revenue")
    margin=None if fields["revenue"]==0 else fields["operating_profit"]/fields["revenue"]
    fcf=fields["cash_from_operations"]-fields["capex"]
    values={name:fields[name] for name in sorted(required)}
    return {"values":values,"balance_residual":residual,"balanced":balanced,
            "operating_margin":margin,"free_cash_flow":fcf,
            "exceptions":sorted(set(exceptions)),"review_required":bool(exceptions) or not balanced}
