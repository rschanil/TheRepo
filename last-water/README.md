# Last Water: the well (sample scene)

One playable 3D scene. `site/` is the finished page (serve it with any static server); `art/` builds the model.

- `art/build.sh` sculpts the people and machines, builds the diorama, bakes soft shadow into it and writes `site/js/data-*.js`.
- `site/js/story.js` holds the words, `main.js` the staging, camera and touch, `people.js` the poses, `stage.js` the set and light, `post.js` the lens, `audio.js` the sound.

`data-scene.js` and `data-textures.js` are generated. `art/mesh_lib.py` comes from the living-diorama toolkit.
