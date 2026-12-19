# Early startup diagnostics: capture failures before Kivy reaches App.build().
import sys as _startup_sys
import traceback as _startup_traceback
from pathlib import Path as _StartupPath

def _startup_record(stage, error=None):
    try:
        target = _StartupPath('/sdcard/Download/H3VR2SaveEditor_Backups')
        target.mkdir(parents=True, exist_ok=True)
        with (target / 'startup_crash.log').open('a', encoding='utf-8') as stream:
            stream.write('\\n=== ' + str(stage) + ' ===\\n')
            if error is not None:
                stream.write(''.join(_startup_traceback.format_exception(type(error), error, error.__traceback__)))
    except Exception:
        pass
    try:
        _startup_sys.stderr.write('[H3VR2 Save Editor] ' + str(stage) + '\\n')
        _startup_sys.stderr.flush()
    except Exception:
        pass

def _startup_excepthook(exc_type, exc_value, exc_tb):
    _startup_record('UNCAUGHT PYTHON STARTUP ERROR', exc_value)
    try:
        _startup_sys.__excepthook__(exc_type, exc_value, exc_tb)
    except Exception:
        pass

_startup_sys.excepthook = _startup_excepthook
_startup_record('main.py entered; importing editor modules')

from pathlib import Path
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.togglebutton import ToggleButton
from kivy.utils import platform

def _load_editor_modules():
    # Delay editor-specific imports until App.build(), where failures can be
    # displayed on-screen instead of killing PythonActivity during startup.
    import importlib
    modules = {
        'shizuku_sync': ('request_shizuku_permission', 'pull_via_shizuku', 'push_via_shizuku', 'SHIZUKU_CACHE'),
        'quest_saf': ('launch_quest_folder_picker', 'pull_saf_to_cache', 'push_cache_slot_to_saf', 'get_saved_uri'),
        'op_builds': ('KITS', 'apply_op_kit'),
        'help_dialog': ('open_help_popup', 'maybe_show_first_run_help'),
        'h3vr2save.model.profile': ('Profile',),
        'h3vr2save.model.fields': ('Economy', 'INT_MAX', 'get_economy', 'set_economy', 'get_xp', 'set_xp', 'get_level', 'get_unlocks', 'set_unlocks', 'get_flags', 'set_flag', 'set_all_shop_prices'),
        'h3vr2save.model.inventory': ('list_inventory', 'add_item', 'can_add'),
        'h3vr2save.catalog': ('Catalog', 'pick_catalog'),
        'h3vr2save.levels': ('XP_LIMIT', 'MAX_LEVEL', 'xp_for_level'),
        'h3vr2save.backups.store': ('BackupStore',),
        'h3vr2save.service': ('save_to_folder',),
        'h3vr2save.devices.save_sources': ('find_profile_folder', 'discover_profile_slots'),
    }
    loaded = {}
    for module_name, names in modules.items():
        module = importlib.import_module(module_name)
        for name in names:
            loaded[name] = getattr(module, name)
    loaded['SAF_CACHE_ROOT'] = importlib.import_module('quest_saf').CACHE_ROOT
    loaded['restore_backup'] = importlib.import_module('h3vr2save.service').restore
    loaded['datetime'] = importlib.import_module('datetime').datetime
    globals().update(loaded)
    globals()['SAFE_MAX_XP'] = str(XP_LIMIT - 1)
    globals()['SAFE_MAX_STAT'] = str(INT_MAX)
    _startup_record('All editor modules imported successfully')
QUEST_SAVE_ROOT = Path('/sdcard/Android/data/com.rustltd.h3vr2/files/SaveData')
FALLBACK_SAVE_ROOT = Path('/sdcard/Download/H3VR2_Saves')
BACKUP_ROOT = Path('/sdcard/Download/H3VR2SaveEditor_Backups')
HUGE_VALUE = '100000000000000000000000000000000000000'
SAFE_MAX_XP = '0'  # populated after guarded editor imports
SAFE_MAX_STAT = '0'  # populated after guarded editor imports
Window.clearcolor = (0.06, 0.07, 0.09, 1)

