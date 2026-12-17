from pathlib import Path
p=Path(__file__).parent
(p/'kinoko-gps-preview-v593.html').write_text((p/'history-template.html').read_text().replace('__SCRIPT__',(p/'history.js').read_text()).replace('__DEMO_JSON__',(p/'synthetic-photos.json').read_text()),encoding='utf8')
