import base64
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from project_store import read_project, save_project
import subprocess
import sys
from cryptography.hazmat.primitives import serialization
from updater import canonical, check_and_stage, installer_arguments, release_notes, verify_manifest, verified_file, version_tuple


class DesktopSafetyTests(unittest.TestCase):
    def test_project_preserves_audio_and_rejects_archive_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'song.melodex'
            state={'form':{'brief':'Şarkı fikrim'},'theme':'Stüdyo'}
            save_project(path,state,b'RIFF-source',b'RIFF-reference')
            restored,files=read_project(path)
            self.assertEqual(restored,state)
            self.assertEqual(files['source.wav'],b'RIFF-source')
            with zipfile.ZipFile(path,'w') as archive:
                archive.writestr('../outside.txt','bad')
                archive.writestr('project.json',json.dumps({'application':'Melodex','format_version':1,'state':state}))
            with self.assertRaises(ValueError):read_project(path)
            self.assertFalse((Path(folder).parent/'outside.txt').exists())

    def test_signed_update_rejects_tampering_and_wrong_host(self):
        key=Ed25519PrivateKey.generate()
        public=key.public_key().public_bytes_raw()
        payload={'version':'1.0.1','url':'https://github.com/endisch/melodex-releases/releases/download/v1.0.1/Melodex-Setup-1.0.1-x64.exe','size':1000001,'sha256':'0'*64}
        def signed(value):return {'payload':value,'signature':base64.b64encode(key.sign(canonical(value))).decode()}
        self.assertEqual(verify_manifest(signed(payload),public),payload)
        document=signed(payload.copy());document['payload']['version']='9.0.0'
        with self.assertRaises(Exception):verify_manifest(document,public)
        with self.assertRaises(ValueError):verify_manifest(signed({**payload,'url':'https://example.org/run.exe'}),public)
        self.assertGreater(version_tuple('1.0.10'),version_tuple('1.0.9'))

    def test_installer_integrity_check(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'setup.exe';path.write_bytes(b'example')
            payload={'size':7,'sha256':hashlib.sha256(b'example').hexdigest()}
            self.assertTrue(verified_file(path,payload))
            path.write_bytes(b'changed')
            self.assertFalse(verified_file(path,payload))

    def test_background_update_progress_cache_and_tamper_rejection(self):
        key = Ed25519PrivateKey.generate()
        public = key.public_key().public_bytes_raw()
        installer = b'MZ' + b'x' * 1_000_000
        payload = {'version': '1.0.3', 'url': 'https://github.com/endisch/melodex-releases/releases/download/v1.0.3/Melodex-Setup-1.0.3-x64.exe',
                   'size': len(installer), 'sha256': hashlib.sha256(installer).hexdigest()}
        manifest = json.dumps({'payload': payload, 'signature': base64.b64encode(key.sign(canonical(payload))).decode()}).encode()
        def response(content, url):
            stream = io.BytesIO(content)
            stream.url = url
            return stream
        with tempfile.TemporaryDirectory() as folder:
            progress = []
            with patch('updater.urllib.request.urlopen', side_effect=[response(manifest, 'https://www.melodex.org/updates/windows.json'), response(installer, payload['url'])]):
                target, info = check_and_stage('1.0.2', public, folder, on_progress=progress.append)
            self.assertTrue(verified_file(target, info))
            self.assertEqual(progress[0]['received'], 0)
            self.assertEqual(progress[-1]['received'], len(installer))
            with patch('updater.urllib.request.urlopen', return_value=response(manifest, 'https://www.melodex.org/updates/windows.json')) as request:
                cached, _ = check_and_stage('1.0.2', public, folder)
                self.assertEqual(cached, target)
                self.assertEqual(request.call_count, 1)
            with patch('updater.urllib.request.urlopen', return_value=response(manifest, 'https://www.melodex.org/updates/windows.json')):
                self.assertIsNone(check_and_stage('1.0.3', public, folder))
        with tempfile.TemporaryDirectory() as folder:
            with patch('updater.urllib.request.urlopen', side_effect=[response(manifest, 'https://www.melodex.org/updates/windows.json'), response(b'bad', payload['url'])]):
                with self.assertRaises(ValueError):
                    check_and_stage('1.0.2', public, folder)
            self.assertEqual(list(Path(folder).iterdir()), [])


class UpdateExperienceTests(unittest.TestCase):
    def test_installer_arguments_relaunch_only_when_requested(self):
        quiet=installer_arguments()
        self.assertEqual(quiet,['/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-'])
        self.assertEqual(installer_arguments(True),quiet+['/RELAUNCH=1'])
        iss=(Path(__file__).parent/'Melodex.iss').read_text(encoding='utf-8')
        self.assertIn("{param:RELAUNCH|0}",iss)
        self.assertIn('Check: RelaunchRequested',iss)
        # The relaunch entry must not be a postinstall entry, or silent installs would skip it.
        entry=[line for line in iss.splitlines() if 'Check: RelaunchRequested' in line][0]
        self.assertNotIn('postinstall',entry)

    def test_release_notes_are_plain_trimmed_text(self):
        self.assertEqual(release_notes({'notes':'  Yeni sürüm\r\n\r\n\r\n\r\nİkinci satır  '}),'Yeni sürüm\n\nİkinci satır')
        self.assertEqual(release_notes({'notes':'x'*900},limit=100),'x'*99+'…')
        self.assertEqual(release_notes({}),'')
        self.assertEqual(release_notes({'notes':7}),'')

    def test_notes_are_signed_and_bounded(self):
        key=Ed25519PrivateKey.generate();public=key.public_key().public_bytes_raw()
        payload={'version':'2.1.0','url':'https://github.com/endisch/melodex-releases/releases/download/v2.1.0/Melodex-Setup-2.1.0-x64.exe','size':1000001,'sha256':'a'*64,'notes':'Şimdi yeniden başlat düğmesi eklendi.'}
        def signed(value):return {'payload':value,'signature':base64.b64encode(key.sign(canonical(value))).decode()}
        self.assertEqual(verify_manifest(signed(payload),public)['notes'],payload['notes'])
        tampered=signed(payload);tampered['payload']['notes']='Başka bir metin'
        with self.assertRaises(Exception):verify_manifest(tampered,public)
        with self.assertRaises(ValueError):verify_manifest(signed({**payload,'notes':'x'*2001}),public)
        with self.assertRaises(ValueError):verify_manifest(signed({**payload,'notes':['liste']}),public)

    def test_release_manifest_tool_writes_verifiable_notes(self):
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder);key=Ed25519PrivateKey.generate()
            (folder/'key.pem').write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
            installer=folder/'Melodex-Setup-2.1.0-x64.exe';installer.write_bytes(b'MZ'+b'x'*1_000_000)
            (folder/'notes.txt').write_text('Güncelleme sonrası Melodex kendiliğinden açılır.\n',encoding='utf-8')
            output=folder/'windows.json'
            subprocess.run([sys.executable,'release_manifest.py','--key',str(folder/'key.pem'),'--installer',str(installer),'--version','2.1.0','--notes-file',str(folder/'notes.txt'),'--output',str(output)],cwd=Path(__file__).parent,check=True,capture_output=True)
            payload=verify_manifest(json.loads(output.read_text(encoding='utf-8')),key.public_key().public_bytes_raw())
            self.assertEqual(payload['notes'],'Güncelleme sonrası Melodex kendiliğinden açılır.')
            self.assertEqual(payload['sha256'],hashlib.sha256(installer.read_bytes()).hexdigest())
            subprocess.run([sys.executable,'release_manifest.py','--key',str(folder/'key.pem'),'--installer',str(installer),'--version','2.1.0','--output',str(output)],cwd=Path(__file__).parent,check=True,capture_output=True)
            self.assertEqual(json.loads(output.read_text(encoding='utf-8'))['payload']['notes'],'Melodex Windows aranjman stüdyosu.')

