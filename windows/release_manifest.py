"""Sign a release with a private key kept outside the repository and EXE."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from updater import canonical

parser=argparse.ArgumentParser()
parser.add_argument('--key',type=Path,required=True)
parser.add_argument('--installer',type=Path,required=True)
parser.add_argument('--version',required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--notes',default='')
parser.add_argument('--notes-file',type=Path)
args=parser.parse_args()
notes=args.notes_file.read_text(encoding='utf-8').strip() if args.notes_file else args.notes.strip()
notes=notes or 'Melodex Windows aranjman stüdyosu.'
if len(notes)>2000:raise SystemExit('Sürüm notları 2000 karakteri aşıyor.')
key=serialization.load_pem_private_key(args.key.read_bytes(),password=None)
with args.installer.open('rb') as stream:
    digest=hashlib.file_digest(stream,'sha256').hexdigest()
payload={'version':args.version,'url':f'https://github.com/endisch/melodex-releases/releases/download/v{args.version}/Melodex-Setup-{args.version}-x64.exe','sha256':digest,'size':args.installer.stat().st_size,'notes':notes}
document={'payload':payload,'signature':base64.b64encode(key.sign(canonical(payload))).decode()}
args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_text(json.dumps(document,ensure_ascii=False,indent=2),encoding='utf-8')
print('Signed update manifest created.')
