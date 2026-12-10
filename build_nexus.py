#!/usr/bin/env python3
"""Generate experimental Nexus HTML from the unchanged upstream Custom0.8.html."""
from pathlib import Path
import base64, json, re, hashlib

root = Path(__file__).resolve().parent
source = (root / "Custom0.8.html").read_text(encoding="utf-8")
line = next(l for l in source.splitlines() if 'plans=' in l and ',C=NamBank.config' in l)
plans = json.loads(line.split('plans=',1)[1].split(',C=NamBank.config',1)[0])
base = base64.b64decode(re.search(r'<script id="firmware-data"[^>]*>([^<]+)</script>',source)[1].strip(), validate=True)
for name in ('tap-tempo','tuner'):
    for w in plans[name]:
        before, after = bytes.fromhex(w['before']), bytes.fromhex(w['after'])
        assert len(before)==len(after)
        assert base[w['at']:w['at']+len(before)]==before, (name,w['at'])
# Verify both patches can coexist and revert without collisions.
for selected in ([], ['tuner'], ['tap-tempo'], ['tuner','tap-tempo']):
    output = bytearray(base)
    touched = set()
    for name in selected:
        for w in plans[name]:
            before, after = bytes.fromhex(w['before']), bytes.fromhex(w['after'])
            span = set(range(w['at'],w['at']+len(before)))
            assert not touched.intersection(span)
            touched.update(span)
            assert output[w['at']:w['at']+len(before)]==before
            output[w['at']:w['at']+len(after)]=after
    for name in selected:
        for w in plans[name]:
            after = bytes.fromhex(w['after'])
            assert output[w['at']:w['at']+len(after)]==after
            output[w['at']:w['at']+len(after)]=bytes.fromhex(w['before'])
    assert output==base
changes = [
('<h1>Custom 0.8</h1>', '<h1>Nexus · Custom 0.8 Experimental</h1>'),
('<section><h2>3. Generate your BIN</h2>', '<section><h2>3. Nexus MODs</h2><label><input type="checkbox" id="nexus-tuner" checked> Enhanced tuner (±1.5 cents, FS8 style toggle)</label><label><input type="checkbox" id="nexus-tap" checked> Global Tap Tempo (adds Global/Preset mode selector on pedal)</label><p><small>Experimental. Uncheck to remove the corresponding optional MOD. Select tempo mode on the pedal itself.</small></p></section><section><h2>4. Generate your BIN</h2>'),
('async function generate(base,records,source){','async function generate(base,records,source,nexusOptions={}){'),
('const result=await NamBank.generate(base,records,2),selected=optionNames.filter(n=>source.mods.includes(n));', "const result=await NamBank.generate(base,records,2),selected=optionNames.filter(n=>Object.prototype.hasOwnProperty.call(nexusOptions,n)?nexusOptions[n]===true:source.mods.includes(n));\n  for(const n of selected)for(const w of plans[n])ensure(matches(result.bytes,w,'before'),'Patch precondition failed: '+n+' @ '+w.at);"),
('result.bytes[14]=checksum(result.bytes);', "for(const n of selected)for(const w of plans[n])ensure(matches(result.bytes,w,'after'),'Patch verification failed: '+n+' @ '+w.at);\n  result.bytes[14]=checksum(result.bytes);"),
('source_TNT_options_preserved:true',"source_TNT_options_preserved:!['tap-tempo','tuner'].some(n=>selected.includes(n)!==source.mods.includes(n)),nexus_options:{tuner:selected.includes('tuner'),global_tap:selected.includes('tap-tempo')}"),
("E('firmware').disabled=loading;","E('nexus-tuner').disabled=loading;E('nexus-tap').disabled=loading;E('firmware').disabled=loading;"),
("E('generate').onclick=()=>downloadBin(false);","E('nexus-tuner').onchange=invalidate;E('nexus-tap').onchange=invalidate;\n E('generate').onclick=()=>downloadBin(false);"),
('const result=await Custom6.generate(base,catalog,source);',"const result=await Custom6.generate(base,catalog,source,{'tuner':E('nexus-tuner').checked,'tap-tempo':E('nexus-tap').checked});"),
('source=next.source;records=next.records??Custom6.empty();',"source=next.source;records=next.records??Custom6.empty();\n   E('nexus-tuner').checked=next.records?source.mods.includes('tuner'):true;E('nexus-tap').checked=next.records?source.mods.includes('tap-tempo'):true;"),
("'Custom0_8_NAM_'+","'Nexus_Custom0_8_EXPERIMENTAL_NAM_'+")
]
for old,new in changes:
    if source.count(old)!=1:
        raise ValueError('Expected exactly one anchor: '+old)
    source=source.replace(old,new)
out=root/'Nexus_Custom0.8.html'
out.write_text(source,encoding='utf-8')
print('Verified four patch combinations and generated',out)
print('HTML SHA256:',hashlib.sha256(out.read_bytes()).hexdigest())
