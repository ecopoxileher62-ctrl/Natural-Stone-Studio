"""Match accepted images and historical script fingerprints through archive members."""
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

here = Path(__file__).resolve().parent
locked = json.loads((here / 'manifest.json').read_bytes())['approved_png']
source = json.loads((here / 'historical-source.json').read_bytes())['entries']
known = {x['sha256']: x['path'] for x in locked + source if x['path'].endswith(('.png', '.py'))}
sizes = {x['bytes'] for x in locked + source if x['sha256'] in known}
terms = ('a-balanced', 'b-balanced', 'stone-irregular-review', 'balanced_stone_review',
         'balanced_stone_geometry', 'a-contact-fit', 'b-staggered')
report = dict(archives=0, files=0, matches=[], mentions=[], named_hits=[], cad=[])
text_extensions = {'.txt', '.md', '.json', '.log', '.py', '.toml', '.xml', '.yaml', '.yml', '.ps1', '.sh'}


def scan(archive, prefix='', depth=0):
    report['archives'] += 1
    for member in archive.infolist():
        if member.is_dir():
            continue
        report['files'] += 1
        name = prefix + member.filename
        suffix = PurePosixPath(member.filename).suffix.lower()
        if any(term in member.filename.casefold() for term in terms):
            report['named_hits'].append(name)
        if not depth and suffix in {'.dxf', '.dwg'}:
            report['cad'].append(name)
        if member.file_size in sizes or suffix in text_extensions or suffix in {'.zip', '.whl', '.docx'}:
            data = archive.read(member)
            digest = hashlib.sha256(data).hexdigest()
            if digest in known:
                report['matches'].append({'member': name, 'locked': known[digest]})
            if suffix in text_extensions:
                lower = data.lower()
                hits = [term for term in terms if term.encode() in lower]
                if hits:
                    report['mentions'].append({'member': name, 'terms': hits})
            if suffix in {'.zip', '.whl', '.docx'}:
                assert depth < 6, name
                with zipfile.ZipFile(io.BytesIO(data)) as nested:
                    scan(nested, name + '!', depth + 1)


with zipfile.ZipFile(sys.argv[1]) as root:
    scan(root)
(here / 'handoff-provenance.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print({key: len(value) if isinstance(value, list) else value for key, value in report.items()})
