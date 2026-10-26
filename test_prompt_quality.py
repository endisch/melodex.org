"""Customer flows for the genre, prompt and Suno control improvements."""
import tempfile
from pathlib import Path
import unittest

from creative_assistant import expand_brief, extract_instruments
from desktop import ReferenceAPI
from sliders import recommend_slider_plan


class PromptQualityTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.api = ReferenceAPI()
        self.api.output_dir = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def request(self, **changes):
        return {'brief': 'Hüzünlü ama umutlu bir şarkı. Kadın vokal sakin başlasın.',
                'genre': 'soft rock', 'rhythm': 'Soft Rock / 4-4', 'target_bpm': 88,
                'auto_technical': True, 'pattern_steps': 16, **changes}

    def test_explicit_genre_changes_the_instrumentation_not_only_the_label(self):
        jazz = expand_brief('Sakin bir şarkı', 'Pop / 4-4', 88, genre_hint='contemporary jazz')
        metal = expand_brief('Sakin bir şarkı', 'Pop / 4-4', 88, genre_hint='heavy metal')
        classical = expand_brief('Sakin bir eser', 'Pop / 4-4', 88, genre_hint='contemporary neoclassical')
        self.assertIn('piano', jazz['instruments'])
        self.assertIn('distorted', metal['instruments'])
        self.assertNotIn('drum', classical['instruments'])
        self.assertEqual(len({jazz['instruments'], metal['instruments'], classical['instruments']}), 3)

    def test_explicit_instruments_and_turkish_suffixes_survive(self):
        instruments = extract_instruments('organik bir kayıt, akustik gitar ve perdesiz bass, nakaratta yaylılar')
        self.assertIn('steel-string acoustic guitar', instruments)
        self.assertIn('fretless bass', instruments)
        self.assertIn('string ensemble', instruments)
        self.assertNotIn('Hammond organ', instruments)
        self.assertNotIn(', guitar', instruments)

    def test_automatic_tempo_reads_the_brief_and_rhythm_follows_genre(self):
        response = self.api.creative_options(self.request(brief='Sakin bir jazz şarkısı, 92 BPM', genre='contemporary jazz', auto_tempo=True, auto_rhythm=True))
        self.assertTrue(response['ok'], response)
        self.assertEqual(response['plan']['applied']['target_bpm'], 92)
        self.assertEqual(response['plan']['applied']['rhythm'], 'Jazz / Swing / 4-4')

    def test_manual_tempo_wins_over_old_brief(self):
        result = self.api.generate(self.request(brief='88 BPM bir şarkı', target_bpm=124, auto_tempo=False))
        self.assertTrue(result['ok'], result)
        self.assertIn('124 BPM', result['style'])
        self.assertNotIn('88 BPM', result['style'])

    def test_prompt_prioritizes_music_and_preserves_lyrics(self):
        lyrics = '[Verse]\nGecede bir ışık var\nYoluma düşer usulca\n\n[Chorus]\nYine de bir umut var'
        result = self.api.generate(self.request(lyrics=lyrics, line_cues=False))
        self.assertTrue(result['ok'], result)
        self.assertTrue(result['style'].startswith('soft rock'))
        self.assertIn('female lead vocal', result['style'])
        self.assertNotIn('Neumann', result['style'])
        self.assertNotIn('Dynamic drop to -6 dB', result['lyrics'])
        self.assertLessEqual(len(result['style']), 1000)
        self.assertLessEqual(len(result['lyrics']), 5000)
        for line in lyrics.splitlines():
            if line and not line.startswith('['):
                self.assertIn(line, result['lyrics'])

    def test_instrumental_choice_overrides_vocal_text_without_losing_input(self):
        data = self.request(vocal_choice='Enstrümantal', lyrics='Saklanacak sözüm')
        result = self.api.generate(data)
        self.assertTrue(result['ok'], result)
        self.assertTrue(result['instrumental'])
        self.assertNotIn('female lead vocal', result['style'])
        self.assertNotIn('Saklanacak sözüm', result['lyrics'])
        self.assertEqual(data['lyrics'], 'Saklanacak sözüm')

    def test_slider_plan_is_structured_and_reference_state_is_correct(self):
        result = self.api.generate(self.request())
        self.assertTrue(result['ok'], result)
        self.assertIsInstance(result['sliders'], str)
        controls = result['slider_plan']['controls']
        self.assertEqual(len(controls), 4)
        self.assertTrue(all(isinstance(item['value'], int) and 0 <= item['value'] <= 100 for item in controls))
        self.assertFalse(next(item for item in controls if item['id'] == 'audio_influence')['enabled'])
        with_audio = recommend_slider_plan(True)
        self.assertTrue(next(item for item in with_audio['controls'] if item['id'] == 'audio_influence')['enabled'])

    def test_ambient_arrangements_do_not_force_a_pop_verse_chorus(self):
        result = self.api.creative_options(self.request(genre='ambient soundscape', brief='Dingin bir enstrümantal eser', lyrics='', auto_rhythm=True))
        self.assertTrue(result['ok'], result)
        self.assertEqual(len(result['plan']['arrangements']), 3)
        self.assertTrue(all('Verse' not in item['song_traffic'] and 'Chorus' not in item['song_traffic'] for item in result['plan']['arrangements']))

    def test_fusion_keeps_primary_identity(self):
        result = self.api.generate(self.request(fusion_genre='jazz'))
        self.assertTrue(result['ok'], result)
        self.assertTrue(result['style'].startswith('soft rock'))
        self.assertIn('jazz', result['style'])
        self.assertIn('guitar', result['resolved']['instruments'])

    def test_unusable_automatic_tempo_is_rejected(self):
        result = self.api.generate(self.request(brief='390 BPM istiyorum', auto_tempo=True))
        self.assertFalse(result['ok'])

    def test_selected_arrangement_is_not_cut_mid_clause(self):
        data = self.request(genre='contemporary jazz', brief='92 BPM kadın vokal, piyano ve yaylılar', auto_tempo=True, auto_rhythm=True)
        plan = self.api.creative_options(data)['plan']
        for arrangement in plan['arrangements']:
            result = self.api.generate({**data, 'arrangement_plan': arrangement['arrangement'], 'song_traffic': arrangement['song_traffic']})
            self.assertTrue(result['ok'], result)
            self.assertLessEqual(len(result['style']), 1000)
            self.assertNotRegex(result['style'], r'\b(?:with|to|a|an|the|and)\s*,')
            self.assertNotIn('…', result['style'])


if __name__ == '__main__':
    unittest.main()
