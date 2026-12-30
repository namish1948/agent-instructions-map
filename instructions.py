"""Map repository-level Codex instructions without reading their contents."""
import argparse
import json
from pathlib import Path


def candidate_names(fallbacks=()):
    names = ['AGENTS.override.md', 'AGENTS.md']
    for name in fallbacks:
        if (not isinstance(name, str) or not name or name in ('.', '..')
                or any(char in name for char in ('/', '\\', ':', '\x00'))):
            raise ValueError('fallback must be a filename within each directory')
        if name not in names:
            names.append(name)
    return names


def explain(root, target, fallbacks=()):
    names = candidate_names(fallbacks)
    root = Path(root).resolve(strict=True)
    current = (root / target).resolve(strict=True)
    if not current.is_dir():
        raise ValueError('target must be a directory')
    parts = current.relative_to(root).parts
    result = []
    directory = root
    for part in ('', *parts):
        directory /= part
        selected = None
        for name in names:
            candidate = directory / name
            if candidate.is_symlink():
                reason = 'symlink'
            elif not candidate.exists():
                reason = 'missing'
            elif not candidate.is_file():
                reason = 'not a file'
            elif not candidate.stat().st_size:
                reason = 'empty'
            elif selected:
                reason = ('shadowed by override' if selected == 'AGENTS.override.md'
                          else f'shadowed by {selected}')
            else:
                reason = 'selected'
                selected = name
            result.append((candidate.relative_to(root).as_posix(), reason))
    return result


def chain(root, target, fallbacks=()):
    return [path for path, reason in explain(root, target, fallbacks) if reason == 'selected']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directories', nargs='+', help='directories relative to the repository root')
    parser.add_argument('--root', default='.')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--fallback', action='append', default=[], metavar='FILENAME',
                        help='custom instruction filename; repeat in configured priority order')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--explain', action='store_true', help='show why each candidate was selected or skipped')
    mode.add_argument('--diff', action='store_true', help='compare two directory chains')
    args = parser.parse_args()
    if args.diff and len(args.directories) != 2:
        parser.error('--diff needs two directories')
    try:
        inspect = explain if args.explain else chain
        rows = [inspect(args.root, path, args.fallback) for path in args.directories]
    except (ValueError, OSError, RuntimeError) as error:
        parser.error(str(error))
    if args.diff:
        before, after = rows
        data = {'removed': [x for x in before if x not in after],
                'added': [x for x in after if x not in before]}
    else:
        if args.explain:
            rows = [dict(row) for row in rows]
        data = dict(zip(args.directories, rows))
    if args.json:
        print(json.dumps(data, indent=2))
    else:
        for label, paths in data.items():
            print(label)
            if args.explain:
                paths = paths.items()
            for path in paths or ['(none)']:
                if args.explain:
                    print(f'  {path[0]} ({path[1]})')
                else:
                    print('  ' + path)


if __name__ == '__main__':
    main()
