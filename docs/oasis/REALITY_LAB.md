# OASIS Reality Lab

Goal: photographically reconstructed environments rendered on the visitor's own GPU, while the existing Hyperfy server continues to manage authoritative multiplayer state, characters and persistence.

## Separate proof of concept

- Run `bash scripts/oasis-start-reality-lab.sh` from the repository after stopping any process using port 3000. Keep the forwarded Codespaces port private.
- The launcher downloads the attributed Apartment SOG asset by Stephane Agullo (CC BY 4.0), verifies its size/container/hash, and uses a pinned PlayCanvas package in an isolated temporary directory.
- WebGPU is preferred; WebGL2 is the fallback. The interface reports the actual backend and measured frame rate. Use `?backend=webgl` for comparison.
- WASD or standard gamepad: move; drag or right stick: look; Q/E: vertical movement. This is a bounded development experiment, not the existing multiplayer world.
- All downloaded artifacts live in ignored `world-reality-lab/`. No Genesis database, server configuration or dependency lockfile is changed.

## Gates before integrating into OASIS

1. Verify actual nonblank browser screenshots from at least two distinct camera poses and inspect them for reconstruction artifacts. Benchmark real hardware at 1080p; software CI FPS is not a real GPU benchmark.
2. Measure and calibrate real-world coordinates, gravity and spawn position. Build a coarse walkable collision mesh with blocked boundaries; do not treat a splat cloud as a physics collider.
3. Select a shared scene descriptor with source/license, content hash, coordinate transform, collision mesh, navigation data, LOD and asset budget. Keep the server authoritative; never allow a client to change a world asset by submitting an arbitrary external URL.
4. Verify avatar rendering, correct splat/mesh depth occlusion, lighting of moving entities, shadows, keyboard/gamepad input, and two simultaneous authenticated sessions.
5. Use progressive streaming for large scans, measure memory/network and provide an accessible fallback. No paid GPU service without explicit authorization.
6. Only promote a captured scene after inspection, performance and security gates pass. Photograph-like appearance is a target, not a claim of perfect realism.

References: https://developer.playcanvas.com/user-manual/gaussian-splatting/ ; https://developer.playcanvas.com/user-manual/engine/standalone/ ; https://sparkjs.dev/radix/examples/sogs/catalog.ts.html ; https://threejs.org/manual/pages/webgpurenderer
