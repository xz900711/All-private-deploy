#!/usr/bin/env python3
"""GHCR online delivery helper (Python 3.9+, Docker Compose v2)."""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ENV = HERE / '.env'
COMPOSE = HERE / 'compose.yaml'
MONITOR = {'WECOM_MONITOR_ENABLED': '0', 'WECOM_MONITOR_BRIDGE_SECRET': '',
           'WECOM_MONITOR_UPSTREAM_URL': '', 'WECOM_MONITOR_SOURCE_ID': ''}
KEYS = ('COMPOSE_PROJECT_NAME', 'PUBLIC_BASE_URL', 'HTTP_BIND', 'HTTP_PORT',
        'DB_PASSWORD', 'MINIO_ACCESS_KEY', 'MINIO_SECRET_KEY', 'LOG_LEVEL')


def public_url(value):
    try:
        url = urlsplit(value)
        _ = url.port
        valid = (url.scheme in ('http', 'https') and url.hostname and
                 not url.username and not url.password and not url.query and
                 not url.fragment and url.path in ('', '/') and
                 not re.search(r'[\s\x00-\x1f#\'$"\\]', value))
    except ValueError:
        valid = False
    if not valid:
        raise argparse.ArgumentTypeError('public URL must be an http(s) origin without path, credentials, query or fragment')
    return value.rstrip('/')


def bind_address(value):
    try:
        ipaddress.ip_address(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError('bind must be an IPv4 or IPv6 address') from exc
    # Brackets are needed in Compose short port syntax for IPv6.
    return '[' + value + ']' if ':' in value else value


def port_number(value):
    port = int(value)
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError('port must be between 1 and 65535')
    return port


def project_name(value):
    if not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,62}', value):
        raise argparse.ArgumentTypeError('project must be 1-63 lowercase letters, digits, hyphens or underscores')
    return value


def init(args):
    if ENV.exists():
        print('Existing .env retained unchanged; initialization skipped.')
        return
    if args.public_url is None:
        raise ValueError('init requires --public-url for a new installation')
    values = dict(zip(KEYS, (args.project, args.public_url, args.bind,
                            str(args.port), secrets.token_hex(24),
                            'private' + secrets.token_hex(6), secrets.token_hex(24), 'info')))
    values.update(MONITOR)
    try:
        fd = os.open(ENV, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        print('Existing .env retained unchanged; initialization skipped.')
        return
    with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as stream:
        stream.write(''.join(key + '=' + value + '\n' for key, value in values.items()))
    print('Created .env with fresh random credentials. Keep a private backup.')


def configuration():
    if not ENV.is_file():
        raise ValueError('Run install.py init --public-url HTTP_OR_HTTPS_ORIGIN first')
    values = {}
    for line in ENV.read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        key, separator, value = line.partition('=')
        if not separator or (key not in KEYS and key not in MONITOR) or key in values:
            raise ValueError('Invalid .env structure; use the generated KEY=value format')
        values[key] = value
    if any(not values.get(key) for key in KEYS):
        raise ValueError('Missing required .env setting')
    project_name(values['COMPOSE_PROJECT_NAME'])
    public_url(values['PUBLIC_BASE_URL'])
    port_number(values['HTTP_PORT'])
    address = values['HTTP_BIND']
    bind_address(address[1:-1] if address.startswith('[') and address.endswith(']') else address)
    if any(not re.fullmatch(r'[A-Za-z0-9_-]+', values[key])
           for key in ('DB_PASSWORD', 'MINIO_ACCESS_KEY', 'MINIO_SECRET_KEY', 'LOG_LEVEL')):
        raise ValueError('Credential and log settings must use unquoted letters, digits, underscores or hyphens')
    return {**MONITOR, **values}


def docker(*args, values=None, capture=False):
    environment = os.environ.copy()
    # Explicitly pin interpolation variables to this installation, overriding the shell.
    if values:
        environment.update(values)
    return subprocess.run(['docker', *args], cwd=HERE, env=environment, check=True,
                          text=True, capture_output=capture)


def compose(values, *args):
    return docker('compose', '--project-name', values['COMPOSE_PROJECT_NAME'],
                  '--env-file', str(ENV), '-f', str(COMPOSE), *args, values=values)


def verify_images():
    services = json.loads(COMPOSE.read_text(encoding='utf-8'))['services']
    references = {service['image'] for service in services.values()}
    lock = json.loads((HERE / 'images.lock.json').read_text(encoding='utf-8'))
    by_reference = {row['reference']: row for row in lock}
    if len(services) != 8 or len(references) != 7 or references != set(by_reference):
        raise ValueError('Expected eight services with seven image references matching images.lock.json')
    for reference in sorted(references):
        row = by_reference[reference]
        result = docker('image', 'inspect', reference, '--format', '{{json .}}', capture=True)
        image = json.loads(result.stdout)
        if image.get('Os') != 'linux' or image.get('Architecture') != 'amd64':
            raise ValueError(f'Image platform mismatch: {reference}; expected linux/amd64')
        # Docker may use the manifest, index or config digest as the local image ID.
        expected = {row['image_id'], row['manifest_digest']}
        expected.update(digest.rsplit('@', 1)[-1] for digest in row['repo_digests'])
        if image.get('Id') not in expected and not set(row['repo_digests']).intersection(image.get('RepoDigests') or []):
            raise ValueError(f'Image digest mismatch: {reference}')
        print(f'OK linux/amd64 {reference}')
    print('Verified seven images for eight services.')


def main(argv=None):
    parser = argparse.ArgumentParser(description='All-private GHCR online installer')
    sub = parser.add_subparsers(dest='action', required=True)
    create = sub.add_parser('init', help='create .env once; retain an existing file unchanged')
    create.add_argument('--public-url', type=public_url)
    create.add_argument('--project', type=project_name, default='all-private')
    create.add_argument('--bind', type=bind_address, default='127.0.0.1')
    create.add_argument('--port', type=port_number, default=18082)
    sub.add_parser('pull', help='pull all seven public images without Docker login')
    up = sub.add_parser('up', help='pull first, then start and wait for health checks')
    up.add_argument('--no-pull', action='store_true', help='explicitly reuse local images without a registry request')
    sub.add_parser('status', help='show this project containers')
    sub.add_parser('stop', help='stop this project without removing volumes')
    sub.add_parser('verify-images', help='inspect seven local images for linux/amd64; pull first')
    args = parser.parse_args(argv)
    try:
        if args.action == 'init':
            init(args)
        elif args.action == 'verify-images':
            verify_images()
        else:
            values = configuration()
            if args.action == 'pull':
                compose(values, 'pull')
            elif args.action == 'up':
                if not args.no_pull:
                    compose(values, 'pull')
                compose(values, 'up', '-d', '--pull', 'never', '--wait', '--wait-timeout', '300')
            elif args.action == 'status':
                compose(values, 'ps', '--all')
            else:
                compose(values, 'stop')
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        # Never print environment values, full subprocess output, or credentials.
        if isinstance(exc, subprocess.CalledProcessError):
            print(f'Docker command failed (exit {exc.returncode}); check Docker, network and whether all seven registry packages are Public.', file=sys.stderr)
        elif isinstance(exc, OSError):
            print('File or Docker executable unavailable; check installation files and Docker PATH.', file=sys.stderr)
        else:
            print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
