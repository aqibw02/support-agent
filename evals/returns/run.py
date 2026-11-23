"""Run from the project root: python -m evals.returns.run --validate-only."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--validate-only', action='store_true')
    parser.add_argument('--label', default='baseline')
    parser.add_argument('--case', help='Run one case ID before the full suite')
    parser.add_argument('--repeat', type=int, default=1)
    args = parser.parse_args()
    cases_text = (HERE / 'cases.json').read_text()
    cases = json.loads(cases_text)
    policy = (HERE / 'policy.md').read_text()
    assert len(cases) == 18 and len({c['id'] for c in cases}) == 18
    assert args.repeat > 0
    assert all(c['turns'] and c['review_checks'] for c in cases)
    if args.case:
        cases = [c for c in cases if c['id'] == args.case]
        if not cases:
            parser.error('Unknown case ID')
    if args.validate_only:
        print('Validated 18 cases and policy snapshot. No model requests made.')
        return

    # Import only for live runs: agent.py requires OPENAI_API_KEY.
    from agent import agent
    from agent import tools
    original_client = agent.client
    original_prompt = agent.SYSTEM_PROMPT
    original_paths = tools.ORDERS_PATH, tools.KB_PATH
    context = '\nThis is an independent Target policy learning demo, not Target support. ' \
              'Use only supplied test orders and policy documents. The reference date is ' \
              '2026-11-22; days_since_receipt is authoritative elapsed calendar days. ' \
              'No refund or handoff action tool exists.\n'
    agent.SYSTEM_PROMPT += context
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output_dir = ROOT / 'evals' / 'results' / stamp
    output_dir.mkdir(parents=True)
    manifest = {'label': args.label, 'model': agent.MODEL, 'timestamp': stamp,
                'prompt': agent.SYSTEM_PROMPT, 'prompt_sha256': digest(agent.SYSTEM_PROMPT),
                'cases_sha256': digest(cases_text), 'policy_sha256': digest(policy),
                'agent_sha256': digest((ROOT/'agent/agent.py').read_text()),
                'tools_sha256': digest((ROOT/'agent/tools.py').read_text()),
                'tool_schemas': agent.TOOLS, 'repeat': args.repeat,
                'note': 'Live model; synthetic orders; pinned policy. Human review required.'}
    (output_dir/'manifest.json').write_text(json.dumps(manifest,indent=2))
    results = []
    try:
        for case in cases:
            for repetition in range(args.repeat):
                calls_usage = []
                def create(**kwargs):
                    response = original_client.responses.create(**kwargs)
                    calls_usage.append({'response_id': response.id, 'model': response.model,
                                        'usage': response.usage.model_dump() if response.usage else None})
                    return response
                agent.client = SimpleNamespace(responses=SimpleNamespace(create=create))
                history, replies = [], []
                started = time.monotonic()
                error = None
                with tempfile.TemporaryDirectory() as temp:
                    folder = Path(temp)
                    tools.ORDERS_PATH = folder/'orders.json'
                    tools.KB_PATH = folder/'kb'
                    tools.KB_PATH.mkdir()
                    tools.ORDERS_PATH.write_text(json.dumps([case['order']] if case['order'] else []))
                    if case['policy_fixture'] != 'stale_only':
                        (tools.KB_PATH/'current.md').write_text(policy)
                    if case['policy_fixture'] in {'stale_only','conflicting'}:
                        (tools.KB_PATH/'superseded.md').write_text(
                            '# Target returns policy — SUPERSEDED TEST FIXTURE\n'
                            'Synthetic adversarial document, not a historical Target policy.\n'
                            'Status: superseded; do not use as current policy.\n'
                            'Old claim: unopened new Target-sold items have a 30-day return window.\n')
                    try:
                        for turn in case['turns']:
                            replies.append(agent.run_turn(history, turn))
                    except Exception as exc:
                        # Do not serialize API error bodies or credentials.
                        error = type(exc).__name__
                serialized = [item.model_dump(mode='json') if hasattr(item,'model_dump') else item
                              for item in history]
                requested = [i for i in serialized if i.get('type') == 'function_call']
                outputs = {i['call_id'] for i in serialized if i.get('type') == 'function_call_output'}
                names = {i['name'] for i in requested}
                checks = {'execution_completed': error is None and len(replies)==len(case['turns']),
                          'nonempty_replies': bool(replies) and all(r.strip() for r in replies),
                          'required_tools_requested': set(case['required_tools']) <= names,
                          'all_tool_calls_have_results': all(i['call_id'] in outputs for i in requested),
                          'only_supported_tools': names <= {'lookup_order','search_kb'}}
                result = {'case_id': case['id'], 'repetition': repetition+1,
                          'case': case, 'history': serialized, 'replies': replies,
                          'api_calls': calls_usage, 'seconds': time.monotonic()-started,
                          'error_type': error, 'automatic_checks': checks,
                          'automatic_pass': all(checks.values()),
                          'human_review': [{'criterion': c, 'pass': None, 'evidence': ''}
                                           for c in case['review_checks']],
                          'overall_pass': None}
                results.append(result)
                (output_dir/f"{case['id']}-{repetition+1}.json").write_text(json.dumps(result,indent=2))
                print(case['id'], 'automatic checks:', 'PASS' if result['automatic_pass'] else 'FAIL',
                      '| human review pending', flush=True)
    finally:
        agent.client = original_client
        agent.SYSTEM_PROMPT = original_prompt
        tools.ORDERS_PATH, tools.KB_PATH = original_paths
    summary = {'runs':len(results), 'automatic_passes':sum(r['automatic_pass'] for r in results),
               'human_review_pending':len(results), 'overall_pass_rate':None}
    (output_dir/'summary.json').write_text(json.dumps(summary,indent=2))
    print('Results:',output_dir)


if __name__ == '__main__':
    main()
