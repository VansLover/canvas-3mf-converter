"""Watches the parts of ElegooSlicer/OrcaSlicer that decide whether a 3MF opens without dialogs
(file type and version detection, project preset loading). The converter relies on this logic,
so any change in a new slicer release has to be looked at.

  python tests/slicer_watch.py check  elegoo PATH/ElegooSlicer   -> exit 1 and a diff if the logic changed
  python tests/slicer_watch.py update elegoo PATH/ElegooSlicer   -> store the current state as the new baseline
"""
import difflib, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ['src/libslic3r/Format/bbs_3mf.cpp', 'src/libslic3r/Model.cpp', 'src/slic3r/GUI/Plater.cpp',
         'src/libslic3r/PresetBundle.cpp', 'src/libslic3r/Preset.cpp']
TOKENS = re.compile(r'En3mfType|file_version|ElegooSlicer-|"OrcaSlicer|BambuStudio-|is_bbl_3mf|different_settings_to_system|'
                    r'inherits_group|load_external_preset|update_non_diff_values_to_base_config|SLIC3R_APP_KEY|BBL_APPLICATION_TAG|'
                    r'old_version|dlg_restore|ConfigSubstitution|ForwardCompatibilitySubstitutionRule')

def fingerprint(src):
    out = []
    for f in FILES:
        p = os.path.join(src, f)
        if not os.path.exists(p): out.append(f'{f}: <missing>'); continue
        for line in open(p, encoding='utf-8', errors='replace'):
            if TOKENS.search(line) and not line.strip().startswith('//'):
                out.append(f'{f}: ' + ' '.join(line.split()))
    return out

if __name__ == '__main__':
    mode, name, src = sys.argv[1:4]
    base = os.path.join(HERE, 'loader_baseline', name + '.txt')
    cur = fingerprint(src)
    if mode == 'update':
        open(base, 'w', encoding='utf-8').write('\n'.join(cur) + '\n'); print(f'{name}: {len(cur)} lines stored'); sys.exit(0)
    old = open(base, encoding='utf-8').read().splitlines()
    if old == cur:
        print(f'{name}: loader logic unchanged ({len(cur)} lines)'); sys.exit(0)
    print(f'{name}: loader logic CHANGED – check whether converted files still open without dialogs')
    print('\n'.join(difflib.unified_diff(old, cur, 'baseline', 'new release', lineterm='', n=0)))
    sys.exit(1)
