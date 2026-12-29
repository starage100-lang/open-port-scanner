"""Run the real test suite and emit versioned, machine-readable evidence."""
import argparse
import json
from pathlib import Path
import platform
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--require-no-skips', action='store_true', help='Fail when any test cannot run, including IPv6 loopback')
    args = parser.parse_args()
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    summary = {
        'platform': platform.platform(),
        'python': platform.python_version(),
        'tests_run': result.testsRun,
        'failures': len(result.failures),
        'errors': len(result.errors),
        'skipped': [{'test': str(test), 'reason': reason} for test, reason in result.skipped],
        'successful': result.wasSuccessful() and not (args.require_no_skips and result.skipped),
    }
    (ROOT / 'test-results.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print('TEST_SUMMARY_JSON=' + json.dumps(summary))
    return 0 if summary['successful'] else 1


if __name__ == '__main__':
    sys.exit(main())
