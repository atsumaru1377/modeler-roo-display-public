from PIL import Image
from pathlib import Path
import os,io,base64
p=Path(os.environ['ORCA_CHAT_SCRATCH_DIR'])/'roo-lock-206-r05-21be.html'
html="""<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>
*{box-sizing:border-box}body{margin:0;padding:5px;background:var(--background,#fff);color:var(--foreground,#222);font:14px/1.5 var(--font-sans,system-ui),sans-serif}
nav{display:flex;gap:5px;flex-wrap:wrap;margin-bottom:10px}button{border:1px solid var(--border,#ccc);border-radius:8px;padding:6px 10px;font:inherit;color:var(--card-foreground,#222);background:var(--card,#fff);cursor:pointer}button:hover{background:var(--accent,#eee);color:var(--accent-foreground,#111)}button[aria-pressed=true]{color:var(--primary-foreground,white);background:var(--primary,#203f39);border-color:transparent}
figure{margin:0}img{display:block;width:100%;max-width:620px;aspect-ratio:1.1;object-fit:contain;margin:auto;border-radius:10px}figcaption{font-size:13px;color:var(--muted-foreground,#536461);text-align:center;padding:6px}
</style><nav>"""
items=[('exploded','分解図','橙の回転台と黄色のリングで、白い座面6枚を挟みます。緑の軸は固定です。'),('ring','押さえリング','直径80 mmのねじにリングを約2回転。締めたリングは棚と一緒に回ります。'),('slideout','脚を差す','茶色の脚の突起を、鍵穴の広い方に通します。'),('set','外へ引く','脚を外へ16 mm引き、板と脚を密着させると小さな突起が穴に入ります。'),('thread','支柱','上の段は直径36 mmのねじで継ぎ足します。説明のため棚を外した状態です。'),('hex','2段','標準は7種類・計26点。上下を別々に手で回せます。'),('third','3段','上のキャップを外して、支柱ともう1段を追加した例です。'),('test','試し刷り','左が支柱用のT36、右がリング用のT80。原寸のねじを短くした試験片です。')]
for i,(_,title,_) in enumerate(items):
 html+=f'<button aria-pressed="{str(i==0).lower()}" onclick="show({i})">{title}</button>'
html+='</nav>'
for i,(name,_,cap) in enumerate(items):
 im=Image.open(name+'_r05.png').convert('RGB');im.thumbnail((880,820));buf=io.BytesIO();im.save(buf,'JPEG',quality=87,optimize=True)
 html+='<figure'+(' hidden' if i else '')+'><img alt="'+cap+'" src="data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()+'"><figcaption>'+cap+'</figcaption></figure>'
html+="""<script>function show(n){document.querySelectorAll('figure').forEach((f,i)=>f.hidden=i!==n);document.querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',n===i))}</script></html>"""
p.write_text(html)
print(p,p.stat().st_size)
assert p.stat().st_size<512000