import json


import os


from pathlib import Path


import queue
import re


import shutil


import subprocess


import threading


import time


import pytest


ROOT = Path(__file__).resolve().parents[1]


PLUGIN = ROOT / 'plugins/diffliquidtwin'


def test_marketplace_resolves_the_thin_codex_plugin():
    catalog = json.loads((ROOT / '.agents/plugins/marketplace.json').read_text())
    entry = next(item for item in catalog['plugins'] if item['name'] == 'diffliquidtwin')
    assert entry['source']['path'].startswith('./')
    assert (ROOT / entry['source']['path']).resolve() == PLUGIN
    manifest = json.loads((PLUGIN / '.codex-plugin/plugin.json').read_text())
    assert manifest['name'] == 'diffliquidtwin'
    assert manifest['version'] == '0.5.12'
    assert entry['version'] == manifest['version']
    assert (PLUGIN / 'skills/diffliquidtwin/SKILL.md').is_file()
    for field in ('logo', 'logoDark', 'composerIcon', 'composerIconDark'):
        assert (PLUGIN / manifest['interface'][field]).is_file()
    # Package contents are an installation contract: no local runtime or UI can
    # hide a deployment error by taking the place of the service-owned App.
    assert {path.name for path in PLUGIN.iterdir()} == {
        '.codex-plugin', '.mcp.json', 'skills', 'assets', 'README.md', 'GETTING_STARTED.md'}


@pytest.mark.parametrize('relative_path', [
    'README.md',
    'SOURCE.md',
    'plugins/diffliquidtwin/README.md',
    'plugins/diffliquidtwin/GETTING_STARTED.md',
    'plugins/diffliquidtwin/skills/diffliquidtwin/SKILL.md',
    'plugins/diffliquidtwin/skills/diffliquidtwin/references/advanced.md',
])
def test_source_version_matrix_matches_packaged_release(relative_path):
    # Source compatibility is distinct from deployment evidence. Check the
    # published matrix against the actual client manifest, across all guides.
    manifest = json.loads((PLUGIN / '.codex-plugin/plugin.json').read_text())
    expected = {'Plugin': manifest['version'], 'Platform': '0.13.11', 'Engine': '0.12.8'}
    text = (ROOT / relative_path).read_text()
    pairs = re.findall(r'\b(Plugin|Platform|Engine)\s+\*{0,2}(\d+\.\d+\.\d+)\b', text)
    observed = {product: {version for name, version in pairs if name == product}
                for product in expected}
    assert observed == {product: {version} for product, version in expected.items()}


def test_installed_codex_parser_discovers_the_skill_and_remote_server(tmp_path):
    codex = shutil.which('codex')
    if codex is None:
        pytest.skip('Codex CLI is required for native plugin-loader acceptance')
    # Exercise the consumer: unsupported manifest fields otherwise produce an
    # apparently valid plugin with an empty server list. No user config/login
    # is read or changed, and plugin/read never connects to the MCP endpoint.
    codex_state = tmp_path / 'codex-state'
    codex_state.mkdir()
    replies = queue.Queue()
    with (tmp_path / 'codex-stderr.log').open('w') as log:
        process = subprocess.Popen([codex, 'app-server'], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=log, text=True, bufsize=1,
            cwd=tmp_path, env=dict(os.environ, CODEX_HOME=str(codex_state)))

        def read_lines():
            for line in process.stdout:
                try:
                    replies.put(json.loads(line))
                except json.JSONDecodeError:
                    continue

        reader = threading.Thread(target=read_lines, daemon=True)
        reader.start()

        def request(request_id, method, params):
            process.stdin.write(json.dumps(dict(id=request_id, method=method, params=params)) + '\n')
            process.stdin.flush()
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                response = replies.get(timeout=max(.1, deadline-time.monotonic()))
                if response.get('id') == request_id:
                    assert 'error' not in response, response
                    return response['result']
            raise TimeoutError(f'Codex did not answer {method}')

        try:
            request(1, 'initialize', dict(clientInfo=dict(name='dlt-package-test', version='1'),
                                          capabilities=dict(experimentalApi=True)))
            process.stdin.write('{"method":"initialized","params":{}}\n')
            process.stdin.flush()
            result = request(2, 'plugin/read', dict(
                marketplacePath=str(ROOT / '.agents/plugins/marketplace.json'), pluginName='diffliquidtwin'))
            plugin = result['plugin']
            assert plugin['mcpServers'] == ['diffliquidtwin']
            skill = next(skill for skill in plugin['skills']
                         if Path(skill['path']).resolve() == PLUGIN / 'skills/diffliquidtwin/SKILL.md')
            assert skill['enabled'] is True
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            reader.join(timeout=2)

