"""Copy the shared helper and reference files into every skill, then zip each skill into dist/.
Usage: python3 -I tools/sync.py"""
import pathlib, shutil, zipfile
root = pathlib.Path(__file__).resolve().parent.parent
NEEDS = {  # skill -> reference files it uses
    'tmf-filing-coder': ['tmf_reference_model_v3.3.1.csv', 'record_finder.csv'],
    'tmf-acronym-explainer': ['acronyms.csv', 'tmf_reference_model_v3.3.1.csv'],
    'tmf-index-mapper': ['tmf_reference_model_v3.3.1.csv', 'record_finder.csv'],
    'tmf-qc-checker': ['tmf_reference_model_v3.3.1.csv', 'record_finder.csv'],
    'tmf-inspection-readiness': ['tmf_reference_model_v3.3.1.csv'],
    'ich-e6r3-wording': [],
}
dist = root / 'dist'; dist.mkdir(exist_ok=True)
for skill, refs in NEEDS.items():
    d = root / 'skills' / skill
    if not d.exists():
        print('skip (not built yet):', skill); continue
    (d / 'references').mkdir(exist_ok=True)
    for r in refs:
        shutil.copy(root / 'tools' / 'data' / r, d / 'references' / r)
    if refs:
        (d / 'scripts').mkdir(exist_ok=True)
        shutil.copy(root / 'tools' / 'common' / 'tmf_lookup.py', d / 'scripts' / 'tmf_lookup.py')
    z = dist / f'{skill}.zip'
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(d.rglob('*')):
            if f.is_file() and '__pycache__' not in f.parts:
                zf.write(f, f'{skill}/{f.relative_to(d).as_posix()}')
    print(f'{skill}: {z.stat().st_size // 1024} KB')
