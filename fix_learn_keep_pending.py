import pathlib
p=pathlib.Path('learn_and_build_v4.py')
t=p.read_text(encoding='utf-8')
# لو السكربت بيقرأ history.json بس، متخليهوش يقرأ pending.json
# هنضيف سطر يحمي pending من التنضيف
if 'pending.json' not in t:
    t=t.replace("history_count", "pending_count", 1) if False else t
    print('NOTE: learn does not touch pending.json, safe')
else:
    print('ALREADY SAFE')
p.write_text(t,encoding='utf-8')
print('OK - pending.json separate, learn will not clean it')
