"""What a game's camera and scale ask of buildings, rooms and yards, in one small file. Standard library only.

WHY. The numbers this plugin builds and checks with were found under a camera overhead: doors larger than life, black behind an open door, nothing under a roof. For another game they are wrong. So they
stand in one place, profiles/settings.json, with those numbers as the default, and a game says what differs in a file of its own, in its own repository:

  {"settings_version": 1, "view": "first"}                                                          an exploration game through the figure's eyes: doors and storeys at true scale, rooms closed overhead
  {"settings_version": 1, "view": "above", "pitch_deg": 55, "clear_way_m": 4}                       steeper from above, with 4 m to run through

HOW. lp --settings <file> <command ...>, the environment variable LOWPOLY_SETTINGS=<file>, or "settings" (a path, or the object itself) in a building's or a place's request, which wins. A building made with
settings of its own carries them in "built", and is checked by them later. Without any, everything is as it always was.

  figure_m      how tall the figure is: doors, storeys, the walker of the checks and the figure in the pictures go with it. Furniture is made for 1.8 m: scale a whole room by figure_m / 1.8
  view          above, third (behind the figure), first (its eyes), side
  pitch_deg     how far down the camera looks, for pictures and for what a low eave hides
  clear_way_m   at least this much stays open on the way through a yard, and round what one can run round ("loop"). null: what the place's card says, and 3 m for a loop
  doors         play, true, or shares of the play size: 0.8, or [width, height]                    storeys   play, true, or a share
  detail        seen: leave out what the view never shows (the underside of roofs; behind an open door stands a dark card). all: rooms one walks into with the roof on: roofs closed below, no cards

API  active() -> Settings       of(descriptor) -> the ones it names or carries, else active()       read(path or object) -> Settings       faults(value) -> [text]       take(argv) -> argv without --settings
  S.door([w, h])  S.storey(h)  S.window(w)  S.pitch(was)  S.eye() -> (degrees down, degrees to the side)  S.under(was)  S.gloom(was)       for whoever builds and draws
  S.human()  S.camera()  S.place(request)  S.mark()                                                                           for whoever checks and lays out"""
import copy, difflib, json, os

HERE = os.path.dirname(os.path.abspath(__file__)); ENV = 'LOWPOLY_SETTINGS'
with open(os.path.join(HERE, 'profiles', 'settings.json'), encoding='utf-8') as _f: DEFAULT = json.load(_f)
with open(os.path.join(HERE, 'profiles', 'structure', 'human.json'), encoding='utf-8') as _f: HUMAN = json.load(_f)
VIEWS, SCALES = DEFAULT['views'], DEFAULT['scales']; KEYS = [k for k in DEFAULT if k not in ('views', 'scales')]


class SettingsError(ValueError): pass


def _num(v, a, b): return isinstance(v, (int, float)) and not isinstance(v, bool) and a <= v <= b


def faults(v, folder='.'):
    """[text]: what is wrong with a settings object (or a path to one, from folder); None is fine"""
    if v is None: return []
    if isinstance(v, str):
        try: v = _load(os.path.join(folder, v))
        except SettingsError as e: return [str(e)]
    if not isinstance(v, dict): return ['settings: an object, or the path of a file with one']
    err = []
    for k in sorted(set(v) - set(KEYS)): m = difflib.get_close_matches(k, KEYS, 1); err.append('settings.%s: no such setting%s; there are %s' % (k, ', did you mean %s?' % m[0] if m else '', ', '.join(KEYS[2:])))
    if v.get('settings_version', 1) != 1: err.append('settings.settings_version: 1')
    if v.get('view', 'above') not in VIEWS: err.append('settings.view: one of %s' % ', '.join(VIEWS))
    if 'figure_m' in v and not _num(v['figure_m'], .3, 6): err.append('settings.figure_m: 0.3 to 6')
    for k, a, b in (('pitch_deg', 0, 89), ('clear_way_m', .6, 20)):
        if v.get(k) is not None and not _num(v[k], a, b): err.append('settings.%s: %g to %g, or null' % (k, a, b))
    for k in ('doors', 'storeys'):
        x = v.get(k)
        if x is not None and not (isinstance(x, str) and x in SCALES or _num(x, .4, 3) or k == 'doors' and isinstance(x, list) and len(x) == 2 and all(_num(y, .4, 3) for y in x)): err.append('settings.%s: %s, or a share of the play size from 0.4 to 3%s' % (k, ', '.join(SCALES), ', or [width, height]' if k == 'doors' else ''))
    if v.get('detail') not in (None, 'seen', 'all'): err.append('settings.detail: seen or all')
    return err


def _load(path):
    try:
        with open(path, encoding='utf-8-sig') as f: return json.load(f)
    except OSError: raise SettingsError('settings: no file %s' % path)
    except ValueError as e: raise SettingsError('settings: %s is not JSON: %s' % (path, e))


