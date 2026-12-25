"""Compress the model and textures into the two data modules the page loads."""
import subprocess, base64, io, glob, os, json
from PIL import Image
G = os.environ.get('GLTFPACK', 'npx gltfpack')
subprocess.run(f'{G} -i /tmp/cache/scene.glb -o /tmp/cache/web.glb -cc -kn -km -kv -vp 15 -vtf -vn 9 -vc 8', shell=True, check=True)
b = open('/tmp/cache/web.glb', 'rb').read(); open('../site/js/data-scene.js', 'w').write('export default "' + base64.b64encode(b).decode() + '";\n')
out = {}
for f in sorted(glob.glob('/tmp/cache/tex/*.png')):
    n = os.path.basename(f)[:-4]; o = io.BytesIO(); i = Image.open(f).convert('RGB')
    if n in ('hair_c',): continue
    i.save(o, 'WEBP', quality=82 if n == 'sign_c' else 74, method=5); out[n] = 'data:image/webp;base64,' + base64.b64encode(o.getvalue()).decode()
open('../site/js/data-textures.js', 'w').write('export default ' + json.dumps(out) + ';\n')
print('model %.1f MB, textures %.1f MB' % (len(b) / 1e6, sum(map(len, out.values())) / 1e6))
