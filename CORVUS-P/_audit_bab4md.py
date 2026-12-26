import re
txt=open('docs/BAB_IV_HASIL_DAN_PEMBAHASAN.md',encoding='utf-8').read()
i=txt.find('Konsensus')
print(txt[i-300:i+2500] if i>=0 else 'no Konsensus')
for m in re.finditer(r'Tabel 4\.1[0-9][^\n]*',txt):
    print('CAP:',m.group(0)[:120])
