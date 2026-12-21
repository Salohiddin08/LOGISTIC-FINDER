"""Synchronize source CSS/JS into the existing monolithic HTML for the onefile EXE."""
from pathlib import Path
base=Path(__file__).resolve().parent/'app';p=base/'ui.html';h=p.read_text(encoding='utf-8')
i=h.index('/* subscription style:');j=h.index('</style>',i)
h=h[:i]+'/* subscription style: generated from subscriptions.css */\n'+(base/'subscriptions.css').read_text(encoding='utf-8')+h[j:]
i=h.index('</script><script>\n/* Subscription UI:')
h=h[:i]+'</script><script>\n'+(base/'subscriptions.js').read_text(encoding='utf-8')+'\n</script></body></html>'
p.write_text(h,encoding='utf-8')
