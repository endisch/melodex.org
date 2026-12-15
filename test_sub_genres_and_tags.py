"""Sub-genre descriptions, per-section lyric tags and the picker assets."""
import json
import tempfile
import unittest
from pathlib import Path

import server
from desktop import ReferenceAPI, compose_genre

ROOT = Path(__file__).parent
SONG = ('[Verse 1]\nGece uzun yol\nYalnız kaldım bu şehirde\nSen yoksun\n\n[Chorus]\nDön bana dön\nBu yürek sensiz durur\n\n'
        '[Verse 2]\nSabah olur yine\nIşık düşer pencereme\n\n[Pre-Chorus]\nBiraz daha\nBiraz daha\n\n'
        '[Chorus]\nDön bana dön\nBu yürek sensiz durur\n\n[Bridge]\nBir yol vardı\nGeri dönmeyen\n\n'
        '[Chorus]\nDön bana dön\nBu yürek sensiz durur')


def catalogue_styles():
    for family in json.loads((ROOT / 'ui' / 'genre-catalogue.json').read_text(encoding='utf-8')):
        for style in family['styles']:
            yield style['label'], style['prompt']


class _Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.api = ReferenceAPI()
        self.api.output_dir = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def make(self, **changes):
        data = {'brief': 'Sakin başlayan, nakaratta güçlenen bir şarkı', 'rhythm': 'Pop / 4-4', 'target_bpm': 100,
                'auto_technical': True, 'line_cues': True, 'lyrics': SONG, **changes}
        result = self.api.generate(data)
        self.assertTrue(result['ok'], result)
        return result


class SubGenreTests(_Base):
    def test_every_sub_genre_keeps_its_name_and_the_style_limit(self):
        styles = list(catalogue_styles())
        self.assertGreater(len(styles), 250)
        for label, prompt in styles:
            self.assertLessEqual(len(prompt), 150, label)
            self.assertNotIn(';', prompt, label)
            style = self.make(genre=prompt, lyrics='')['style']
            self.assertLessEqual(len(style), 1000, label)
            self.assertTrue(style.casefold().startswith(prompt.split(',')[0].strip().casefold()), (label, style[:60]))

    def test_sub_genres_do_not_all_share_one_instrument_default(self):
        generic = 'acoustic drum kit layered with electronic percussion'
        fallbacks = [label for label, prompt in catalogue_styles()
                     if generic in self.make(genre=prompt, lyrics='')['style']]
        self.assertLessEqual(len(fallbacks), 2, fallbacks)

    def test_avoided_instruments_leave_the_genre_description_too(self):
        prompt = next(p for label, p in catalogue_styles() if label == 'Synthpop')
        style = self.make(genre=prompt, instruments_avoid=['drum'])['style']
        self.assertTrue(style.startswith('synthpop'))
        self.assertNotRegex(style.casefold(), r'drum|snare|kick')

    def test_fusion_keeps_the_short_wording_and_both_genres_when_descriptions_are_long(self):
        self.assertEqual(compose_genre('Turkish arabesque', 'afro house'),
                         'Turkish arabesque; controlled fusion with afro house; preserve the primary genre identity')
        primary = 'soft rock, warm clean electric guitar, Rhodes piano, smooth bass, gentle backbeat, polished 1970s radio sound'
        secondary = 'jazz, piano trio interplay, upright bass, brushed drums, swung ghost notes, smoky club warmth'
        for ratio in (None, 70, 90, 50, 30, 5):
            text = compose_genre(primary, secondary, ratio)
            self.assertLessEqual(len(text), 190, (ratio, text))
            self.assertIn('jazz' if ratio is None or ratio >= 15 else 'soft rock', text)
            self.assertIn('soft rock', text)
            self.assertIn('jazz', text)


class LyricTagTests(_Base):
    def tags(self, **changes):
        return [line for line in self.make(**changes)['lyrics'].splitlines() if line.startswith('[')]

    def test_second_verse_and_final_chorus_are_not_copies(self):
        tags = self.tags(genre='synthpop')
        verses = [t for t in tags if t.startswith('[Verse')]
        choruses = [t for t in tags if t.startswith('[Chorus')]
        self.assertEqual(len(verses), 2)
        self.assertNotEqual(verses[0].split(':', 1)[1], verses[1].split(':', 1)[1])
        self.assertIn('Second verse', verses[1])
        self.assertEqual(len(choruses), 3)
        self.assertEqual(len({t.split(':', 1)[1] for t in choruses}), 3)
        self.assertIn('Final chorus', choruses[-1])

    def test_chorus_only_vocal_cues_stay_out_of_verse_tags(self):
        tags = self.tags(genre='soft rock', brief='Bir şarkı')
        for tag in (t for t in tags if t.startswith('[Verse')):
            self.assertNotIn('chorus', tag.casefold())

    def test_each_section_closes_toward_the_section_that_follows(self):
        lines = self.make(genre='synthpop')['lyrics'].splitlines()
        closings = [line for line in lines if line.startswith('[') and ':' not in line and 'End Track' not in line]
        self.assertGreaterEqual(len(set(closings)), 5, closings)
        self.assertTrue(any('pre-chorus' in line for line in closings))
        self.assertTrue(any('final chorus' in line for line in closings))

    def test_wording_follows_the_genre_in_the_chorus(self):
        ambient = ' '.join(self.tags(genre='ambient soundscape'))
        self.assertNotIn('strong downbeats', ambient)
        self.assertIn('Final bloom', ambient)
        self.assertIn('Final hook', ' '.join(self.tags(genre='trap')))

    def test_avoided_drums_never_reach_a_tag(self):
        text = self.make(genre='heavy metal', instruments_avoid=['drum'])['lyrics'].casefold()
        self.assertNotRegex(text, r'drum|snare|kick')

    def test_long_songs_still_fit_with_distinct_compact_tags(self):
        long_song = '\n\n'.join(f'[Verse {i}]\n' + '\n'.join(f'Uzun bir söz satırı burada duruyor {i} {j}' for j in range(12))
                               for i in range(1, 15))
        result = self.make(genre='pop', lyrics=long_song)
        self.assertLessEqual(len(result['lyrics']), 5000)


class PickerAssetTests(unittest.TestCase):
    def test_picker_is_served_and_shipped_to_windows(self):
        client = server.app.test_client()
        self.assertEqual(client.get('/picker.js').status_code, 200)
        self.assertIn("'picker.js'", (ROOT / 'windows' / 'prepare_assets.py').read_text(encoding='utf-8'))
        html = client.get('/').get_data(as_text=True)
        self.assertLess(html.index('/picker.js'), html.index('/main.js'))


if __name__ == '__main__':
    unittest.main()
