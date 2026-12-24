// first pictures of Kenny and his street
import { T, sc, cam, gl, W, H } from "./core.js";
import { render } from "./post.js";
import * as w from "./world.js";
import { person, CAST, act, glowArm } from "./folk.js";
const P = Object.fromEntries(Object.entries(CAST).map(([k, o]) => [k, person(sc, o)]));
const red = w.car(0xb8161e, { tree: 1 }), blue = w.car(0x23508a);
window.draw = () => { const s = window.SHOW, t = s.t || 1; for (const k in P) P[k].r.visible = false; for (const [k, x, y, z, r, o, rx = 0, rz = 0] of s.who) { const q = P[k]; q.r.visible = true; q.r.position.set(x, y, z); q.r.rotation.set(rx, r, rz); act(q, t, o); }
  red.visible = !!s.red; if (s.red) { red.position.set(...s.red.slice(0, 3)); red.rotation.set(...s.red.slice(3)); } blue.visible = !!s.blue; if (s.blue) { blue.position.set(...s.blue.slice(0, 3)); blue.rotation.set(...s.blue.slice(3)); }
  cam.near = 0.1; cam.far = 260; cam.fov = s.fov; cam.position.set(...s.from); cam.lookAt(...s.look); cam.updateProjectionMatrix(); w.light(s.at?.[0] || 0, s.at?.[1] ?? -3, s.at?.[2] || 13); w.live(t, s.from[0], s.from[2] - 6); render(); return gl.domElement.toDataURL("image/jpeg", 0.95); };
window.ready = 1;
