"""Exercise the installed command surface, not the term table."""
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1] / 'skills/blender-workshop'
CASES = (
    ('human-production', 'realistische Menschen erstellen', 'build a realistic human'),
    ('human-proportions', 'Körperproportionen einstellen', 'human body proportions'),
    ('human-reference-fit', 'Körper an Fotos anpassen', 'fit body to photos'),
    ('human-anatomy', 'menschliche Anatomie modellieren', 'human anatomy'),
    ('human-variation', 'Körpervarianten erstellen', 'body shape variants'),
    ('human-face-realism', 'realistisches Gesicht modellieren', 'realistic face'),
    ('human-eyes', 'Augenlider schließen nicht', "eyes won't close"),
    ('human-mouth', 'Zähne schweben beim Sprechen', 'floating teeth'),
    ('human-skin', 'Hautporen und Sommersprossen', 'skin pores'),
    ('human-hands-feet', 'Hände und Füße modellieren', 'hands and feet'),
    ('hair-guides', 'Haaransatz modellieren', 'hair guides'),
    ('hair-cards', 'Haarkarten erstellen', 'hair cards'),
    ('hair-headwear', 'Haare unter Mütze', 'hair under hat'),
    ('garment-patterns', 'Schnittmuster für Kleidung', 'garment patterns'),
    ('garment-seams', 'Naht geht auf', 'seams split'),
    ('garment-drape', 'Stoff fällt steif', 'cloth drape'),
    ('garment-layers', 'Jacke über Hemd', 'layered clothing'),
    ('garment-materials', 'Kleiderstoff kalibrieren', 'fabric swatch'),
    ('garment-details', 'Saum umschlagen', 'rolled hem'),
    ('garment-footwear', 'Schuhe modellieren', 'model shoes'),
    ('garment-accessories', 'Brille verrutscht', 'glasses slide'),
    ('garment-motion-check', 'Hose clippt beim Sitzen', 'trousers clip when sitting'),
    ('garment-cache', 'Stoffsimulation aktualisiert nicht', 'stale cloth cache'),
    ('historical-clothing', 'historische Kleidung', 'historical clothing'),
    ('human-retarget', 'Bewegung übertragen', 'retarget motion'),
    ('human-speech', 'Lippensynchronisation', 'lip sync'),
    ('character-game-export', 'Spielfigur exportieren', 'export game character'),
    ('character-package', 'Outfit speichern', 'package outfit'),
    ('character-review', 'Kleidung mit Vorlage vergleichen', 'review garment fidelity'),
)


def lookup(*args):
    return subprocess.check_output([sys.executable, '-B', 'scripts/workshop.py', *args],
                                   cwd=ROOT, timeout=10, encoding='utf-8')


class HumanWorkflowTest(unittest.TestCase):
    def test_bilingual_first_hit_and_size(self):
        for topic, german, english in CASES:
            for query in (german, english):
                with self.subTest(query=query):
                    answer = lookup('find', '--', query)
                    self.assertTrue(answer.startswith(f'Section: {topic} |'), answer[:100])
                    for label in ('**Action:**', '**Pass:**', '**If it fails:**'):
                        self.assertEqual(answer.count(label), 1)
                    self.assertLess(len(answer), 1250)

    def test_continue_without_repeating_or_switching_to_a_period(self):
        for topic, german, english in CASES:
            with self.subTest(topic=topic):
                response = lookup('find', '--seen', topic, '--', german)
                self.assertIn(f'Already read: {topic}.', response)
                self.assertNotIn('**Action:**', response)
                self.assertNotIn('central-swiss-1500', response)
                self.assertLess(len(response), 240)

    def test_specific_problems_over_general_brief(self):
        for query, topic in (
            ('realistic human with floating teeth', 'human-mouth'),
            ('realistischer Mensch: Naht geht auf', 'garment-seams'),
            ('Jeans beim Sitzen', 'garment-motion-check'),
            ('realistic human likeness', 'human-face-realism'),
            ('avatar tailoring', 'avatar-tailoring'),
            ('skin looks like plastic', 'skin-plastic'),
            ('VTuber aus Referenzbildern', 'avatar-production'),
            ('VRM spring bones', 'avatar-springs'),
        ):
            with self.subTest(query=query):
                answer = lookup('find', '--', query)
                self.assertTrue(answer.startswith(f'Section: {topic} |'), answer[:100])
