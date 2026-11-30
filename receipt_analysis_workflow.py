from manual_fallback import create_manual_fallback_draft


def analyze_receipt_workflow(images: list[bytes], analyzer) -> list[dict]:
    results = []
    for image in images:
        try:
            result = analyzer.analyze(image)
            if not isinstance(result, dict):
                raise ValueError("analyzer returned an invalid result")
            results.append(result)
        except Exception:
            results.append(create_manual_fallback_draft("workflow_analysis_failed"))
    return results
