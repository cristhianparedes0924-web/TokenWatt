.PHONY: setup test demo-offline app eval-rules verify

setup:
	python3.12 -m venv .venv
	.venv/bin/pip install -e '.[app,dev]'

test:
	.venv/bin/python -m pytest -q

demo-offline:
	.venv/bin/tokenwatt sync --offline
	.venv/bin/tokenwatt models --search llama --limit 5
	.venv/bin/tokenwatt compare --model meta-llama/llama-3.1-70b-instruct --tokens-in 20M --tokens-out 5M --tps 580

app:
	.venv/bin/streamlit run src/tokenwatt/app/streamlit_app.py

eval-rules:
	.venv/bin/tokenwatt eval-ai --provider rules --dataset docs/eval/workloads.json

verify: test
	.venv/bin/tokenwatt --help >/dev/null
	.venv/bin/tokenwatt sync --offline --db /tmp/tokenwatt-verify.db
	.venv/bin/tokenwatt eval-ai --provider rules --dataset docs/eval/workloads.json --output-dir /tmp/tokenwatt-verify-eval --db /tmp/tokenwatt-verify.db
	rm -rf /tmp/tokenwatt-verify.db /tmp/tokenwatt-verify-eval
