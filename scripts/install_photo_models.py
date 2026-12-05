"""Install the catalog's pinned Keras files from GitHub or a local datasets checkout."""
import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from urllib.request import urlopen


def install(source=None):
    root = Path(__file__).resolve().parents[1]
    catalog = json.loads((root / 'config/photo_models.json').read_text(encoding='utf-8'))
    folder = root / 'runtime/photo_models'
    folder.mkdir(parents=True, exist_ok=True)
    for model in catalog['models']:
        target = folder / (model['id'] + '.keras')
        expected = model['sha256']
        if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == expected:
            print(f"{model['id']} · verified")
            continue
        if source is None:
            url = f"https://raw.githubusercontent.com/{catalog['repository']}/{catalog['revision']}/{model['source']}"
            incoming = urlopen(url, timeout=90)
        else:
            incoming = (source / model['source']).open('rb')
        with incoming, tempfile.TemporaryDirectory(dir=folder) as staging:
            path = Path(staging) / target.name
            with path.open('wb') as output:
                shutil.copyfileobj(incoming, output)
            if path.stat().st_size != model['bytes'] or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError(f"{model['id']}: downloaded file does not match the model catalog")
            path.replace(target)
        print(f"{model['id']} · installed")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, help='Local mediflow-datasets checkout')
    install(parser.parse_args().source)