def _load_cat():
    base = Path(__file__).resolve().parent
    # v1.4 archives have appeared with the snapshot either directly under
    # catalog/ or nested one level deeper as catalog/catalog/.
    candidates = (base / 'catalog', base / 'catalog' / 'catalog')
    last_error = None
    for folder in candidates:
        try:
            return Catalog.load(pick_catalog(folder, None))
        except (OSError, ValueError, KeyError) as exc:
            last_error = exc
    # Keep startup usable if a catalog is genuinely unavailable; the UI can
    # still load and report that item browsing is unavailable.
    return None

class FacilityEditor(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation='vertical', padding=8, spacing=5, **kw)
        self.profile, self.current_folder, self.selected_slot = None, None, 'Profile0'
        self.cat = _load_cat()
        self.inputs, self.slot_buttons, self.tab_btns, self.tab_views = {}, {}, {}, {}
        self._log_lines = []
        self._save_roots = []
        top = BoxLayout(size_hint_y=None, height=40, spacing=6)
        top.add_widget(Label(text='H3VR2 // SAVE EDITOR v1.4', bold=True, font_size='14sp', color=(1, 0.52, 0.12, 1), size_hint_x=1.1))
        self.unlimited_btn = ToggleButton(text='UNLIMITED: ON', state='down', background_normal='', background_color=(0.85, 0.35, 0.08, 1), bold=True, font_size='10sp')
        self.unlimited_btn.bind(on_press=self._toggle_unlimited)
        top.add_widget(self.unlimited_btn)
        for name, cb, col in ('MAX SAFE ALL', self.max_everything, (0.16, 0.55, 0.42, 1)), ('SHIZUKU / BYTEZUKU', self.connect_shizuku, (0.14, 0.52, 0.72, 1)), ('GRANT STORAGE', self.request_storage, (0.18, 0.22, 0.29, 1)), ('SAVE TO DEVICE', self.save_profile, (0.12, 0.62, 0.28, 1)), ('CONNECT QUEST FOLDER', self.connect_quest_folder, (0.12, 0.48, 0.68, 1)):
            b = Button(text=name, background_normal='', background_color=col, bold=True, font_size='10sp')
            b.bind(on_press=cb)
            top.add_widget(b)
        self.add_widget(top)
        self.add_widget(Label(text='WARNING: Unity int32 limits -> Max Safe Resources: 2,147,483,647 | Max Safe XP: 536,870,911 (Higher may wrap negative!)', size_hint_y=None, height=20, font_size='10sp', bold=True, color=(1, 0.78, 0.22, 1)))
        tbar = BoxLayout(size_hint_y=None, height=34, spacing=6)
        for tid, tlbl in (('econ', 'ECONOMY & LVL'), ('op', 'OP KITS'), ('vendos', 'CHIPR / VENDOS'), ('inv', 'INVENTORY'), ('flags', 'FLAGS & BACKUPS')):
            tb = ToggleButton(text=tlbl, group='tabs', allow_no_selection=False, background_normal='', background_color=(0.14, 0.18, 0.24, 1), bold=True, font_size='11sp')
            tb.bind(on_press=(lambda _, k=tid: self.switch_tab(k)))
            self.tab_btns[tid] = tb
            tbar.add_widget(tb)
        self.add_widget(tbar)
        main = BoxLayout(orientation='horizontal', spacing=8, size_hint_y=0.62)
        side = BoxLayout(orientation='vertical', size_hint_x=0.25, spacing=4)
        self.slot_scroll = ScrollView(size_hint_y=0.48, do_scroll_x=False)
        self.slot_list = GridLayout(cols=1, spacing=4, size_hint_y=None)
        self.slot_list.bind(minimum_height=self.slot_list.setter('height'))
        self.slot_scroll.add_widget(self.slot_list)
        side.add_widget(self.slot_scroll)
        self.lvl_lbl = Label(text='Level: --', size_hint_y=None, height=24, bold=True, font_size='12sp', color=(0.35, 0.85, 1, 1))
        side.add_widget(self.lvl_lbl)
        self.status = Label(text='Initializing...', font_size='10sp', halign='left', valign='top', color=(0.85, 0.88, 0.92, 1))
        self.status.bind(size=self.status.setter('text_size'))
        side.add_widget(self.status)
        main.add_widget(side)
        self.tab_area = BoxLayout(size_hint_x=0.75)
        main.add_widget(self.tab_area)
        self.add_widget(main)
        econ_box = BoxLayout(orientation='vertical', spacing=5)
        grid = GridLayout(cols=4, spacing=5)
        for f in ('Money', 'Meat', 'Metal', 'Mustard', 'XP'):
            grid.add_widget(Label(text=f.upper(), bold=True, font_size='12sp', color=(1, 0.65, 0.25, 1) if f != 'XP' else (0.35, 0.8, 1, 1), size_hint_x=0.22))
            ti = TextInput(text='0', input_filter='int', multiline=False, font_size='12sp', background_normal='', background_color=(0.1, 0.12, 0.16, 1), foreground_color=(1, 1, 1, 1), size_hint_x=0.44)
            if f == 'XP':
                ti.bind(text=self._on_xp_text)
            self.inputs[f] = ti
            grid.add_widget(ti)
            sv = SAFE_MAX_XP if f == 'XP' else SAFE_MAX_STAT
            bs = Button(text='MAX SAFE', size_hint_x=0.17, background_normal='', background_color=(0.16, 0.48, 0.36, 1), bold=True, font_size='10sp')
            bs.bind(on_press=(lambda _, fld=f, v=sv: self._set_field(fld, v, False)))
            grid.add_widget(bs)
            bh = Button(text='HUGE 10^38', size_hint_x=0.17, background_normal='', background_color=(0.75, 0.3, 0.1, 1), bold=True, font_size='10sp')
            bh.bind(on_press=(lambda _, fld=f: self._set_field(fld, HUGE_VALUE, True)))
            grid.add_widget(bh)
            continue
        econ_box.add_widget(grid)
        lrow = BoxLayout(size_hint_y=None, height=34, spacing=6)
        for lv in 25, 50, 100, MAX_LEVEL:
            lb = Button(text=f'SET LVL {lv}', background_normal='', background_color=(0.2, 0.35, 0.58, 1), bold=True, font_size='10sp')
            lb.bind(on_press=(lambda _, L=lv: self._set_level(L)))
            lrow.add_widget(lb)
        s1 = Button(text='$1 ALL SHOPS', background_normal='', background_color=(0.14, 0.58, 0.34, 1), bold=True, font_size='10sp')
        s1.bind(on_press=(lambda *_: self._set_shop_prices(1)))
        lrow.add_widget(s1)
        econ_box.add_widget(lrow)
        self.tab_views['econ'] = econ_box
        obox = BoxLayout(orientation='vertical', spacing=6)
        obox.add_widget(Label(text='ONE-TAP OP LOADOUTS (Spawns kit into Inventory grid + Max Safe Stats & Unlocks)', size_hint_y=None, height=24, bold=True, font_size='10sp', color=(1, 0.75, 0.25, 1)))
        for kkey, col in (('explosive', (0.8, 0.28, 0.12, 1)), ('heavy', (0.16, 0.48, 0.68, 1)), ('cursed', (0.58, 0.18, 0.78, 1))):
            info = KITS[kkey]
            row = BoxLayout(orientation='vertical', spacing=2)
            b = Button(text=f'GENERATE {info['title']}', size_hint_y=None, height=38, background_normal='', background_color=col, bold=True, font_size='11sp')
            b.bind(on_press=(lambda _, kk=kkey: self._apply_op_build(kk)))
            row.add_widget(b)
            lbl = Label(text=info['desc'], font_size='10sp', color=(0.82, 0.86, 0.9, 1), halign='left', valign='top')
            lbl.bind(size=lbl.setter('text_size'))
            row.add_widget(lbl)
            obox.add_widget(row)
        self.tab_views['op'] = obox
        vbox = BoxLayout(orientation='vertical', spacing=5)
        vtop = BoxLayout(size_hint_y=None, height=34, spacing=6)
        self.v_search = TextInput(hint_text='Search VendOS items...', multiline=False, font_size='11sp', background_normal='', background_color=(0.1, 0.12, 0.16, 1), foreground_color=(1, 1, 1, 1))
        self.v_search.bind(text=(lambda *_: self._refresh_vendos()))
        vtop.add_widget(self.v_search)
        vall = Button(text='UNLOCK ALL ITEMS', size_hint_x=0.45, background_normal='', background_color=(0.55, 0.22, 0.78, 1), bold=True, font_size='10sp')
        vall.bind(on_press=self._unlock_all_vendos)
        vtop.add_widget(vall)
        vbox.add_widget(vtop)
        self.v_list = GridLayout(cols=1, spacing=4, size_hint_y=None)
        self.v_list.bind(minimum_height=self.v_list.setter('height'))
        vsc = ScrollView()
        vsc.add_widget(self.v_list)
        vbox.add_widget(vsc)
        self.tab_views['vendos'] = vbox
        ibox = BoxLayout(orientation='vertical', spacing=5)
        self.i_search = TextInput(hint_text='Search storable capsules to add...', size_hint_y=None, height=34, multiline=False, font_size='11sp', background_normal='', background_color=(0.1, 0.12, 0.16, 1), foreground_color=(1, 1, 1, 1))
        self.i_search.bind(text=(lambda *_: self._refresh_inv()))
        ibox.add_widget(self.i_search)
        self.i_list = GridLayout(cols=1, spacing=4, size_hint_y=None)
        self.i_list.bind(minimum_height=self.i_list.setter('height'))
        isc = ScrollView()
        isc.add_widget(self.i_list)
        ibox.add_widget(isc)
        self.tab_views['inv'] = ibox
        fbox = BoxLayout(orientation='vertical', spacing=5)
        self.f_list = GridLayout(cols=1, spacing=4, size_hint_y=None)
        self.f_list.bind(minimum_height=self.f_list.setter('height'))
        fsc = ScrollView()
        fsc.add_widget(self.f_list)
        fbox.add_widget(fsc)
        self.tab_views['flags'] = fbox
        ch = BoxLayout(size_hint_y=None, height=22, spacing=8)
        ch.add_widget(Label(text='LIVE LOADING & FILE MONITOR', bold=True, font_size='10sp', color=(0.35, 0.85, 0.55, 1), halign='left', valign='middle'))
        rb = Button(text='RESCAN SAVES', size_hint_x=None, width=110, background_normal='', background_color=(0.18, 0.24, 0.32, 1), bold=True, font_size='10sp')
        rb.bind(on_press=(lambda *_: self.start_live_scan()))
        ch.add_widget(rb)
        self.add_widget(ch)
        self.log_scroll = ScrollView(size_hint_y=0.3, do_scroll_x=False)
        self.log_label = Label(text='', font_size='10sp', color=(0.75, 0.95, 0.8, 1), halign='left', valign='top', size_hint_y=None)
        self.log_label.bind(width=(lambda inst, w: setattr(inst, 'text_size', (w - 12, None))), texture_size=(lambda inst, ts: setattr(inst, 'height', max(ts[1] + 8, self.log_scroll.height))))
        self.log_scroll.add_widget(self.log_label)
        self.add_widget(self.log_scroll)
        self.switch_tab('econ')
        Clock.schedule_once((lambda dt: self.start_live_scan()), 0.15)
        Clock.schedule_once((lambda dt: maybe_show_first_run_help()), 0.45)

    def switch_tab(self, key):
        for k, b in self.tab_btns.items():
            b.state = 'down' if k == key else 'normal'
            b.background_color = (0.85, 0.4, 0.1, 1) if k == key else (0.14, 0.18, 0.24, 1)
        self.tab_area.clear_widgets()
        self.tab_area.add_widget(self.tab_views[key])
        if key == 'vendos':
            self._refresh_vendos()
            return
        if key == 'inv':
            self._refresh_inv()
            return
        if key == 'flags':
            self._refresh_flags()

    def _on_xp_text(self, _, txt):
        try:
            xp = int(txt or 0)
            from h3vr2save.levels import level_for_xp
            lv = level_for_xp(xp) if 0 <= xp < XP_LIMIT else 'OVERFLOW'
            self.lvl_lbl.text = f'Level: {lv}'
        except Exception:
            self.lvl_lbl.text = 'Level: --'

    def _set_level(self, lv):
        xp = xp_for_level(lv)
        self.inputs['XP'].text = str(xp)
        self.log(f'Set Level {lv} -> XP={xp}')

    def _unlock_all_vendos(self, *_):
        if not self.profile or not self.cat:
            self.log('Load a profile & catalog first.')
            return
        ids = [i.id for i in self.cat.items]
        set_unlocks(self.profile, ids)
        self.log(f'Unlocked all {len(ids)} VendOS items! Tap SAVE TO DEVICE.')
        self._refresh_vendos()

    def _toggle_vendos_item(self, item_id):
        if not self.profile:
            return
        cur = set(get_unlocks(self.profile))
        if item_id in cur:
            cur.remove(item_id)
        else:
            cur.add(item_id)
        set_unlocks(self.profile, sorted(cur))
        self._refresh_vendos()

    def _refresh_vendos(self):
        self.v_list.clear_widgets()
        if not self.profile or not self.cat:
            self.v_list.add_widget(Label(text='Load a profile to edit VendOS unlocks.', size_hint_y=None, height=30))
            return
        unlocked = set(get_unlocks(self.profile))
        q = self.v_search.text.strip()
        items = self.cat.search(q) if q else list(self.cat.items)
        self.v_list.add_widget(Label(text=f'CHIPR / VENDOS DATABASE: {len(unlocked)} / {len(self.cat.items)} UNLOCKED (Showing {min(len(items), 120)} matches)', size_hint_y=None, height=24, bold=True, font_size='10sp', color=(0.4, 0.9, 0.6, 1)))
        for it in items[:120]:
            has = it.id in unlocked
            tag = ' [HIDDEN]' if it.hidden else ''
            b = Button(text=f'[{'UNLOCKED' if has else 'LOCKED'}] {it.name} ({it.kind}){tag}', size_hint_y=None, height=32, background_normal='', background_color=(0.15, 0.52, 0.35, 1) if has else (0.18, 0.22, 0.28, 1), font_size='10sp')
            b.bind(on_press=(lambda _, iid=it.id: self._toggle_vendos_item(iid)))
            self.v_list.add_widget(b)

    def _add_inv_item(self, item):
        if not self.profile:
            return
        try:
            pg, spot = add_item(self.profile, item)
            self.log(f'Added {item.name} to Inventory page {pg + 1} at {spot}! Tap SAVE TO DEVICE.')
            self._refresh_inv()
        except Exception as e:
            self.log(f'Inventory add error: {e}')
            return

    def _refresh_inv(self):
        self.i_list.clear_widgets()
        if not self.profile or not self.cat:
            self.i_list.add_widget(Label(text='Load a profile to view/add inventory.', size_hint_y=None, height=30))
            return
        stored = list_inventory(self.profile, self.cat)
        self.i_list.add_widget(Label(text=f'STORED ITEMS IN PROFILE: {len(stored)} (Tap an item below to spawn into grid)', size_hint_y=None, height=24, bold=True, font_size='10sp', color=(1, 0.75, 0.3, 1)))
        q = self.i_search.text.strip()
        pool = [i for i in (self.cat.search(q) if q else self.cat.items) if can_add(i)]
        for it in pool[:40]:
            b = Button(text=f'+ SPAWN: {it.name} ({it.footprint[0]}x{it.footprint[1]})', size_hint_y=None, height=32, background_normal='', background_color=(0.16, 0.42, 0.68, 1), font_size='10sp')
            b.bind(on_press=(lambda _, item=it: self._add_inv_item(item)))
            self.i_list.add_widget(b)

    def _toggle_flag(self, key, cur_val):
        if not self.profile:
            return
        nv = 0 if cur_val else 1
        set_flag(self.profile, key, nv)
        self.log(f'Flag {key} -> {nv}')
        self._refresh_flags()

    def _restore_backup(self, b):
        if not self.current_folder:
            self.log('Select a Profile slot first before restoring.')
            return
        try:
            profile_number = int(self.selected_slot.removeprefix('Profile'))
            store = BackupStore(BACKUP_ROOT)
            result = restore_backup(b, self.current_folder.parent, profile_number, store)
            if not result.ok:
                self.log(f'RESTORE MISMATCH: {result.mismatched}. The restored files did not verify; check the backup and profile before launching the game.')
                return
            synced = True
            if self.current_folder == SHIZUKU_CACHE / self.selected_slot:
                synced, message = push_via_shizuku(self.selected_slot)
                self.log(message)
            elif self.current_folder == SAF_CACHE_ROOT / self.selected_slot:
                synced, message = push_cache_slot_to_saf(self.selected_slot)
                self.log(message)
            if synced:
                self.log(f'RESTORED backup {b.path.name} TO QUEST; previous profile was backed up first.')
            else:
                self.log(f'BACKUP RESTORED TO LOCAL CACHE ONLY ({b.path.name}). Quest sync failed; do not launch H3VR2 until sync succeeds.')
            self.load_slot(self.selected_slot)
        except Exception as e:
            self.log(f'Restore error: {e}')
            return

    def _refresh_flags(self):
        self.f_list.clear_widgets()
        if self.profile and 'Flags' in self.profile.names():
            flags = get_flags(self.profile)
            labels = {f.key: f.label for f in (self.cat.flags if self.cat else [])}
            for k, v in list(flags.items())[:25]:
                b = Button(text=f'FLAG [{v}]: {labels.get(k, k)}', size_hint_y=None, height=30, background_normal='', background_color=(0.18, 0.45, 0.36, 1) if v else (0.18, 0.22, 0.28, 1), font_size='10sp')
                b.bind(on_press=(lambda _, fk=k, fv=v: self._toggle_flag(fk, fv)))
                self.f_list.add_widget(b)
        self.f_list.add_widget(Label(text='SAVED BACKUPS (Tap to restore):', size_hint_y=None, height=24, bold=True, font_size='10sp', color=(0.4, 0.85, 1, 1)))
        for b in reversed(BackupStore(BACKUP_ROOT).list()[-10:]):
            rb = Button(text=f'RESTORE: {b.path.name} (Profile{b.profile})', size_hint_y=None, height=30, background_normal='', background_color=(0.55, 0.25, 0.22, 1), font_size='10sp')
            rb.bind(on_press=(lambda _, bk=b: self._restore_backup(bk)))
            self.f_list.add_widget(rb)

    def log(self, msg):
        line = f'[{datetime.now().strftime('%H:%M:%S')}] {msg}'
        print(line, flush=True)
        self._log_lines = (self._log_lines + [line])[-80:]
        self.log_label.text = '\n'.join(self._log_lines)
        self.log_scroll.scroll_y = 0

    def start_live_scan(self):
        self._log_lines.clear()
        self.log(f'Booting H3VR2 Editor | Catalog: {f'{len(self.cat.items)} items ({self.cat.game_version})' if self.cat else 'NOT FOUND'}')
        Clock.schedule_once(self._scan, 0.12)

    def _scan(self, *_):
        if platform == 'android':
            try:
                from jnius import autoclass
                ok = bool(autoclass('android.os.Environment').isExternalStorageManager())
                self.log(f'All-Files Permission: {'GRANTED' if ok else 'NOT GRANTED'}')
            except Exception as e:
                self.log(f'Permission warning: {e}')
        saf_dir = None
        if get_saved_uri():
            saf_dir, saf_msg = pull_saf_to_cache()
            self.log(saf_msg)
        shiz_dir, shiz_msg = pull_via_shizuku()
        self.log(shiz_msg)
        roots = []
        if QUEST_SAVE_ROOT.is_dir():
            roots.append(QUEST_SAVE_ROOT)
        if shiz_dir is not None:
            roots.append(shiz_dir)
        if saf_dir is not None:
            roots.append(saf_dir)
        if FALLBACK_SAVE_ROOT.is_dir():
            roots.append(FALLBACK_SAVE_ROOT)
        self._save_roots = roots
        found = discover_profile_slots(roots)
        self.slot_list.clear_widgets()
        self.slot_buttons.clear()
        for slot in found:
            folder = self._find_profile_folder(slot)
            self.log(f'  + {slot} READY at {folder}')
            button = Button(
                text=f'LOAD {slot.upper()}',
                size_hint_y=None,
                height=38,
                background_normal='',
                background_color=(0.14, 0.62, 0.42, 1),
                bold=True,
                font_size='10sp',
            )
            button.bind(on_press=(lambda _, selected=slot: self.load_slot(selected)))
            self.slot_buttons[slot] = button
            self.slot_list.add_widget(button)
        if found:
            if self.selected_slot in found:
                self.load_slot(self.selected_slot)
            else:
                self.load_slot(found[0])
            self.status.text = f'{len(found)} save profile(s) found'
            return
        self.profile = None
        self.current_folder = None
        self.status.text = 'No saves found.\\nConnect Quest folder or grant storage, then rescan.'

    def _toggle_unlimited(self, inst):
        on = inst.state == 'down'
        inst.text, inst.background_color = 'UNLIMITED: ON' if on else 'UNLIMITED: OFF', (0.85, 0.35, 0.08, 1) if on else (0.22, 0.25, 0.3, 1)

    def _set_field(self, fld, val, unlim):
        self.inputs[fld].text = val
        if unlim and self.unlimited_btn.state != 'down':
            self.unlimited_btn.state = 'down'
            self._toggle_unlimited(self.unlimited_btn)
        self.log(f'{'WARNING: ' if unlim else ''}Set {fld} -> {val}')

    def _apply_op_build(self, kit_key):
        if not self.profile or not self.cat:
            self.log('Load a profile first before generating an OP Build!')
            return
        added, skipped = apply_op_kit(self.profile, self.cat, kit_key, max_stats=True)
        for f in ('Money', 'Meat', 'Metal', 'Mustard'):
            self.inputs[f].text = SAFE_MAX_STAT
        self.inputs['XP'].text = SAFE_MAX_XP
        self.log(f'GENERATED {KITS[kit_key]['title']}: Spawned {added} items into Inventory + Max Stats/Unlocks! Tap SAVE TO DEVICE.')
        if skipped:
            self.log(f'  (Grid full / skipped {len(skipped)} items: {', '.join(skipped[:5])})')

    def _set_shop_prices(self, price: int=1):
        if not self.profile:
            self.log('Load a profile first before setting shop prices!')
            return
        n = set_all_shop_prices(self.profile, price)
        self.log(f'SHOP OVERRIDE: Set {n} store items to ${price}! Tap SAVE TO DEVICE.')

    def max_everything(self, *_):
        for f in ('Money', 'Meat', 'Metal', 'Mustard'):
            self.inputs[f].text = SAFE_MAX_STAT
        self.inputs['XP'].text = SAFE_MAX_XP
        if self.profile and self.cat:
            set_unlocks(self.profile, [i.id for i in self.cat.items])
        self.log('MAX SAFE ALL applied (2.14B Resources, Max XP & All VendOS Unlocks)!')

    def connect_shizuku(self, *_):
        msg = request_shizuku_permission()
        self.log(msg)
        if 'already granted' in msg:
            self.start_live_scan()

    def connect_quest_folder(self, *_):
        if platform != 'android':
            self.log('Quest folder picker is only available on Android.')
            return
        def _picked(_uri):
            Clock.schedule_once((lambda dt: self._finish_saf_connect()), 0)
        def _picker_error(message):
            Clock.schedule_once((lambda dt: self.log(f'Quest folder permission error: {message}')), 0)
        try:
            if not launch_quest_folder_picker(_picked, _picker_error):
                self.log('Could not open the Quest folder picker.')
        except Exception as err:
            self.log(f'Quest folder picker error: {err}')

    def _finish_saf_connect(self):
        cache, message = pull_saf_to_cache()
        self.log(message)
        if cache is not None:
            self.start_live_scan()

    def request_storage(self, *_):
        if platform == 'android':
            from jnius import autoclass
            if not autoclass('android.os.Environment').isExternalStorageManager():
                Intent, Settings, Uri, PA = autoclass('android.content.Intent'), autoclass('android.provider.Settings'), autoclass('android.net.Uri'), autoclass('org.kivy.android.PythonActivity')
                i = Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION)
                i.setData(Uri.parse('package:' + PA.mActivity.getPackageName()))
                PA.mActivity.startActivity(i)
                return
        FALLBACK_SAVE_ROOT.mkdir(parents=True, exist_ok=True)
        self.start_live_scan()

    def _find_profile_folder(self, slot):
        roots = self._save_roots or (
            QUEST_SAVE_ROOT, SHIZUKU_CACHE, SAF_CACHE_ROOT, FALLBACK_SAVE_ROOT
        )
        return find_profile_folder(slot, roots) or (QUEST_SAVE_ROOT / slot)

    def load_slot(self, slot):
        self.selected_slot, folder = slot, self._find_profile_folder(slot)
        try:
            p = Profile.load(folder)
            e, xp = get_economy(p), get_xp(p)
            for k, v in ('Money', e.money), ('Meat', e.meat), ('Metal', e.metal), ('Mustard', e.mustard), ('XP', xp):
                self.inputs[k].text = str(v)
            self.profile, self.current_folder = p, folder
            self.lvl_lbl.text = f'Level: {get_level(p) or 'OVERFLOW'}'
            self.log(f'Loaded {slot}: Money={e.money}, Meat={e.meat}, Metal={e.metal}, Mustard={e.mustard}, XP={xp}')
            self.status.text = f'Loaded {slot}'
        except Exception as err:
            self.log(f'Load error {slot}: {err}')
            return

    def save_profile(self, *_):
        if not self.profile or not self.current_folder:
            return None
        uncapped = self.unlimited_btn.state == 'down'
        try:
            pass
        except Exception as e:
            self.log(f'Save error: {e}')
            return
        try:
            m, mt, ml, ms, xp_val = [int(self.inputs[k].text or 0) for k in ('Money', 'Meat', 'Metal', 'Mustard', 'XP')]
            if any((v > INT_MAX for v in (m, mt, ml, ms))) or xp_val >= XP_LIMIT:
                self.log('WARNING: Value exceeds H3VR2 int32 cap!')
            set_economy(self.profile, Economy(money=m, meat=mt, metal=ml, mustard=ms), uncapped=uncapped)
            set_xp(self.profile, xp_val, uncapped=uncapped)
            BACKUP_ROOT.mkdir(parents=True, exist_ok=True)
            res = save_to_folder(self.current_folder, self.profile, BackupStore(BACKUP_ROOT))
            synced = True
            if res.ok and self.current_folder == SHIZUKU_CACHE / self.selected_slot:
                synced, sync_msg = push_via_shizuku(self.selected_slot)
                self.log(sync_msg)
            elif res.ok and self.current_folder == SAF_CACHE_ROOT / self.selected_slot:
                synced, sync_msg = push_cache_slot_to_saf(self.selected_slot)
                self.log(sync_msg)
            if not res.ok:
                self.log(f'LOCAL SAVE VERIFICATION FAILED: {res.mismatched}')
            elif synced:
                self.log(f'SAVED {self.selected_slot} TO QUEST; pre-edit backup: {res.backup.path.name if res.backup else "not needed"}')
            else:
                self.log('LOCAL EDIT AND BACKUP SUCCEEDED, BUT QUEST SYNC FAILED. Do not launch H3VR2 until you retry the sync.')
            return
        except Exception as e:
            self.log(f'Save error: {e}')
            return


