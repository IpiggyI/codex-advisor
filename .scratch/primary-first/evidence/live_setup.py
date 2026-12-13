"""Build a disposable CODEX_HOME for the 05 live dispatch; print only paths and key names."""
import json, os, shutil, sys, tomllib
from pathlib import Path
home = Path(sys.argv[1]); repo = Path(sys.argv[2])
user = tomllib.load(open(os.path.expanduser('~/.codex/config.toml'), 'rb'))
provider = user['model_providers'][user['model_provider']]
def value(v):
    if isinstance(v, bool): return 'true' if v else 'false'
    if isinstance(v, str): return json.dumps(v)
    if isinstance(v, list): return '[' + ', '.join(value(x) for x in v) + ']'
    raise TypeError(type(v))
lines = []
for key in ('model_provider', 'forced_login_method', 'model', 'model_reasoning_effort', 'service_tier',
            'suppress_unstable_features_warning'):
    lines.append(f'{key} = {value(user[key])}')
lines += ['approval_policy = "never"', 'sandbox_mode = "read-only"', '',
          f'[model_providers.{user["model_provider"]}]']
lines += [f'{k} = {value(v)}' for k, v in provider.items() if not isinstance(v, dict)]
for k, v in provider.items():
    if isinstance(v, dict):
        lines += ['', f'[model_providers.{user["model_provider"]}.{k}]'] + [f'{a} = {value(b)}' for a, b in v.items()]
lines += ['', '[features]', 'hooks = true', 'multi_agent_v2 = true', '', '[features.code_mode]',
          'direct_only_tool_namespaces = []', '']
(home / 'config.toml').write_text('\n'.join(lines))
shutil.copy2(os.path.expanduser('~/.codex/auth.json'), home / 'auth.json')
os.chmod(home / 'auth.json', 0o600)
source = home.parent / (home.name + '-source')
(source / '.agents/plugins').mkdir(parents=True)
shutil.copy2(repo / '.agents/plugins/marketplace.json', source / '.agents/plugins')
shutil.copytree(repo / 'plugins/codex-advisor', source / 'plugins/codex-advisor',
                ignore=shutil.ignore_patterns('__pycache__'))
(source / 'plugins/codex-advisor/.mcp.json').unlink()
print('config keys:', [l.split(' =')[0] for l in lines if ' = ' in l])
print('source:', source)
