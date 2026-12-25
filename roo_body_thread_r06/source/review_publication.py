"""Audit all tracked candidate files and all reachable Git history, read only."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile


def git(repo, *arguments):
    return subprocess.check_output(['git', '-C', str(repo), *arguments])


def hits(data):
    # Construct path markers so the source code does not match its own audit.
    markers = [('/' + 'Users' + '/').encode(), ('/' + 'home' + '/').encode()]
    patterns = [re.compile(br'-----BEGIN [A-Z ]+PRIVATE KEY-----'),
                re.compile(br'gh[pousr]_[A-Za-z0-9_]{36,}'),
                re.compile(br'AKIA[0-9A-Z]{16}'),
                re.compile(br'sk-proj-[A-Za-z0-9_-]{24,}')]
    return sum(data.count(marker) for marker in markers) + sum(len(p.findall(data)) for p in patterns)


p = argparse.ArgumentParser()
p.add_argument('--repo', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
repo = a.repo.resolve()
names = [n.decode() for n in git(repo, 'ls-tree', '-r', '--name-only', '-z', 'HEAD').split(b'\0') if n]
refs = git(repo, 'for-each-ref', '--format=%(refname) %(objectname)').decode().splitlines()
commits = git(repo, 'rev-list', '--all').decode().splitlines()
authors = sorted(set(git(repo, 'log', '--all', '--format=%an <%ae>').decode().splitlines()))
all_objects = {line.split()[0] for line in git(repo, 'rev-list', '--objects', '--all').decode().splitlines()}
unreachable = git(repo, 'fsck', '--full', '--no-reflogs', '--unreachable').decode().splitlines()
manifest = []
findings = {'secrets_or_private_paths': [], 'image_metadata': [], 'zip_members': {},
            'symlinks': [], 'extended_attributes': [], 'special_names': [],
            'extended_attribute_value_hits': [], 'stl_headers_without_mm': []}
extensions = Counter()
for name in names:
    path = repo / name
    if path.is_symlink():
        findings['symlinks'].append(name)
        continue
    data = path.read_bytes()
    extensions[path.suffix.lower() or '<none>'] += 1
    manifest.append({'path': name, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)})
    if hits(data):
        findings['secrets_or_private_paths'].append(name)
    if re.search(r'(^|/)(\.env|.*\.(?:log|bak|pem|key)$)', name, re.I):
        findings['special_names'].append(name)
    if path.suffix.lower() == '.png':
        chunks = []
        pos = 8
        while pos + 12 <= len(data):
            size = int.from_bytes(data[pos:pos + 4], 'big')
            kind = data[pos + 4:pos + 8].decode('latin1')
            if kind in ('tEXt', 'iTXt', 'zTXt', 'eXIf', 'tIME'):
                chunks.append(kind)
            pos += 12 + size
        if chunks:
            findings['image_metadata'].append({'path': name, 'chunks': chunks})
    if path.suffix.lower() == '.stl' and b'units mm' not in data[:80].lower():
        findings['stl_headers_without_mm'].append(name)
    if path.suffix.lower() == '.zip':
        with zipfile.ZipFile(path) as archive:
            members = archive.namelist()
            findings['zip_members'][name] = members
            for member in members:
                if hits(member.encode()) or hits(archive.read(member)):
                    findings['secrets_or_private_paths'].append(name + '::' + member)
    try:
        attrs = subprocess.check_output(['xattr', str(path)], stderr=subprocess.DEVNULL).decode().splitlines()
    except (subprocess.CalledProcessError, FileNotFoundError):
        attrs = []
    if attrs:
        findings['extended_attributes'].append({'path': name, 'attributes': attrs})
        for attribute in attrs:
            hex_value = subprocess.check_output(['xattr', '-px', attribute, str(path)])
            if hits(bytes.fromhex(hex_value.decode())):
                findings['extended_attribute_value_hits'].append({'path': name, 'attribute': attribute})

for object_id in all_objects:
    if git(repo, 'cat-file', '-t', object_id).strip() != b'blob':
        continue
    if hits(git(repo, 'cat-file', '-p', object_id)):
        findings.setdefault('history_hits', []).append(object_id)

report = {'repo_head': git(repo, 'rev-parse', 'HEAD').decode().strip(),
          'refs': refs, 'commits': commits, 'authors': authors,
          'reachable_object_count': len(all_objects), 'unreachable_objects': unreachable,
          'tracked_file_count': len(names), 'extension_counts': dict(extensions),
          'findings': findings, 'manifest': manifest}
a.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'head': report['repo_head'], 'commits': len(commits),
                  'tracked_files': len(names), 'findings': {k: len(v) for k, v in findings.items()}},
                 ensure_ascii=False))
