"""Map repository-level Codex instructions without reading their contents."""
import argparse
import json
from pathlib import Path


def chain(root, target):
    root = Path(root).resolve(strict=True)
    current = (root / target).resolve(strict=True)
    if not current.is_dir():
        raise ValueError('target must be a directory')
    parts = current.relative_to(root).parts
    result = []
    directory = root
    for part in ('', *parts):
        directory /= part
        for name in ('AGENTS.override.md', 'AGENTS.md'):
            candidate = directory / name
            if not candidate.is_symlink() and candidate.is_file() and candidate.stat().st_size:
                result.append(candidate.relative_to(root).as_posix())
                break
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directories', nargs='+', help='directories relative to the repository root')
    parser.add_argument('--root', default='.')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--diff', action='store_true', help='compare two directory chains')
    args = parser.parse_args()
    if args.diff and len(args.directories) != 2:
        parser.error('--diff needs two directories')
    try:
        rows = [chain(args.root, path) for path in args.directories]
    except (ValueError, OSError, RuntimeError) as error:
        parser.error(str(error))
    if args.diff:
        before, after = rows
        data = {'removed': [x for x in before if x not in after],
                'added': [x for x in after if x not in before]}
    else:
        data = dict(zip(args.directories, rows))
    if args.json:
        print(json.dumps(data, indent=2))
    else:
        for label, paths in data.items():
            print(label)
            for path in paths or ['(none)']:
                print('  ' + path)


if __name__ == '__main__':
    main()
