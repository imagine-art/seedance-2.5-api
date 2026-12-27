"""Offline regression tests for the two direct quickstarts."""
import contextlib
import importlib.util
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

try:
    import requests
except ImportError as exc:
    raise RuntimeError("Install the quickstart dependency first: python -m pip install requests") from exc

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('quickstart', ROOT / 'examples/python.py')
quickstart = importlib.util.module_from_spec(spec)
spec.loader.exec_module(quickstart)


class Clock:
    def __init__(self): self.now = 0; self.sleeps = []
    def monotonic(self): return self.now
    def sleep(self, seconds): self.sleeps.append(seconds); self.now += seconds


class Response:
    def __init__(self, data=None, code=200, headers=None):
        self.data = data
        self.status_code = code
        self.headers = headers or {}
    def json(self): return self.data
    def raise_for_status(self):
        if self.status_code >= 400:
            error = quickstart.requests.HTTPError(f'HTTP {self.status_code}')
            error.response = self
            raise error


class PythonPolling(unittest.TestCase):
    def run_poll(self, replies, timeout=30):
        clock = Clock()
        items = iter(replies)
        with patch.object(quickstart.time, 'monotonic', clock.monotonic), patch.object(quickstart.time, 'sleep', clock.sleep), patch.object(quickstart.requests, 'get', side_effect=lambda *a, **k: next(items)) as get:
            return quickstart.poll('job-1', 'video', timeout, {}), clock, get

    def test_pending_then_completed(self):
        result, clock, get = self.run_poll([Response({'data': {'status':'queued'}}), Response({'data': {'status':'completed', 'videos':[{'url':'https://example.test/video'}]}})])
        self.assertEqual(result['status'], 'completed')
        self.assertEqual(len(get.call_args_list), 2)
        self.assertEqual(clock.sleeps, [5])

    def test_failed(self):
        with self.assertRaisesRegex(RuntimeError, 'job-1 failed'):
            self.run_poll([Response({'data': {'status':'failed'}})])

    def test_pending_and_unknown_are_bounded(self):
        for status in ('queued', 'unexpected'):
            with self.subTest(status=status):
                clock = Clock()
                with patch.object(quickstart.time, 'monotonic', clock.monotonic), patch.object(quickstart.time, 'sleep', clock.sleep), patch.object(quickstart.requests, 'get', return_value=Response({'data': {'status':status}})) as get:
                    with self.assertRaisesRegex(RuntimeError, 'timed out after 7s'):
                        quickstart.poll('job-1', 'video', 7, {})
                    self.assertEqual(clock.sleeps, [5, 2])
                    self.assertEqual(get.call_count, 2)

    def test_transient_recovery(self):
        for first in (quickstart.requests.Timeout('timeout'), quickstart.requests.ConnectionError('connection'), Response(code=429, headers={'Retry-After':'3'}), Response(code=503)):
            with self.subTest(first=type(first).__name__):
                result, clock, _ = self.run_poll([first, Response({'data': {'status':'completed'}})]) if isinstance(first, Response) else self.run_poll_exceptions(first)
                self.assertEqual(result['status'], 'completed')
                self.assertEqual(clock.sleeps, [3] if isinstance(first, Response) and first.status_code == 429 else [1])

    def run_poll_exceptions(self, error):
        clock = Clock()
        items = iter([error, Response({'data': {'status':'completed'}})])
        def get(*a, **k):
            item = next(items)
            if isinstance(item, Exception): raise item
            return item
        with patch.object(quickstart.time, 'monotonic', clock.monotonic), patch.object(quickstart.time, 'sleep', clock.sleep), patch.object(quickstart.requests, 'get', side_effect=get) as mock:
            return quickstart.poll('job-1', 'video', 30, {}), clock, mock

    def test_invalid_retry_after_and_http_date(self):
        self.assertIsNone(quickstart.retry_after('nonsense'))
        self.assertGreaterEqual(quickstart.retry_after('Wed, 01 Jan 2099 00:00:00 GMT'), 0)
        result, clock, _ = self.run_poll([Response(code=429, headers={'Retry-After':'bad'}), Response({'data': {'status':'completed'}})])
        self.assertEqual(clock.sleeps, [1])

    def test_permanent_error_and_exhaustion(self):
        clock = Clock()
        for response, match, count in ((Response(code=401), 'HTTP 401', 1), (Response(code=503), 'after 3 retries', 4)):
            with patch.object(quickstart.time, 'monotonic', clock.monotonic), patch.object(quickstart.time, 'sleep', clock.sleep), patch.object(quickstart.requests, 'get', return_value=response) as get:
                with self.assertRaisesRegex(RuntimeError, match): quickstart.poll('job-1', 'video', 100, {})
                self.assertEqual(get.call_count, count)

    def test_malformed_and_deadline_limited_retry(self):
        with self.assertRaisesRegex(RuntimeError, 'malformed'):
            self.run_poll([Response({'data': {}})])
        clock = Clock()
        with patch.object(quickstart.time, 'monotonic', clock.monotonic), patch.object(quickstart.time, 'sleep', clock.sleep), patch.object(quickstart.requests, 'get', return_value=Response(code=429, headers={'Retry-After':'100'})):
            with self.assertRaisesRegex(RuntimeError, 'timed out'):
                quickstart.poll('job-1', 'video', 2, {})
            self.assertEqual(clock.sleeps, [2])

    def test_resume_zero_posts_and_args(self):
        with patch.dict(os.environ, {'IMAGINE_API_KEY':'placeholder'}), patch.object(quickstart.requests, 'post') as post, patch.object(quickstart, 'poll', return_value={'videos':[{'url':'https://example.test/video'}]}) as poll, contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(quickstart.main(['--resume','video','job-1']), 0)
            self.assertEqual(out.getvalue().strip(), 'video: https://example.test/video')
            post.assert_not_called()
            poll.assert_called_once()
        for argv in (['--timeout','0'], ['--timeout','nan'], ['--timeout','inf'], ['--timeout','-1'], ['--timeout','999999999'], ['--resume'], ['--resume','','id'], ['--resume','other','id'], ['--resume','video',''], ['--resume','video','  '], ['--resume','video','bad/id'], ['--resume','video','bad?query']):
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()), patch.object(quickstart.requests, 'post') as post:
                with self.assertRaises(SystemExit) as cm: quickstart.main(argv)
                self.assertEqual(cm.exception.code, 2)
                post.assert_not_called()

    def test_normal_workflow_and_deadline_on_get(self):
        with patch.dict(os.environ, {'IMAGINE_API_KEY':'placeholder'}), patch.object(quickstart.requests, 'post', side_effect=[Response({'data': {'id':'image-id'}}), Response({'data': {'id':'video-id'}})]) as post, patch.object(quickstart, 'poll', side_effect=[{'images':[{'url':'https://example.test/frame'}]}, {'videos':[{'url':'https://example.test/video'}]}]) as poll, contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(quickstart.main([]), 0)
            self.assertEqual(post.call_count, 2)
            self.assertEqual(poll.call_count, 2)
            self.assertIn('start frame: https://example.test/frame', out.getvalue())
            self.assertIn('video: https://example.test/video', out.getvalue())
            self.assertIn('image generation ID: image-id', err.getvalue())
            self.assertIn('video generation ID: video-id', err.getvalue())
        clock = Clock()
        with patch.object(quickstart.time, 'monotonic', clock.monotonic), patch.object(quickstart.time, 'sleep', clock.sleep), patch.object(quickstart.requests, 'get', return_value=Response({'data': {'status':'queued'}})) as get:
            with self.assertRaisesRegex(RuntimeError, 'timed out'):
                quickstart.poll('job-1', 'video', 2, {})
            self.assertEqual(get.call_args.kwargs['timeout'], 2)

    def test_request_finishing_after_deadline_cannot_complete(self):
        clock = Clock()
        def slow_get(*args, **kwargs):
            clock.now += 3
            return Response({'data': {'status': 'completed'}})
        with patch.object(quickstart.time, 'monotonic', clock.monotonic), patch.object(quickstart.requests, 'get', side_effect=slow_get) as get:
            with self.assertRaisesRegex(RuntimeError, 'timed out after 2s'):
                quickstart.poll('job-1', 'video', 2, {})
            self.assertEqual(get.call_count, 1)

    def test_retry_counter_resets_after_pending_response(self):
        clock = Clock()
        responses = iter([Response(code=503), Response({'data': {'status': 'queued'}}), Response(code=503), Response({'data': {'status': 'completed'}})])
        with patch.object(quickstart.time, 'monotonic', clock.monotonic), patch.object(quickstart.time, 'sleep', clock.sleep), patch.object(quickstart.requests, 'get', side_effect=lambda *a, **k: next(responses)):
            self.assertEqual(quickstart.poll('job-1', 'video', 30, {})['status'], 'completed')
            self.assertEqual(clock.sleeps, [1, 5, 1])

    def test_retry_after_header_case_and_large_value(self):
        for header, expected in (('rEtRy-AfTeR', 3), ('retry-after', 2)):
            with self.subTest(header=header):
                value = '3' if expected == 3 else '999999999999999999999999'
                clock = Clock()
                replies = iter([Response(code=429, headers={header: value}), Response({'data': {'status':'completed'}})])
                with patch.object(quickstart.time, 'monotonic', clock.monotonic), patch.object(quickstart.time, 'sleep', clock.sleep), patch.object(quickstart.requests, 'get', side_effect=lambda *a, **k: next(replies)):
                    if expected == 3:
                        self.assertEqual(quickstart.poll('job-1', 'video', 10, {})['status'], 'completed')
                        self.assertEqual(clock.sleeps, [3])
                    else:
                        with self.assertRaisesRegex(RuntimeError, 'timed out'):
                            quickstart.poll('job-1', 'video', 2, {})
                        self.assertEqual(clock.sleeps, [2])

    def test_id_visible_before_poll_and_interrupt(self):
        with patch.object(quickstart.requests, 'post', return_value=Response({'data': {'id':'job-1'}})), patch.object(quickstart, 'poll', side_effect=KeyboardInterrupt), contextlib.redirect_stderr(io.StringIO()) as err:
            with self.assertRaises(KeyboardInterrupt): quickstart.generate('image', {}, 5, {})
            self.assertIn('image generation ID: job-1', err.getvalue())
        with patch.dict(os.environ, {'IMAGINE_API_KEY':'placeholder'}), patch.object(quickstart, 'poll', side_effect=KeyboardInterrupt), contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(quickstart.main(['--resume','video','job-1']), 130)
            self.assertIn('--resume', err.getvalue())