class H3VR2EditorApp(App):
    title = 'H3VR2 Save Editor'

    def build(self):
        _startup_record('Kivy App.build entered')
        try:
            _load_editor_modules()
            editor = FacilityEditor()
            _startup_record('FacilityEditor constructed successfully')
            return editor
        except BaseException:
            # Keep the Android activity alive and show the real startup error.
            # A black splash followed by an immediate exit hides this information.
            import traceback
            import tempfile
            from kivy.uix.scrollview import ScrollView

            details = traceback.format_exc()
            saved_to = None
            for candidate in (
                Path('/sdcard/Download/H3VR2SaveEditor_Backups/startup_crash.log'),
                Path(tempfile.gettempdir()) / 'H3VR2SaveEditor_startup_crash.log',
            ):
                try:
                    candidate.parent.mkdir(parents=True, exist_ok=True)
                    candidate.write_text(details, encoding='utf-8')
                    saved_to = str(candidate)
                    break
                except Exception:
                    continue

            root = BoxLayout(orientation='vertical', padding=12, spacing=8)
            root.add_widget(Label(
                text='SAVE EDITOR STARTUP ERROR',
                size_hint_y=None,
                height=42,
                bold=True,
                color=(1, 0.35, 0.25, 1),
                font_size='18sp',
            ))
            root.add_widget(Label(
                text='The app stayed open so the error can be read. Send a screenshot of this screen.',
                size_hint_y=None,
                height=52,
                halign='left',
                valign='middle',
            ))
            scroll = ScrollView()
            error_label = Label(
                text=details + ('\\n\\nLog saved to: ' + saved_to if saved_to else ''),
                size_hint_y=None,
                halign='left',
                valign='top',
                font_size='11sp',
            )
            error_label.bind(
                width=lambda widget, width: setattr(widget, 'text_size', (width - 16, None)),
                texture_size=lambda widget, size: setattr(widget, 'height', size[1] + 20),
            )
            scroll.add_widget(error_label)
            root.add_widget(scroll)
            return root


if __name__ == '__main__':
    _startup_record('starting H3VR2EditorApp.run()')
    try:
        H3VR2EditorApp().run()
        _startup_record('Kivy event loop exited normally')
    except BaseException as startup_error:
        _startup_record('H3VR2EditorApp.run() raised an exception', startup_error)
        raise
