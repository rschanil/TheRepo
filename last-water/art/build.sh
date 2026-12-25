#!/bin/sh
# Rebuild every asset. Needs: pip install bpy scikit-image scipy shapely embreex fast-simplification pillow; npm i gltfpack
cd "$(dirname "$0")" && mkdir -p /tmp/cache && export OMP_NUM_THREADS=1
for p in hob bex pim keeper; do python3 people.py $p & done; wait
for p in shepherd claw car crow; do python3 machines.py $p & done; python3 textures.py; wait
python3 world.py /tmp/cache/last-water.blend > /tmp/w.log 2>&1 || tail /tmp/w.log; python3 pack.py
