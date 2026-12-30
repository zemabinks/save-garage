"""Names for the NPC clothes catalogue's pieces that have none (1.70.0): ui/wardrobe/npc-names.json holds the game's and
the community's names, and thousands of pieces only other characters wear are in neither, so their tiles showed the model
code ("armortorsoswat_mr1_001") and a search for the character found nothing. engine/npcweardata.py has a plain name for
them, worked out from that model code, with who wears it: "SWAT body armor (worn by Méndez)". This adds those; a name
already there always stays. Run again after tools/gen_npcwear.py."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'engine'))
import npcweardata                                                                   # noqa: E402

PATH = os.path.join(ROOT, 'ui', 'wardrobe', 'npc-names.json')


def main():
    with open(PATH, encoding='utf-8') as f:
        names = json.load(f)
    had = len(names)
    for h, p in npcweardata.WEAR_PIECES.items():
        if h not in names and '(worn by ' in p['label']:
            names[h] = {'cat': p['cat'], 'name': p['label']}
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(names, f, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    print('%d names, %d added' % (len(names), len(names) - had))


if __name__ == '__main__':
    main()