class BashPolling(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for executable in ('jq', 'mktemp', 'awk', 'sleep'):
            if not shutil.which(executable, path=os.environ.get('PATH', '') + ':/usr/bin:/bin'):
                raise RuntimeError(f"Bash test prerequisite missing: {executable}")

    def run_script(self, args, mode):
        with tempfile.TemporaryDirectory() as directory:
            bin_dir = Path(directory)
            fake = bin_dir / 'curl'
            fake.write_text(f'#!{sys.executable}\n' + '''
import json, os, pathlib, signal, sys
args=sys.argv[1:]
log=pathlib.Path(os.environ['FAKE_LOG'])
with log.open('a') as f: f.write(('POST' if '-d' in args else 'GET')+'\\n')
if '-d' in args:
 if os.environ['FAKE_MODE']=='submission_timeout': sys.exit(28)
 print(json.dumps({'data':{'id':'image-id' if any('/image/generate' in arg for arg in args) else 'video-id'}})); sys.exit(0)
count=log.read_text().count('GET')
mode=os.environ['FAKE_MODE']
if mode=='certificate': sys.exit(60)
if mode=='transport_timeout' and count==1: sys.exit(28)
code=200
if mode=='failed': status='failed'
elif mode=='pending': status='queued'
elif mode in ('transient','mixed_retry_after','large_retry_after') and count==1: code=429 if mode!='transient' else 503; status='queued'
elif mode=='permanent': code=401; status='queued'
elif mode=='exhaust': code=503; status='queued'
else: status='completed'
body=args[args.index('-o')+1]; headers=args[args.index('-D')+1]
with log.open('a') as f: f.write('TEMP:'+body+':'+headers+'\\n')
pathlib.Path(body).write_text(json.dumps({'data':{'status':status,'images':[{'url':'https://example.test/frame'}],'videos':[{'url':'https://example.test/video'}]}}))
extra='rEtRy-AfTeR: 1\\r\\n' if mode=='mixed_retry_after' and count==1 else ('Retry-After: 999999999999999999999\\r\\n' if mode=='large_retry_after' and count==1 else '')
pathlib.Path(headers).write_text('HTTP/1.1 '+str(code)+'\\r\\n'+extra)
if mode=='interrupt': os.killpg(os.getpgrp(), signal.SIGINT)
print(code)
''')
            fake.chmod(0o755)
            log = bin_dir / 'log'
            env = dict(os.environ, PATH=str(bin_dir) + os.pathsep + os.environ.get('PATH', '') + ':/usr/bin:/bin', IMAGINE_API_KEY='placeholder', FAKE_LOG=str(log), FAKE_MODE=mode)
            result = subprocess.run(['/bin/bash', str(ROOT / 'examples/curl.sh'), *args], env=env, text=True, capture_output=True, timeout=20, start_new_session=(mode == 'interrupt'))
            self.temp_leaks = []
            if log.exists():
                for line in log.read_text().splitlines():
                    if line.startswith('TEMP:'):
                        body, headers = line[5:].split(':')
                        self.temp_leaks.extend(path for path in (body, headers) if Path(path).exists())
            return result, log.read_text() if log.exists() else ''

    def test_resume_success_and_zero_posts(self):
        result, log = self.run_script(['--resume','video','job-1'], 'completed')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), 'https://example.test/video')
        self.assertNotIn('POST', log)

    def test_normal_success_and_ids(self):
        result, log = self.run_script([], 'completed')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('start frame: https://example.test/frame', result.stdout)
        self.assertIn('https://example.test/video', result.stdout)
        self.assertIn('image generation ID: image-id', result.stderr)
        self.assertIn('video generation ID: video-id', result.stderr)
        self.assertEqual(log.count('POST'), 2)

    def test_failed_permanent_and_exhausted(self):
        for mode, word, count in (('failed','failed',1), ('permanent','HTTP 401',1), ('exhaust','after 3 retries',4)):
            with self.subTest(mode=mode):
                result, log = self.run_script(['--resume','video','job-1','--timeout','10'], mode)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(word, result.stderr)
                self.assertEqual(log.count('GET'), count)
                self.assertNotIn('POST', log)

    def test_pending_deadline_and_transient(self):
        result, _ = self.run_script(['--resume','video','job-1','--timeout','1'], 'pending')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('timed out', result.stderr)
        result, log = self.run_script(['--resume','video','job-1'], 'transient')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(log.count('GET'), 2)

    def test_invalid_arguments(self):
        for args in (['--timeout','0'], ['--timeout','-1'], ['--timeout','nan'], ['--timeout','999999999999999999'], ['--resume'], ['--resume','','id'], ['--resume','other','id'], ['--resume','video',''], ['--resume','video','../bad'], ['--resume','video','bad?query']):
            with self.subTest(args=args):
                result, log = self.run_script(args, 'completed')
                self.assertEqual(result.returncode, 2)
                self.assertEqual(log, '')

    def test_certificate_error_stops_and_transport_timeout_retries(self):
        result, log = self.run_script(['--resume','video','job-1'], 'certificate')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('curl error 60', result.stderr)
        self.assertEqual(log.count('GET'), 1)
        result, log = self.run_script(['--resume','video','job-1'], 'transport_timeout')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(log.count('GET'), 2)

    def test_submission_timeout_is_not_retried(self):
        result, log = self.run_script([], 'submission_timeout')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(log.count('POST'), 1)
        self.assertEqual(log.count('GET'), 0)
        self.assertIn('may have been created', result.stderr)

    def test_retry_after_case_large_value_and_temp_cleanup(self):
        for mode in ('mixed_retry_after', 'large_retry_after', 'failed', 'permanent', 'exhaust', 'pending'):
            with self.subTest(mode=mode):
                result, log = self.run_script(['--resume','video','job-1','--timeout','5'], mode)
                self.assertNotIn('POST', log)
                self.assertEqual(self.temp_leaks, [])
                if mode in ('mixed_retry_after', 'large_retry_after'):
                    self.assertEqual(result.returncode, 0)

    def test_interrupt_cleans_temporary_files(self):
        result, log = self.run_script(['--resume','video','job-1'], 'interrupt')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('GET', log)
        self.assertEqual(self.temp_leaks, [])
