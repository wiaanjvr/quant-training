def tokenise_financial_text(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must be non-empty")
    import re
    tokens = re.findall(r"[A-Za-z]+|[0-9]+|[^A-Za-z0-9\s]", text)
    return {"tokens": tokens, "count": len(tokens), "estimated_input_cost_usd": len(tokens) * 0.004 / 1000,
            "warning": "toy tokenizer; production must use the target model tokenizer"}

def inspect_report_text(documents, output_reserve):
    if not isinstance(documents, list) or not documents or not isinstance(output_reserve, int) or isinstance(output_reserve,bool) or output_reserve < 0:
        raise ValueError("documents and a non-negative output reserve are required")
    rows=[]
    for row in documents:
        if not isinstance(row, dict) or not isinstance(row.get("document_id"),str):
            raise ValueError("each document needs a document_id")
        analysis=tokenise_financial_text(row.get("text"))
        rows.append({"document_id":row["document_id"],"input_tokens":analysis["count"],
                     "total_reserved":analysis["count"]+output_reserve,
                     "token_fragments":analysis["tokens"]})
    return {"documents":rows,"output_reserve":output_reserve,"unit":"tokens"}

def budget_financial_documents(documents, context_limit, output_reserve):
    if not isinstance(context_limit,int) or isinstance(context_limit,bool) or context_limit <= 0:
        raise ValueError("context_limit must be a positive integer")
    report=inspect_report_text(documents,output_reserve)
    for row in report["documents"]:
        row["fits"] = row["total_reserved"] <= context_limit
        row["headroom"] = context_limit - row["total_reserved"]
    return {"documents":report["documents"],"context_limit":context_limit,
            "all_fit":all(row["fits"] for row in report["documents"]),
            "limitations":"toy fragmentation is diagnostic; use the model tokenizer for production"}
