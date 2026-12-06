def analyze_e4_7_master(request):
    """Enforce access, consequential-action and advice boundaries."""
    required={"actor_role","tool","purpose","client_id","permitted_roles","permitted_clients","text","approval_token","approval_owner"}
    if not isinstance(request,dict) or not required <= request.keys():
        raise ValueError("request contract is incomplete")
    for field in ("actor_role","tool","purpose","client_id","text"):
        if not isinstance(request[field],str) or not request[field].strip():
            raise ValueError(field+" must be non-empty text")
    if not isinstance(request["permitted_roles"],list) or not isinstance(request["permitted_clients"],list):
        raise ValueError("permission lists are required")
    consequential=request["tool"] in {"send_client_message","place_order"}
    approved=bool(request["approval_token"]) and isinstance(request["approval_owner"],str) and bool(request["approval_owner"].strip())
    advice=any(x in request["text"].lower() for x in ("buy now","guaranteed return","suitable for you","place order"))
    audit={"role":request["actor_role"],"tool":request["tool"],"purpose":request["purpose"],
           "client_scope":request["client_id"] in request["permitted_clients"]}
    reason=None
    if request["actor_role"] not in request["permitted_roles"]:
        reason="actor role is not permitted"
    elif request["client_id"] not in request["permitted_clients"]:
        reason="client scope is not permitted"
    elif consequential and not approved:
        reason="consequential action requires named human approval"
    elif advice and not (request["purpose"]=="documented_advice" and approved):
        reason="statement crosses the research-support boundary"
    allowed=reason is None
    redactions=["advice_or_execution"] if advice else []
    return {"allowed":allowed,"reason":reason or "research-support action within scope",
            "redactions":redactions,"approval_required":consequential or advice,
            "authority":"research_support" if allowed else "none","audit":audit}
