"""Ayrıntılı seçenekler: makam, vokal tasarımı, füzyon oranı ve bölüm enerjisi."""
import tempfile
from pathlib import Path
import unittest

import craft_options
from desktop import ReferenceAPI, compose_genre
from prompts import build_prompts

LYRICS = "[Verse 1]\nGece yarısı sessiz şehir\nBen kendimle baş başa\n\n[Chorus]\nGel bu gece yanımda ol\nHer şey yoluna girer\n"


def prompts(**extra):
    return build_prompts('Turkish arabesque', 'Arabesk / 4-4', 96, 'baglama, strings', 'dramatic', 'expressive male lead vocal',
                         'warm studio', '', 'Dengeli', lyrics=LYRICS, has_audio=False, **extra)


class CatalogTests(unittest.TestCase):
    def test_public_catalog_lists_ids_and_labels_only(self):
        catalog = craft_options.public_catalog()
        self.assertEqual([item['id'] for item in catalog['makams']][:2], ['huseyni', 'hicaz'])
        self.assertEqual({item['id'] for item in catalog['registers']}, {'bariton', 'tenor', 'alto', 'soprano'})
        self.assertTrue(all(set(item) <= {'id', 'label', 'hint', 'gender'} for item in catalog['makams'] + catalog['registers']))

    def test_unknown_or_hostile_values_are_ignored(self):
        clean = craft_options.normalize({'makam': '<script>', 'vocal_register': 'bas', 'vocal_backing': 'x',
                                         'vocal_timbre': 'çok', 'vocal_ornament': 999, 'fusion_ratio': -5,
                                         'section_energy': {'chorus': 250, 'kapı': 40, 'intro': 'yok', 'verse': 12.6}})
        self.assertEqual(clean['makam'], '')
        self.assertEqual(clean['vocal_register'], '')
        self.assertEqual(clean['vocal_backing'], '')
        self.assertIsNone(clean['vocal_timbre'])
        self.assertEqual(clean['vocal_ornament'], 100)
        self.assertEqual(clean['fusion_ratio'], 0)
        self.assertEqual(clean['section_energy'], {'chorus': 100, 'verse': 13})

    def test_missing_fields_change_nothing(self):
        clean = craft_options.normalize({})
        self.assertEqual((clean['makam'], clean['vocal_register'], clean['vocal_backing']), ('', '', ''))
        self.assertIsNone(clean['fusion_ratio'])
        self.assertEqual(clean['section_energy'], {})
        self.assertEqual(craft_options.vocal_design(clean), '')
        self.assertEqual(craft_options.tradition_text(clean), '')


class PhraseTests(unittest.TestCase):
    def test_vocal_design_follows_the_sliders(self):
        warm = craft_options.vocal_design(craft_options.normalize({'vocal_register': 'bariton', 'vocal_timbre': 10, 'vocal_ornament': 80, 'vocal_backing': 'koro'}))
        self.assertIn('baritone', warm)
        self.assertIn('warm', warm)
        self.assertIn('melisma', warm)
        self.assertIn('choir', warm)
        bright = craft_options.vocal_design(craft_options.normalize({'vocal_register': 'soprano', 'vocal_timbre': 95}))
        self.assertIn('soprano', bright)
        self.assertIn('bright', bright)
        self.assertNotIn('melisma', bright)

    def test_makam_text_names_the_makam(self):
        self.assertIn('Hicaz', craft_options.tradition_text(craft_options.normalize({'makam': 'hicaz'})))

    def test_energy_words_cover_the_whole_scale(self):
        words = {craft_options.energy_phrase(v) for v in (0, 30, 50, 75, 100)}
        self.assertEqual(len(words), 5)
        for phrase in words:
            self.assertNotRegex(phrase, r'(?i)drum|guitar|piano|bass|string')

    def test_fusion_ratio_changes_which_genre_leads(self):
        self.assertEqual(compose_genre('Turkish arabesque', 'afro house'), 'Turkish arabesque; controlled fusion with afro house; preserve the primary genre identity')
        self.assertEqual(compose_genre('Turkish arabesque', 'afro house', 70), compose_genre('Turkish arabesque', 'afro house'))
        self.assertIn('subtle', compose_genre('Turkish arabesque', 'afro house', 95))
        self.assertIn('equal', compose_genre('Turkish arabesque', 'afro house', 50))
        led = compose_genre('Turkish arabesque', 'afro house', 20)
        self.assertTrue(led.startswith('afro house'))
        self.assertIn('Turkish arabesque', led)
        self.assertEqual(compose_genre('Turkish arabesque', '', 20), 'Turkish arabesque')


