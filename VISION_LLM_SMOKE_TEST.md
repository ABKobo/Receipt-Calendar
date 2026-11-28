# Vision LLM smoke test

Automated tests use a fake analyzer and never call an external API. For a
manual smoke test against a configured Vision LLM adapter, provide the API key
through an environment variable only:

```powershell
$env:VISION_LLM_API_KEY = "<your-key>"
python -m your_smoke_test_script path\to\receipt.jpg
```

The smoke-test script should pass the image bytes to the real adapter and then
to `analyze_receipt_workflow`. It must not print the API key, image bytes,
receipt contents, or raw LLM responses. Do not commit the key, test image, or
personal receipt data.

The result is a draft only. It must not persist data or make an unconfirmed
receipt visible on the calendar.
