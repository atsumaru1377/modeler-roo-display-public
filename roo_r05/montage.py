from PIL import Image,ImageDraw
from pathlib import Path
def grid(names,tag,w,col,paths):
 out=Image.new('RGB',(w*col,((len(names)+col-1)//col)*(w+16)),"white")
 for i,name in enumerate(names):
  a=Image.open(paths(name)).convert('RGB')
  a.thumbnail((w,w))
  x=i%col*w;y=i//col*(w+16)
  out.paste(a,(x,y));ImageDraw.Draw(out).text((x,y+w),str(name),fill='black')
 out.save(tag+'.jpg',quality=91)
v=['iso','top','front','side']
names=list(__import__('json').loads(Path('checks_r05.json').read_text())['parts'])
for i in [0,1]:
 grid([(p,t) for p in names[12*i:12*i+12] for t in v],'qa'+str(i),167,8,lambda n:next((Path('views')/n[0]).glob('*_'+n[1]+'.png')))
if Path('trial45/views/lid').exists():grid([(z,p,t) for z in [25,45] for p in ['core','hub','fixed','mast','lid'] for t in v],'variant',141,8,lambda n:next((Path('trial'+str(n[0]))/'views'/n[1]).glob('*_'+n[2]+'.png')))
grid(sorted(Path('.').glob('*_r05.png')),'review',265,5,lambda n:n)
