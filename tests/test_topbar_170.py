"""The bar that stays at the top (1.70.0). Inside an Edit section the section bar sticks; the top bar, which is taller,
stayed there too and covered it at every window size, and in a small window it took half of the screen. A place Find a
feature or a Help link scrolls to keeps the height of the bar above it (--top-room)."""
import re
import unittest
from pathlib import Path

UI = Path(__file__).resolve().parents[1] / 'ui'
CSS = (UI / 'styles.css').read_text(encoding='utf8')
APP = (UI / 'app.js').read_text(encoding='utf8')


class TopBar(unittest.TestCase):
    def test_the_top_bar_leaves_the_place_to_the_section_bar(self):
        self.assertIn('body:has(.edit-nav) .mast { position: relative; }', CSS)

    def test_it_scrolls_away_in_a_small_window(self):
        self.assertRegex(CSS, r'@media \(max-width: 64rem\), \(max-height: 47\.5rem\) \{ \.mast \{ position: relative; \} \}')
        self.assertRegex(CSS, r'@media \(max-width: 600px\), \(max-height: 32rem\) \{ #main \.edit-nav \{ position: relative; \} \}')

    def test_every_scroll_margin_follows_the_bar(self):
        for sel in ('.help-group', '.qa', '.pp3-sgroup'):
            rule = re.search(r'^' + re.escape(sel) + r' \{[^}]*scroll-margin-top[^}]*\}', CSS, re.M)
            self.assertIn('var(--top-room', rule.group(0), sel)
        self.assertNotIn('scroll-margin-top: 8.5rem', CSS)

    def test_the_height_is_measured_before_a_jump(self):
        for name in ('helpGo', 'findLocate'):
            body = APP[APP.index(f'function {name}('):][:3000]
            self.assertLess(body.index('topRoom();'), body.index('.scrollIntoView('), name)
        self.assertIn("getComputedStyle(bar).position === 'sticky' ? bar.offsetHeight : 0", APP)


if __name__ == '__main__':
    unittest.main()