class Settings:
    def __init__(self, said=None):
        self.said = said = {k: v for k, v in (said or {}).items() if k not in ('settings_version', 'about') and v is not None and v != DEFAULT.get(k)}; self.view = said.get('view', DEFAULT['view']); V = self.of = VIEWS[self.view]
        self.figure_m = said.get('figure_m', DEFAULT['figure_m']); self.size = self.figure_m / DEFAULT['figure_m']; self.detail = said.get('detail', V['detail']); self.clear_way_m = said.get('clear_way_m')
        d, s = said.get('doors', V['doors']), said.get('storeys', V['storeys']); self.doors = SCALES[d]['door'] if isinstance(d, str) else d if isinstance(d, list) else [d, d]; self.storeys = SCALES[s]['storey'] if isinstance(s, str) else s; self.up = self.storeys * self.size                    # what windows shrink or grow by with their storey

    # ---------- building and drawing
    def door(self, size): return [v * k * self.size for v, k in zip(size, self.doors)]
    def storey(self, h): return h * self.storeys * self.size

    def window(self, w):
        """a window goes with its storey: its size, and how high it sits"""
        if self.up != 1: w['size'] = [v * self.up for v in w['size']]; w['sill'] = w['sill'] * self.up
        return w

    def pitch(self, was, room=False):
        """degrees down for a picture whose own default is `was`"""
        if 'pitch_deg' in self.said: return float(self.said['pitch_deg'])
        return was if self.view == DEFAULT['view'] else float(self.of['room_pitch_deg' if room else 'pitch_deg'])

    def eye(self): return self.pitch(float(self.of['pitch_deg'])), float(self.of['turn_deg'])
    def under(self, was='soffit'): return 'full' if self.detail == 'all' and was == 'soffit' else was
    def gloom(self, was): return dict(was, cards=False) if self.detail == 'all' and isinstance(was, dict) else was

    # ---------- checking and laying out
    def human(self):
        """profiles/structure/human.json for this figure, these doors and storeys. Furniture stays as it is: it is made for 1.8 m"""
        if not self.said: return HUMAN
        H = copy.deepcopy(HUMAN); k = self.size; H['door']['width'], H['door']['height'] = self.door([H['door']['width'], H['door']['height']]); H['storey'] = self.storey(H['storey'])
        for a, b in (('step', 'max'), ('step', 'grand'), ('walker', 'radius'), ('walker', 'height'), ('walker', 'step'), ('walker', 'stairs')): H[a][b] *= k
        H['walker']['radius'] *= min(1, max(.8, self.doors[0]))                                 # 0.35 m is play size too: through a true door go shoulders of half a metre
        H['thick']['p'], H['thick']['s'] = self.of['thin_m']; return H

    def camera(self):
        """the camera of a place's request. free: it goes everywhere, so no side of a room is the near one and nothing is hidden for good"""
        return dict({'pitch_deg': self.pitch(50, True), 'heading_deg': 0}, **({} if self.of['fixed'] else {'free': True}))

    def place(self, q, outdoor=False):
        """a place's request (compose.request) under these settings: its camera, unless it names one of its own; the way through a yard; the width of a loop that was asked for without one"""
        L = q['limits']
        if isinstance(L.get('loop'), dict): L['loop'] = dict({'width_m': self.clear_way_m or 3, 'island_m2': 4}, **L['loop'])
        if self.said and all(q['camera'].get(k, v) == v for k, v in (('pitch_deg', 50), ('heading_deg', 0))): q['camera'] = dict(q['camera'], **self.camera())
        if outdoor and self.clear_way_m and isinstance(L.get('lane_m'), (int, float)): L['lane_m'] = max(L['lane_m'], self.clear_way_m)
        if 'settings' in q: q['settings'] = self.said                                          # the layout stands on its own
        return q

    def mark(self): return {'settings': self.said} if self.said else {}


_kept = {}


def read(v):
    err = faults(v)
    if err: raise SettingsError('; '.join(err))
    return Settings(_load(v) if isinstance(v, str) else v)


def active():
    """the settings of this run: the file LOWPOLY_SETTINGS names, or the defaults"""
    p = os.environ.get(ENV) or None
    if p not in _kept: _kept[p] = read(p)
    return _kept[p]


def of(d, folder='.'):
    """the settings a request or a species names or carries, else this run's. folder: where a path in it starts"""
    v = (d or {}).get('settings') or ((d or {}).get('built') or {}).get('settings') if isinstance(d, dict) else None
    return active() if v is None else read(os.path.join(folder, v) if isinstance(v, str) else v)


def take(argv):
    """argv without --settings <file> (or --settings=<file>); the file holds for this run and what it starts"""
    out, i = [], 0
    if not any(a.partition('=')[0] == '--settings' for a in argv): return argv
    while i < len(argv):
        n, eq, v = argv[i].partition('=')
        if n != '--settings': out.append(argv[i]); i += 1; continue
        if not eq:
            i += 1
            if i >= len(argv): raise SettingsError('--settings needs a file')
            v = argv[i]
        i += 1; read(v); os.environ[ENV] = os.path.abspath(v)
    return out