class ReleasePipelineTests(unittest.TestCase):
    def test_version_is_read_from_the_app_source_and_tags_compare_numerically(self):
        from yayinla import source_version,tag_version
        self.assertEqual(source_version("import x\nVERSION = '2.10.3'\n"),'2.10.3')
        self.assertIsNone(source_version("VERSION = 'dev'\n"))
        self.assertEqual(source_version((Path(__file__).parent/'melodex_windows.py').read_text(encoding='utf-8')),
                         (Path(__file__).parent/'version.txt').read_text(encoding='utf-8').split("'FileVersion','")[1].split("'")[0])
        self.assertGreater(tag_version('v2.10.0'),tag_version('v2.9.9'))
        with self.assertRaises(ValueError):tag_version('2.1.0')

    def test_repository_versions_agree_with_the_next_release(self):
        from yayinla import check_versions,declared_versions,PipelineError
        root=Path(__file__).resolve().parent.parent
        versions=declared_versions(root)
        self.assertEqual(len(set(versions.values())),1,versions)
        version=next(iter(versions.values()))
        check_versions(root,version)
        with self.assertRaises(PipelineError):check_versions(root,'9.9.9')

    def test_release_decisions(self):
        from yayinla import decide
        self.assertEqual(decide((2,1,0),False,(2,0,0),0,False),'build')
        self.assertEqual(decide((2,1,0),False,(2,0,0),2,False),'skip')
        self.assertEqual(decide((2,1,0),False,(2,0,0),2,True),'build')
        self.assertEqual(decide((2,1,0),True,(2,0,0),0,False),'feed')
        self.assertEqual(decide((2,1,0),True,(2,0,0),2,False),'skip')
        self.assertEqual(decide((2,1,0),True,(2,0,0),2,True),'feed')
        self.assertEqual(decide((2,1,0),True,None,0,False),'feed')
        self.assertEqual(decide((2,1,0),True,(2,1,0),0,False),'skip')
        self.assertEqual(decide((2,0,0),True,(2,1,0),0,False),'skip')

    def test_notes_and_release_body_are_bounded(self):
        from yayinla import clean_notes,release_body
        self.assertEqual(clean_notes('',' 2.1.0'.strip()),'Melodex 2.1.0')
        self.assertEqual(clean_notes('a\r\n\r\n\r\n\r\nb','2.1.0'),'a\n\nb')
        self.assertEqual(len(clean_notes('ş'*5000,'2.1.0')),1800)
        self.assertIn('abc123',release_body('2.1.0','Notlar','abc123'))

    def test_signing_key_must_match_the_pinned_public_key(self):
        from yayinla import public_hex_from_pem
        with tempfile.TemporaryDirectory() as folder:
            key=Ed25519PrivateKey.generate();path=Path(folder)/'k.pem'
            path.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
            self.assertEqual(public_hex_from_pem(path),key.public_key().public_bytes_raw().hex())
        pinned=(Path(__file__).parent/'update-public-key.hex').read_text(encoding='ascii').strip()
        self.assertEqual(len(bytes.fromhex(pinned)),32)

if __name__=='__main__':unittest.main()