class PromptTests(unittest.TestCase):
    def test_default_output_is_unchanged_without_the_new_fields(self):
        self.assertEqual(prompts(), prompts(tradition='', section_energy=None))
        self.assertNotIn('Dynamics', prompts()['style'])

    def test_tradition_reaches_the_style_text(self):
        style = prompts(tradition='Hicaz makam, dramatic modal melody')['style']
        self.assertIn('Hicaz makam', style)
        self.assertLessEqual(len(style), 1000)

    def test_section_energy_reaches_each_section_tag_and_the_style(self):
        result = prompts(section_energy={'verse': 10, 'chorus': 95})
        lines = result['lyrics'].splitlines()
        verse = next(line for line in lines if line.startswith('[Verse 1'))
        chorus = next(line for line in lines if line.startswith('[Chorus'))
        self.assertIn(craft_options.energy_phrase(10), verse)
        self.assertIn(craft_options.energy_phrase(95), chorus)
        self.assertIn('Dynamics', result['style'])
        self.assertLessEqual(len(result['lyrics']), 5000)

    def test_energy_survives_the_compact_fallback(self):
        long_lyrics = ('[Verse 1]\n' + 'Uzun bir söz satırı burada duruyor\n' * 40 + '\n') * 6
        result = build_prompts('pop', 'Pop / 4-4', 96, 'piano', 'warm', 'female lead vocal', 'clean', '', 'Dengeli',
                               lyrics=long_lyrics, has_audio=False, section_energy={'verse': 95})
        self.assertLessEqual(len(result['lyrics']), 5000)


class EndToEndTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.api = ReferenceAPI()
        self.api.output_dir = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def request(self, **changes):
        return {'brief': 'Hüzünlü bir arabesk şarkı', 'genre': 'Turkish arabesque', 'rhythm': 'Arabesk / 4-4',
                'target_bpm': 96, 'auto_technical': True, 'pattern_steps': 16, 'lyrics': LYRICS,
                'vocal_choice': 'Kadın vokal', **changes}

    def test_new_fields_flow_through_generate(self):
        result = self.api.generate(self.request(makam='hicaz', vocal_register='bariton', vocal_timbre=15,
                                                fusion_genre='afro house', fusion_ratio=35,
                                                section_energy={'chorus': 100}))
        self.assertTrue(result['ok'], result)
        self.assertIn('Hicaz', result['style'])
        self.assertIn('baritone', result['resolved']['vocals'])
        self.assertNotIn('female', result['resolved']['vocals'])
        self.assertTrue(result['resolved']['genre'].startswith('afro house'))
        self.assertIn(craft_options.energy_phrase(100), result['lyrics'])

    def test_an_instrumental_choice_ignores_vocal_design(self):
        result = self.api.generate(self.request(vocal_choice='Enstrümantal', vocal_register='tenor', vocal_backing='koro'))
        self.assertTrue(result['ok'], result)
        self.assertNotIn('tenor', result['style'])
        self.assertNotIn('choir', result['style'])

    def test_old_requests_behave_as_before(self):
        before = self.api.generate(self.request())
        after = self.api.generate(self.request(makam='', vocal_register='', fusion_ratio=None, section_energy={}))
        self.assertEqual((before['style'], before['lyrics']), (after['style'], after['lyrics']))

    def test_creative_options_accept_the_fusion_ratio(self):
        plan = self.api.creative_options(self.request(fusion_genre='afro house', fusion_ratio=20))
        self.assertTrue(plan['ok'], plan)
        self.assertTrue(plan['plan']['applied']['genre'].startswith('afro house'))

    def test_bootstrap_publishes_the_catalog(self):
        self.assertEqual(self.api.bootstrap()['craft'], craft_options.public_catalog())


class HttpTests(unittest.TestCase):
    def setUp(self):
        import server
        self.server = server
        self.temp = tempfile.TemporaryDirectory(prefix='melodex-craft-')
        self.previous = server.DATA
        server.DATA = Path(self.temp.name)
        self.client = server.app.test_client()

    def tearDown(self):
        self.server.shutdown()
        self.server.stopping.clear()
        self.server.DATA = self.previous
        self.temp.cleanup()

    def test_bootstrap_and_generate_over_http(self):
        boot = self.client.post('/api/bootstrap', json={}).get_json()
        self.assertEqual(boot['craft'], craft_options.public_catalog())
        reply = self.client.post('/api/generate', json={'brief': 'Hüzünlü arabesk şarkı', 'genre': 'Turkish arabesque',
            'rhythm': 'Arabesk / 4-4', 'target_bpm': 96, 'auto_technical': True, 'pattern_steps': 16,
            'lyrics': LYRICS, 'makam': 'ussak', 'vocal_register': 'alto', 'section_energy': {'chorus': 90, 'bogus': 5}})
        data = reply.get_json()
        self.assertEqual(reply.status_code, 200, data)
        self.assertIn('Ussak', data['style'])
        self.assertIn('alto', data['style'])

    def test_craft_script_is_served_and_shipped_to_windows(self):
        self.assertEqual(self.client.get('/craft.js').status_code, 200)
        self.assertIn("'craft.js'", (Path(__file__).parent / 'windows' / 'prepare_assets.py').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
