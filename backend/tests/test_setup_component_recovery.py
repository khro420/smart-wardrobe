"""Pinned component recovery; mocks only, never downloads or initializes AI."""
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import importlib.util
import os
import subprocess
import pytest


@pytest.fixture
def installer():
    path=Path(__file__).parents[1]/'scripts/setup_vtoff.py'
    spec=importlib.util.spec_from_file_location('isolated_siglip_installer',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def test_exact_pinned_identity(installer):
    assert installer.SIGLIP_REVISION=='753a949581523b60257d93e18391e8c27f72eb22'
    assert installer.SIGLIP_WEIGHT_SIZE==815215944
    assert installer.SIGLIP_WEIGHT_SHA256=='4ef724068f6b603c8f15937d9b93b36bbda92677e747b599dd950b6b74721ca7'


def test_component_downloads_only_missing_files_and_preserves_other_models(installer,tmp_path,monkeypatch):
    blobs={'config.json':b'cpu config','preprocessor_config.json':b'cpu processor'}
    monkeypatch.setattr(installer,'SIGLIP_METADATA',{name:(len(blob),sha256(blob).hexdigest()) for name,blob in blobs.items()})
    calls=[]
    def metadata(**kw):
        assert kw['repo_id']==installer.SIGLIP_REPO and kw['revision']==installer.SIGLIP_REVISION
        calls.append(kw['filename']);(kw['local_dir']/kw['filename']).write_bytes(blobs[kw['filename']])
    def weights(path,url,size,digest):
        assert installer.SIGLIP_REVISION in url and size==815215944 and digest==installer.SIGLIP_WEIGHT_SHA256
        path.write_bytes(b'cpu fake');return path
    monkeypatch.setattr(installer,'hf_hub_download',metadata);monkeypatch.setattr(installer,'download_weight',weights)
    other=tmp_path/'tryoffdiffv2_multi.pth';other.write_bytes(b'unchanged')
    result=installer.install_siglip(tmp_path)
    assert len(result)==3 and calls==list(blobs) and other.read_bytes()==b'unchanged'
    installer.install_siglip(tmp_path);assert calls==list(blobs)
    result[0].write_bytes(b'tampered')
    with pytest.raises(RuntimeError,match='metadata differs'):installer.install_siglip(tmp_path)


def test_disk_failure_precedes_download(installer,tmp_path,monkeypatch):
    monkeypatch.setattr(installer.shutil,'disk_usage',lambda path:SimpleNamespace(free=1))
    monkeypatch.setattr(installer,'hf_hub_download',lambda **kw:pytest.fail('No download under low disk'))
    with pytest.raises(RuntimeError,match='disk space'):installer.install_siglip(tmp_path)


@pytest.mark.skipif(os.name!='nt',reason='Windows native-file locking')
def test_setup_preflight_detects_locked_native_before_installation(tmp_path):
    setup=Path(__file__).parents[2]/'scripts/Setup-Windows.ps1'
    script=tmp_path/'native-lock.ps1'
    script.write_text(r'''
param($Setup,$Fixture)
$ErrorActionPreference='Stop'
$ast=[Management.Automation.Language.Parser]::ParseFile($Setup,[ref]$null,[ref]$null)
$fn=$ast.Find({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Assert-FrontendNativeModulesAvailable'},$true)
. ([ScriptBlock]::Create($fn.Extent.Text))
$modules=Join-Path $Fixture 'node_modules/mock-native'
New-Item -ItemType Directory -Path $modules -Force | Out-Null
$target=Join-Path $modules 'test.node'
[IO.File]::WriteAllText($target,'CPU test file, not executable')
Assert-FrontendNativeModulesAvailable $Fixture
$held=[IO.File]::Open($target,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
$blocked=$false
try {Assert-FrontendNativeModulesAvailable $Fixture} catch {$blocked=$_.Exception.Message.Contains('No dependency, configuration or database installation has started')}
finally {$held.Dispose()}
if(-not $blocked){throw 'Locked native dependency was not rejected'}
Assert-FrontendNativeModulesAvailable $Fixture
'locked refused; unlocked accepted; setup not executed'
''',encoding='utf-8')
    result=subprocess.run(['powershell.exe','-NoProfile','-File',str(script),str(setup),str(tmp_path/'frontend')],capture_output=True,text=True,timeout=20)
    assert result.returncode==0,result.stderr
    source=setup.read_text()
    assert source.index("Assert-FrontendNativeModulesAvailable (Join-Path")<source.index('-m pip')<source.index('& npm.cmd')


@pytest.mark.skipif(os.name!='nt',reason='Windows mapped native module')
def test_setup_refuses_mapped_native_module_even_when_read_is_permitted(tmp_path):
    # A real CPU-only Node native-module load, no app service or model.
    root=Path(__file__).parents[2]
    module=root/'frontend/node_modules/lightningcss-win32-x64-msvc/lightningcss.win32-x64-msvc.node'
    if not module.is_file():pytest.skip('Install frontend locked dependencies first')
    # Use a private copy, so no running application or installed dependency is changed.
    import shutil
    copied=tmp_path/'frontend/node_modules/test.node';copied.parent.mkdir(parents=True)
    shutil.copyfile(module,copied)
    worker=subprocess.Popen(['node.exe','-e',"require(process.argv[1]);console.log('ready');process.stdin.resume();",str(copied)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        assert worker.stdout.readline().strip()=='ready'
        script=tmp_path/'mapped-check.ps1'
        script.write_text(r'''
param($Setup,$Fixture)
$ErrorActionPreference='Stop'
$ast=[Management.Automation.Language.Parser]::ParseFile($Setup,[ref]$null,[ref]$null)
$fn=$ast.Find({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Assert-FrontendNativeModulesAvailable'},$true)
. ([ScriptBlock]::Create($fn.Extent.Text))
$target=Join-Path $Fixture 'node_modules/test.node'
$read=[IO.File]::Open($target,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::None)
$read.Dispose()
try {Assert-FrontendNativeModulesAvailable $Fixture} catch {if($_.Exception.Message.Contains('No dependency')){exit 0};throw}
throw 'Mapped native module was not blocked'
''',encoding='utf-8')
        check=subprocess.run(['powershell.exe','-NoProfile','-File',str(script),str(root/'scripts/Setup-Windows.ps1'),str(tmp_path/'frontend')],capture_output=True,text=True,timeout=20)
        assert check.returncode==0,check.stderr
    finally:
        worker.stdin.close()
        try:worker.wait(timeout=5)
        except subprocess.TimeoutExpired:worker.terminate();worker.wait(timeout=5)
