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

    def test_turkish_and_english_exclusions_are_understood(self):
        from music_direction import forbidden_instruments as blocked
        self.assertEqual(blocked('davulsuz bir caz parçası'), ['drum'])
        self.assertEqual(blocked('piyanosuz sakin şarkı'), ['piano'])
        self.assertEqual(blocked('perküsyonsuz bir şarkı'), ['percussion'])
        self.assertEqual(blocked('saksafon olmasın'), ['saxophone'])
        self.assertEqual(blocked('keman olmadan'), ['violin'])
        self.assertEqual(blocked('no drums please'), ['drum'])
        self.assertEqual(blocked('bas gitar olmasın'), ['bass guitar'])
        # An exclusion must not spread to instruments that were asked for.
        self.assertEqual(blocked('Piyano ve kontrbas, davul olmasın'), ['drum'])
        self.assertEqual(blocked('Piyano ve kontrbas olsun davul olmasın'), ['drum'])
        self.assertEqual(blocked('Akustik gitar ve piyano istiyorum'), [])

    def test_excluded_instruments_stay_out_of_every_output(self):
        data = self.request(genre='contemporary jazz', lyrics='[Verse]\nGece\n\n[Chorus]\nSabah',
                            brief='Davulsuz sakin bir caz parçası, piyano ve kontrbas', auto_tempo=True, auto_rhythm=True)
        plan = self.api.creative_options(data)['plan']
        for item in plan['arrangements']:
            self.assertNotRegex(item['arrangement'] + ' ' + item['song_traffic'], r'(?i)drum')
        for item in plan['compatible'] + plan['surprise']:
            self.assertNotRegex(item['name'], r'(?i)drum')
        result = self.api.generate({**data, 'arrangement_plan': plan['arrangements'][0]['arrangement'],
                                    'song_traffic': plan['arrangements'][0]['song_traffic']})
        self.assertTrue(result['ok'], result)
        self.assertNotRegex(result['style'] + '\n' + result['lyrics'], r'(?i)drum')
        self.assertIn('upright bass', result['resolved']['instruments'])

    def test_a_drumless_request_also_cleans_the_rhythm_tag(self):
        data = self.request(genre='acoustic music, organic unplugged arrangement', lyrics='',
                            brief='Davulsuz olsun, akustik gitar ve piyano öne çıksın', rhythm='Acoustic Pop / 4-4',
                            auto_tempo=True, auto_rhythm=False)
        result = self.api.generate(data)
        self.assertTrue(result['ok'], result)
        self.assertNotRegex(result['style'], r'(?i)kick|brush|drum|snare')
        self.assertIn('acoustic-pop groove', result['style'])

    def test_a_named_instrument_that_was_refused_falls_back_to_the_genre_profile(self):
        jazz = expand_brief('Davul olmasın, sakin bir caz parçası', 'Pop / 4-4', 88, genre_hint='contemporary jazz')
        self.assertNotIn('drum', jazz['instruments'])
        self.assertIn('upright bass', jazz['instruments'])

    def test_kontrbas_and_synth_bass_are_recognised(self):
        self.assertEqual(extract_instruments('piyano ve kontrbas'), 'piano, upright bass')
        self.assertEqual(extract_instruments('elektro gitar, synth bas'), 'electric guitar, synth bass')

    def test_voice_words_match_whole_words_and_mixed_voices_make_a_duet(self):
        self.assertEqual(expand_brief('malevolent dark track', 'Pop / 4-4', 96)['vocals'], 'warm expressive lead vocal')
        self.assertEqual(expand_brief('altogether calm song', 'Pop / 4-4', 96)['vocals'], 'warm expressive lead vocal')
        self.assertEqual(expand_brief('kadın ve erkek vokal', 'Pop / 4-4', 96)['vocals'], 'contrasting male and female duet vocals')
        self.assertEqual(expand_brief('Erkek vokal ile sakin', 'Pop / 4-4', 96)['vocals'], 'expressive male lead vocal')

    def test_film_music_is_cinematic_not_generic_orchestra(self):
        self.assertEqual(expand_brief('Orkestral sinematik film müziği', 'Pop / 4-4', 90)['genre'], 'cinematic soundtrack')

    def test_section_wording_follows_the_genre(self):
        lyrics = '[Verse]\nGecede bir ışık var\n\n[Chorus]\nYine de bir umut var'
        outputs = {}
        for genre in ('trap', 'ambient soundscape', 'heavy metal', 'contemporary jazz'):
            result = self.api.generate(self.request(brief='Bir şarkı', genre=genre, lyrics=lyrics, auto_tempo=True, auto_rhythm=True))
            self.assertTrue(result['ok'], result)
            self.assertNotRegex(result['style'] + result['lyrics'], r'(?i)dry studio|headroom')
            outputs[genre] = result['lyrics']
        self.assertNotIn('pick transients', outputs['trap'])
        self.assertIn('long tails', outputs['ambient soundscape'])
        self.assertIn('anthemic', outputs['heavy metal'])
        self.assertEqual(len({text for text in outputs.values()}), 4)

    def test_rock_folk_and_arabesk_get_their_own_song_forms(self):
        titles = {}
        for genre in ('modern hard rock', 'Anatolian folk, contemporary Turkish folk', 'Turkish arabesque, dramatic orchestral pop'):
            plan = self.api.creative_options(self.request(genre=genre, brief='Bir şarkı', auto_rhythm=True))['plan']
            titles[genre] = [item['title'] for item in plan['arrangements']]
        self.assertIn('Riff ve nakarat', titles['modern hard rock'])
        self.assertIn('Saz önde', titles['Anatolian folk, contemporary Turkish folk'])
        self.assertIn('Dramatik giriş', titles['Turkish arabesque, dramatic orchestral pop'])
        self.assertNotIn('Kanca odaklı', sum(titles.values(), []))

    def test_picked_instruments_lead_the_list_and_extras_stay(self):
        result = expand_brief('Sakin bir şarkı', 'Pop / 4-4', 90, genre_hint='contemporary pop', use=['piano', 'violin'])
        first = [item.strip() for item in result['instruments'].split(',')][:2]
        self.assertTrue(any('piano' in item for item in first[:1]), result['instruments'])
        self.assertIn('violin', result['instruments'])
        self.assertGreater(len(result['instruments'].split(',')), 2)

    def test_picked_exclusions_leave_every_output(self):
        request = self.request(instruments_avoid=['drum', 'guitar'], genre='contemporary pop', rhythm='Pop / 4-4')
        plan = self.api.creative_options(request)['plan']
        self.assertNotRegex(plan['instruments'].lower(), r'drum|guitar')
        for item in plan['arrangements'] + plan['compatible'] + plan['surprise']:
            self.assertNotRegex(' '.join(str(value) for value in item.values()).lower(), r'drum|guitar')
        selected = plan['arrangements'][0]
        result = self.api.generate({**request, 'arrangement_plan': selected['arrangement'], 'song_traffic': selected['song_traffic'],
                                    'instrument_additions': 'acoustic guitar, muted trumpet'})
        self.assertTrue(result['ok'], result)
        text = (result['style'] + result['lyrics']).lower()
        self.assertNotRegex(text, r'drum|guitar|\bkick\b|snare')
        self.assertIn('muted trumpet', text)

    def test_only_selected_keeps_the_ensemble_exact(self):
        request = self.request(instruments_use=['piano', 'violin', 'cello'], instruments_only=True,
                               genre='contemporary pop', rhythm='Pop / 4-4')
        plan = self.api.creative_options(request)['plan']
        self.assertTrue(plan['only_selected'])
        self.assertEqual(plan['compatible'] + plan['surprise'], [])
        self.assertEqual(sorted(item.strip() for item in plan['instruments'].split(',')),
                         sorted(['piano', 'expressive solo violin', 'warm cello']))
        selected = plan['arrangements'][2]
        result = self.api.generate({**request, 'arrangement_plan': selected['arrangement'], 'song_traffic': selected['song_traffic'],
                                    'instrument_additions': 'muted trumpet'})
        self.assertTrue(result['ok'], result)
        self.assertNotIn('muted trumpet', result['style'].lower())
        self.assertNotRegex(result['style'].lower(), r'drum|guitar|bass|synth|percussion')
        self.assertNotIn('surprise instrument', selected['arrangement'])

    def test_conflicting_picks_are_explained_and_unknown_ids_ignored(self):
        from music_direction import parse_instrument_choice
        self.assertEqual(parse_instrument_choice({'instruments_use': ['piano', 'nope', 'violin'],
                                                  'instruments_avoid': ['piano', 'drum'], 'instruments_only': True}),
                         (['violin'], ['piano', 'drum'], True))
        self.assertEqual(parse_instrument_choice({'instruments_only': True}), ([], [], False))
        result = expand_brief('Sakin bir şarkı', 'Pop / 4-4', 90, genre_hint='contemporary pop', use=['violin'], avoid=['string'])
        self.assertTrue(result['instrument_notes'])
        self.assertNotIn('violin', result['instruments'])

    def test_string_exclusion_does_not_remove_a_nylon_string_guitar(self):
        from music_direction import filter_instruments
        self.assertEqual(filter_instruments('nylon-string guitar, chamber strings, cello', ['string']), 'nylon-string guitar')


if __name__ == '__main__':
    unittest.main()
