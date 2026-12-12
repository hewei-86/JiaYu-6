import re
import subprocess
from pathlib import Path

def unsafe(path):
    if path.name in {'.env','.env.production','.env.local'} or path.suffix in {'.key','.pem','.p12'}:
        return True
    if path.suffix not in {'.ts','.vue','.js','.py','.yml','.yaml','.json','.sh'}:
        return False
    return bool(re.search(rb'sk-[\w.-]{24,}|-----BEGIN (?:RSA )?PRIVATE KEY-----|push\.spug\.cc/sms/[\w-]{15,}', path.read_bytes()))

if __name__ == '__main__':
    files = subprocess.check_output(['git','ls-files','-z']).decode().split('\0')
    bad = [f for f in files if f and Path(f).is_file() and unsafe(Path(f))]
    if bad:
        raise SystemExit('Check sensitive configuration: '+', '.join(bad))
