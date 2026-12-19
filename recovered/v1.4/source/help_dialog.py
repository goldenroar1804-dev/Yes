from pathlib import Path
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.popup import Popup
FLAG_FILE = Path('/sdcard/Download/H3VR2SaveEditor_Backups/.seen_help')
HELP_TEXT = "[b][color=ff851f]1. CLOSE H3VR2 FIRST[/color][/b]\nAlways quit H3VR2 completely before saving, or the running game will overwrite your edits.\n\n[b][color=ff851f]2. SHIZUKU / BYTEZUKU (or GRANT STORAGE) ACCESS[/color][/b]\nTap SHIZUKU / BYTEZUKU (or GRANT STORAGE) and allow All Files Access. If Quest OS blocks /Android/data/, copy Profile0 or Profile1 into Download/H3VR2_Saves/, edit it, and copy it back.\n\n[b][color=ff851f]3. USE 'MAX SAFE' FOR GAMEPLAY[/color][/b]\nH3VR2 uses Unity 32-bit integers: max safe resources = 2,147,483,647 and max safe XP = 536,870,911. Values higher than this (HUGE 10^38) may wrap negative or fail to load.\n\n[b][color=ff851f]4. AUTOMATIC BACKUPS[/color][/b]\nEvery save creates a backup in Download/H3VR2SaveEditor_Backups/. You can restore any backup anytime in the FLAGS & BACKUPS tab.\n\n[b][color=ff851f]5. ONE-TAP OP BUILDS[/color][/b]\nOpen the OP BUILDS tab to generate the Explosive Kit, Heavy Kit, or Cursed Kit directly into your storage grid, then tap SAVE TO DEVICE."

def open_help_popup(mark_seen: bool=True):
    if mark_seen:
        try:
            FLAG_FILE.parent.mkdir(parents=True, exist_ok=True)
            FLAG_FILE.write_text('1', encoding='utf-8')
        except Exception:
            pass
    box = BoxLayout(orientation='vertical', padding=12, spacing=10)
    sc = ScrollView()
    lbl = Label(text=HELP_TEXT, markup=True, font_size='12sp', halign='left', valign='top', size_hint_y=None)
    lbl.bind(width=(lambda i, w: setattr(i, 'text_size', (w - 16, None))), texture_size=(lambda i, ts: setattr(i, 'height', ts[1] + 12)))
    sc.add_widget(lbl)
    box.add_widget(sc)
    btn = Button(text='GOT IT - START EDITING', size_hint_y=None, height=44, background_normal='', background_color=(0.14, 0.58, 0.34, 1), bold=True)
    pop = Popup(title='H3VR2 SAVE EDITOR // QUICK GUIDE', content=box, size_hint=(0.86, 0.84), auto_dismiss=True)
    btn.bind(on_press=pop.dismiss)
    box.add_widget(btn)
    pop.open()

def maybe_show_first_run_help():
    if not FLAG_FILE.exists():
        open_help_popup(mark_seen=True)

