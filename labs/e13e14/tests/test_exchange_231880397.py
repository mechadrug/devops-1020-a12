"""Receiver-side exchange contract for the A12 -> B12 handoff (231880397).

consume_on_b.py is the only place where A12's exchange bundle is read by a
receiver, and the B12 sign-off of E13 rests on it. Its guarantees are:
the whole manifest is re-hashed before anything is imported, the received
envelope must keep A's original job/trace/URI digest, and a rejected exchange
must still leave a receipt without leaving a consumable fixed-md report.

The refusal path runs before any Docker or Git call, so these cases stay
offline and are safe for the contract job in CI. The classroom and the
231880138/231880224 tests cover the producer (handoff_a_to_b) and the
pipeline's transfer digest; the receiver identity boundary was uncovered.
"""

import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'labs/e13e14')]

spec = importlib.util.spec_from_file_location('exchange_receiver_231880397',
                                              ROOT / 'labs/e13e14/consume_on_b.py')
consume_on_b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(consume_on_b)

TARGET = '9c312e412e6c3efb3dbed3b3fd4db50afccfb52e'
JOB = 'job-8ac1385061b34ce5bf0aa1e14e5a5e18'
TRACE = 'trace-0b39990b67f9431a9ee66eff6488e094'


class ExchangeReceiver231880397(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.exchange = self.base / 'exchange'
        self.out = self.base / 'result/run'
        self.b_repo = self.base / 'b12'
        self.b_repo.mkdir()

        inner = self.write('a-result/incremental-report.json', '{"findings": []}\n')
        self.write('a-result/incremental-check.json', json.dumps({
            'schema_version': 'e11e12-1', 'kind': 'incremental-check', 'status': 'SUCCEEDED',
            'commit': TARGET, 'job_id': JOB, 'trace_id': TRACE,
            'data': {'commit': TARGET, 'findings': []},
            'artifacts': [self.entry(inner, 'a-result/incremental-report.json')],
        }) + '\n')
        self.write('a-result/result.json', json.dumps({
            'schema_version': 'e11e12-1', 'status': 'SUCCEEDED', 'target_commit': TARGET,
            'job_id': JOB, 'trace_id': TRACE,
            'stages': [{'name': 'incremental-check',
                        'artifact': self.entry(self.exchange / 'a-result/incremental-check.json',
                                               'a-result/incremental-check.json')}],
        }) + '\n')
        self.write('project.bundle', 'PACK-e13-exchange\n')
        self.write('candidate.Dockerfile', 'FROM scratch\n')
        self.write('handoff_a_to_b.py', (ROOT / 'labs/e13e14/handoff_a_to_b.py').read_text())
        self.manifest = {
            'schema_version': 'a12-e13-exchange-1',
            'provider': '231880397 test exchange',
            'a_source_sha': 'f' * 40,
            'base_commit': 'e' * 40,
            'target_commit': TARGET,
            'source_report': {'job_id': JOB, 'trace_id': TRACE,
                              'uri': f'artifact://{JOB}/incremental-check.json',
                              'sha256': self.sha('a-result/incremental-check.json')},
            'files': [],
        }
        self.publish()

    def write(self, relative, text):
        path = self.exchange / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return path

    def sha(self, relative):
        return hashlib.sha256((self.exchange / relative).read_bytes()).hexdigest()

    def entry(self, path, relative):
        data = path.read_bytes()
        return {'uri': f'artifact://{JOB}/{Path(relative).name}', 'sha256': hashlib.sha256(data).hexdigest(),
                'bytes': len(data)}

    def publish(self):
        """Rehash every listed file so the manifest always describes the tree."""
        self.manifest['files'] = [
            {'path': relative, 'sha256': self.sha(relative)}
            for relative in sorted(['a-result/incremental-report.json', 'a-result/incremental-check.json',
                                    'a-result/result.json', 'project.bundle', 'candidate.Dockerfile',
                                    'handoff_a_to_b.py'])
        ]
        (self.exchange / 'EXCHANGE.json').write_text(
            json.dumps(self.manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def receive(self):
        return consume_on_b.consume(self.exchange, self.b_repo, self.out, '231880397', validate_only=True)

    def receipt(self):
        return json.loads((self.out / 'receipt.json').read_text(encoding='utf-8'))

    def rejected(self, status_fragment):
        result = self.receive()
        self.assertEqual(result['status'], 'FAILED')
        self.assertIn(status_fragment, result['error'])
        self.assertFalse((self.out / 'received-fixed-md.json').exists(),
                         'a rejected exchange must not leave a consumable report')
        self.assertEqual(self.receipt()['status'], 'FAILED', 'failure evidence must be kept')
        return result

    def test_wellformed_exchange_validates_and_keeps_a_identity(self):
        result = self.receive()
        self.assertEqual(result['status'], 'VALIDATED_ONLY')
        received = json.loads((self.out / 'received-fixed-md.json').read_text(encoding='utf-8'))
        self.assertEqual(received['kind'], 'fixed-md')
        self.assertEqual(received['data']['commit'], TARGET)
        self.assertEqual(received['source_report'], self.manifest['source_report'])
        self.assertEqual(self.receipt()['target_commit'], TARGET)
        self.assertEqual(self.receipt()['a_source_sha'], self.manifest['a_source_sha'])

    def test_receipt_lists_every_artefact_it_wrote(self):
        self.receive()
        artefacts = {item['path'] for item in self.receipt()['artifacts']}
        written = {path.relative_to(self.out).as_posix()
                   for path in self.out.rglob('*') if path.is_file()}
        self.assertEqual(artefacts, written - {'receipt.json'})
        self.assertIn('received-fixed-md.json', artefacts)
        for item in self.receipt()['artifacts']:
            self.assertEqual(hashlib.sha256((self.out / item['path']).read_bytes()).hexdigest(),
                             item['sha256'])

    def test_changed_bytes_are_refused_before_the_report_is_imported(self):
        (self.exchange / 'a-result/incremental-check.json').write_bytes(
            (self.exchange / 'a-result/incremental-check.json').read_bytes() + b'\n')
        self.rejected('ARTIFACT_HASH_MISMATCH: a-result/incremental-check.json')

    def test_manifest_entry_escaping_the_exchange_is_refused(self):
        self.write('outside.json', '{}\n')
        self.manifest['files'].append({'path': '../outside.json', 'sha256': self.sha('outside.json')})
        (self.exchange / 'EXCHANGE.json').write_text(json.dumps(self.manifest) + '\n', encoding='utf-8')
        self.rejected('ARTIFACT_HASH_MISMATCH: ../outside.json')

    def test_manifest_cannot_claim_a_report_from_another_job(self):
        self.manifest['source_report'] = dict(self.manifest['source_report'], job_id='job-other')
        (self.exchange / 'EXCHANGE.json').write_text(json.dumps(self.manifest) + '\n', encoding='utf-8')
        self.rejected('A_REPORT_IDENTITY_MISMATCH')

    def test_manifest_target_must_match_the_received_report(self):
        self.manifest['target_commit'] = 'b' * 40
        (self.exchange / 'EXCHANGE.json').write_text(json.dumps(self.manifest) + '\n', encoding='utf-8')
        self.rejected('another target commit')

    def test_existing_output_directory_is_never_reused(self):
        self.out.mkdir(parents=True)
        marker = self.out / 'earlier-evidence.txt'
        marker.write_text('keep me\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Use a new output directory'):
            self.receive()
        self.assertEqual(sorted(path.name for path in self.out.iterdir()), ['earlier-evidence.txt'])
        self.assertEqual(marker.read_text(encoding='utf-8'), 'keep me\n')


if __name__ == '__main__':
    unittest.main()
