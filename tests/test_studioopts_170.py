# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0 (Discord, 27 December 2026: messwavei, a screenshot of the Car Editor Studio in French): the captions "finish" and
"highlight colour", the finishes ("Gloss") and the door options ("Primary body paint") stayed English in every language.
And he typed POL into the studio's search to find the Tempesta's police livery: the search now says where the police cars,
their liveries and light bars are."""
import json
import re
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nodescript                                                                   # noqa: E402

APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')
LANGS = {p.stem: json.loads(p.read_text('utf-8')) for p in (ROOT / 'ui' / 'i18n').glob('*.json')}


def fn(name):
    at = APP.index(f'\n  function {name}(')
    return APP[at:APP.index('\n  }\n', at) + 4]


def line(start):
    at = APP.index(f'\n  {start}')
    return APP[at:APP.index('\n', at + 1)]


def node(js):
    r = nodescript.run(['node', '-e', js], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Names(unittest.TestCase):
    def say(self, lang, names):
        words = json.dumps(LANGS.get(lang, {}), ensure_ascii=False)
        return node(f"const W = {words}, T = s => W[s] ?? s;\n{line('const ST_FLAKES')}\n{fn('stOptT')}\n"
                    f"console.log(JSON.stringify({json.dumps(names)}.map(stOptT)));")

    NAMES = ['Gloss', 'Gloss 2', 'Pearl shift 0.25, large flake', 'Pearl shift 1', 'Coated metal, rough · 1 (2)',
             'Coated metal, satin, second pattern · 3', 'Driver door in replacement colour 1, second kind', 'Primary body paint',
             'Metallic · 2', 'Twill Carbon, Gloss 2', 'Admiral Blue', '18k Gold']

    def test_french(self):
        self.assertEqual(self.say('fr', self.NAMES), [
            'Brillant', 'Brillant 2', 'Effet nacré 0.25, grosses paillettes', 'Effet nacré 1', 'Métal revêtu, rugueux · 1 (2)',
            'Métal revêtu, satiné, deuxième motif · 3', 'Portière conducteur en couleur de remplacement 1, deuxième type',
            'Peinture principale de la carrosserie', 'Métallisé · 2', 'Twill Carbon, Gloss 2', 'Admiral Blue', 'Or 18 carats'])

    def test_english_stays_as_it_was(self):
        self.assertEqual(self.say('en', self.NAMES), self.NAMES)

    def test_the_heading_of_a_list(self):
        js = (f"const pick = (W, r) => {{ const T = s => W[s] ?? s;\n{fn('stPaintHead')}\nreturn stPaintHead(r); }};\n"
              f"const fr = {json.dumps(LANGS['fr'], ensure_ascii=False)}, row = ['pPf', 'Primary finish', 'Primary', 'finish'];\n"
              "console.log(JSON.stringify([pick({}, row), pick(fr, row), pick(fr, ['da', 'All doors'])]));")
        self.assertEqual(node(js), ['Primary finish', 'Primaire: finition', 'Toutes les portières'])

    def test_the_words_are_in_every_language(self):
        for lang, words in LANGS.items():
            for key in ('finish', 'highlight colour', 'Pearl shift', 'large flake', 'second pattern', 'Gloss', 'Primary body paint',
                        'Both doors off', 'Police liveries and light bars come with the police cars.'):
                self.assertTrue(words.get(key), f'{lang}: {key}')

    def test_the_lists_use_them(self):
        for name, n in (('stPaintUi', 1), ('stDoorUi', 1), ('stLightList', 4)):
            self.assertEqual(fn(name).count('stOptT('), n, name)
            self.assertNotIn('esc(T(o[1]))', fn(name))


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class PoliceSearch(unittest.TestCase):
    def note(self, queries):
        return node(f"const T = s => s, esc = s => String(s), ST = {{gq: ''}};\n{line('const ST_POLICE_Q')}\n{line('const stPoliceNote')}\n"
                    f"console.log(JSON.stringify({json.dumps(queries)}.map(q => {{ ST.gq = q; return stPoliceNote(); }})));")

    def test_police_words_say_where_it_is(self):
        for q, out in zip(['POL', 'police livery', 'policía', 'Polizei', 'sheriff', 'cop', 'полиция'],
                          self.note(['POL', 'police livery', 'policía', 'Polizei', 'sheriff', 'cop', 'полиция'])):
            self.assertIn('data-act="st-exit" data-to="police"', out, q)
            self.assertIn('Lights and siren in Customize', out, q)

    def test_other_words_say_nothing(self):
        self.assertEqual(self.note(['', 'pole', 'polished lip', 'copper', 'spoiler', 'skull']), [''] * 6)

    def test_both_searches_have_it_and_the_button_leads_there(self):
        self.assertEqual(fn('stSearch').count('${stPoliceNote()}'), 2)
        exits = re.findall(r"if \(a === 'st-exit'\) \{.*?gaRender\(\)", APP, re.S)
        self.assertEqual(len(exits), 2)
        for e in exits:
            self.assertIn("'police'", e)


if __name__ == '__main__':
    unittest.main()
