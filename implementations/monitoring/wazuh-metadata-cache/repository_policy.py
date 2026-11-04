#!/usr/bin/python3
"""Keep enabled Rocky metadata mirrors on verified HTTPS; no package changes."""
import argparse
import configparser
import os
from pathlib import Path
import re
import stat
import tempfile
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

FILES = ('rocky.repo', 'rocky-extras.repo')
REPOS = frozenset(('baseos', 'appstream', 'extras'))


def secure_text(text):
    config = configparser.ConfigParser(interpolation=None, strict=True)
    config.read_string(text)
    replacements = {}
    for name in config.sections():
        section = config[name]
        if name not in REPOS or not section.getboolean('enabled', fallback=True):
            continue
        if not section.getboolean('gpgcheck', fallback=False):
            raise ValueError('signature verification must remain enabled')
        url = urlsplit(section.get('mirrorlist', ''))
        if (url.scheme != 'https' or url.hostname != 'mirrors.rockylinux.org'
                or url.path != '/mirrorlist' or url.username or url.password
                or url.fragment or url.port is not None):
            raise ValueError('unrecognized official mirror selector')
        query = parse_qsl(url.query, keep_blank_values=True)
        if set(k for k, _ in query) - {'arch', 'repo', 'protocol'}:
            raise ValueError('unexpected selector parameter')
        if any(sum(k == name for k, _ in query) != 1 for name in ('arch', 'repo')):
            raise ValueError('missing or duplicate selector parameter')
        query = [(k, v) for k, v in query if k != 'protocol'] + [('protocol', 'https')]
        replacements[name] = urlunsplit(url._replace(query=urlencode(query, safe='$')))
    section = None
    output = []
    replaced = set()
    for line in text.splitlines(keepends=True):
        match = re.match(r'^\s*\[([^]]+)\]\s*(?:[#;].*)?$', line.rstrip('\r\n'))
        if match:
            section = match.group(1)
        if section in replacements and re.match(r'^\s*mirrorlist\s*=', line):
            newline = '\r\n' if line.endswith('\r\n') else '\n' if line.endswith('\n') else ''
            prefix = line.split('=', 1)[0]
            line = prefix + '=' + replacements[section] + newline
            replaced.add(section)
        output.append(line)
    if replaced != set(replacements):
        raise ValueError('ambiguous mirror configuration')
    return ''.join(output), sorted(replaced)


def apply(directory, check=False):
    directory = Path(directory)
    dst = directory.lstat()
    if not stat.S_ISDIR(dst.st_mode) or dst.st_uid != 0 or dst.st_mode & 0o022:
        raise ValueError('repository directory must be a protected root-owned directory')
    prepared = []
    for name in FILES:
        path = directory / name
        st = path.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_uid != 0 or st.st_mode & 0o022:
            raise ValueError('repository file must be regular and root protected')
        if st.st_size > 262144:
            raise ValueError('repository file exceeds limit')
        old = path.read_text()
        new, repos = secure_text(old)
        prepared.append((path, st, old, new, repos))
    changed = []
    for path, st, old, new, repos in prepared:
        if old == new:
            continue
        changed.append(path.name)
        if check:
            continue
        fd, name = tempfile.mkstemp(prefix='.daemon-repo-', dir=directory)
        try:
            os.fchmod(fd, stat.S_IMODE(st.st_mode))
            os.fchown(fd, st.st_uid, st.st_gid)
            with os.fdopen(fd, 'w') as stream:
                stream.write(new)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(name, path)
        finally:
            if os.path.exists(name):
                os.unlink(name)
    if check and changed:
        raise ValueError('official repositories require HTTPS mirror policy')
    return {'changed_files': changed, 'repositories': sorted({n for x in prepared for n in x[4]})}


def main():
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument('--directory', default='/etc/yum.repos.d')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    print(json.dumps(apply(args.directory, args.check)))


if __name__ == '__main__':
    main()
