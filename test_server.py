"""Integration checks for real web/audio flows and visitor isolation."""
import io
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

import server


class MelodexIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='melodex-test-')
        self.previous_data = server.DATA
        server.DATA = Path(self.temp.name)
        self.client = server.app.test_client()

    def tearDown(self):
        server.shutdown()
        server.stopping.clear()
        server.DATA = self.previous_data
        self.temp.cleanup()

    def payload(self):
        return {'brief': 'Sıcak gitarlar ve kadın vokalle hüzünlü soft rock',
                'genre': 'soft rock', 'rhythm': 'Soft Rock / 4-4', 'target_bpm': 88,
                'vocal_choice': 'Kadın vokal', 'auto_technical': True,
                'kick': '0,8', 'snare': '4,12', 'hat': '0,2,4,6,8,10,12,14',
                'pattern_steps': 16, 'swing': 0, 'drums_level': 24}

    def test_health_and_static_do_not_allocate_sessions(self):
        self.assertEqual(self.client.get('/api/health').json['application'], 'melodex')
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('Kaydedeceğim'.encode(), response.data)
        response.close()
        self.assertFalse(server.sessions)
        self.assertEqual(self.client.get('/../../server.py').status_code, 404)

    def test_real_plan_generation_and_cookie(self):
        bootstrap = self.client.post('/api/bootstrap', json={})
        self.assertGreaterEqual(len(bootstrap.json['presets']), 36)
        self.assertEqual(len(bootstrap.json['genres']), 70)
        self.assertIn('HttpOnly', bootstrap.headers['Set-Cookie'])
        plan = self.client.post('/api/creative_options', json=self.payload())
        self.assertEqual(len(plan.json['plan']['arrangements']), 3)
        picked = plan.json['plan']['arrangements'][1]
        payload = dict(self.payload(), arrangement_plan=picked['arrangement'], song_traffic=picked['song_traffic'])
        result = self.client.post('/api/generate', json=payload)
        self.assertEqual(result.status_code, 200, result.json)
        self.assertIn('soft rock', result.json['style'].lower())
        self.assertLessEqual(len(result.json['style']), 1000)
        self.assertLessEqual(len(result.json['lyrics']), 5000)
        self.assertNotIn('output_dir', result.json)
        self.assertNotIn('wav_path', result.json)
        self.assertIn('female', result.json['resolved']['vocals'])

    def test_audio_upload_reference_and_other_visitor_isolation(self):
        rate = 48000
        t = np.arange(rate*3)/rate
        audio = (.1*np.sin(2*np.pi*220*t)).astype('float32')
        buffer = io.BytesIO()
        sf.write(buffer, audio, rate, format='WAV')
        buffer.seek(0)
        uploaded = self.client.post('/api/upload', data={'file': (buffer, 'deneme.wav')}, content_type='multipart/form-data')
        self.assertEqual(uploaded.status_code, 200, uploaded.json)
        self.assertEqual(uploaded.json['analysis']['duration'], 3)
        result = self.client.post('/api/generate', json=self.payload())
        self.assertTrue(result.json['reference_available'], result.json)
        reference = self.client.get('/api/reference')
        self.assertEqual(reference.data[:4], b'RIFF')
        other = server.app.test_client()
        self.assertEqual(other.get('/api/reference').status_code, 404)
        self.client.post('/api/clear_audio', json={})
        self.assertEqual(self.client.get('/api/reference').status_code, 404)
        self.assertFalse(any(Path(self.temp.name).rglob('*.wav')))

    def test_preview_and_invalid_requests(self):
        preview = self.client.post('/api/preview_rhythm', json=self.payload())
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(preview.data[:4], b'RIFF')
        self.assertEqual(self.client.post('/api/generate', json=[]).status_code, 400)
        self.assertEqual(self.client.post('/api/generate', json={'target_bpm': 0}).status_code, 400)
        self.assertEqual(self.client.post('/api/bootstrap', json={}, headers={'Origin': 'https://other.example'}).status_code, 403)
        self.assertEqual(self.client.post('/api/unknown', json={}).status_code, 404)

    def test_expired_sessions_remove_their_files(self):
        self.client.post('/api/bootstrap', json={})
        session = next(iter(server.sessions.values()))
        directory = session.directory
        (directory/'temporary.txt').write_text('test')
        session.last_seen = time.monotonic() - server.TTL - 1
        server.cleanup()
        self.assertFalse(server.sessions)
        self.assertFalse(directory.exists())


if __name__ == '__main__':
    unittest.main()
