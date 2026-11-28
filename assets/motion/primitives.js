/* Reusable deterministic GSAP primitives. Pass a paused composition timeline. */
window.DuckyMotion = Object.freeze({
  reveal(tl, target, at, duration = 0.22) {
    return tl.fromTo(target, {y: 18, opacity: 0}, {y: 0, opacity: 1, duration, ease: 'power3.out'}, at);
  },
  settle(tl, target, at, duration = 0.24) {
    return tl.fromTo(target, {scale: 0.93, y: 12}, {scale: 1, y: 0, duration, ease: 'back.out(1.1)'}, at);
  },
  draw(tl, path, at, duration = 0.6) {
    const length = path.getTotalLength();
    return tl.fromTo(path, {strokeDasharray: length, strokeDashoffset: length}, {strokeDashoffset: 0, duration, ease: 'power2.inOut'}, at);
  },
  // Pure time-driven data: usable in a timeline update without wall-clock state.
  valueAt(time, start, duration, from, to) {
    const t = Math.max(0, Math.min(1, (time-start)/Math.max(0.001,duration)));
    return from + (to-from)*(1-Math.pow(1-t,3));
  }
});
