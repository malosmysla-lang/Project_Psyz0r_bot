# minqlx - A Quake Live server administrator bot.
# Copyright (C) 2015 Mino <mino@minomino.org>
# Based on the original minqlx-plugins workshop.py.
# GNU General Public License version 3 or later.
# Source: https://github.com/MinoMino/minqlx-plugins/blob/master/workshop.py
# This program is provided without warranty; see https://www.gnu.org/licenses/gpl-3.0.html.
import minqlx

def merge_references(value, references):
    result = []
    seen = set()
    for token in str(value).split() + [str(v) for v in references]:
        token = token.strip()
        if not token.isascii() or not token.isdecimal() or not 0 < int(token) < 2**64:
            continue
        token = str(int(token))
        if token not in seen:
            result.append(token)
            seen.add(token)
    return ' '.join(result) + (' ' if result else '')

class workshop(minqlx.Plugin):
    def __init__(self):
        self.add_hook('map', self.handle_map)
        self.add_hook('new_game', self.handle_map)
        self.add_hook('set_configstring', self.on_configstring, priority=minqlx.PRI_LOWEST)
        self.set_cvar_once('qlx_workshopReferences', '')
        self.handle_map()

    def references(self):
        return minqlx.Plugin.get_cvar('qlx_workshopReferences', list) or []

    def on_configstring(self, index, value):
        if index != 715:
            return
        updated = merge_references(value, self.references())
        if updated != value:
            return updated  # Return replacement; never recurse into set_configstring.

    @minqlx.next_frame
    def handle_map(self, *_):
        if not self.game:
            return
        current = minqlx.get_configstring(715)
        updated = merge_references(current, self.references())
        if current != updated:
            minqlx.set_configstring(715, updated)
        self.logger.info('Workshop mandatory references: %s', updated.strip())
