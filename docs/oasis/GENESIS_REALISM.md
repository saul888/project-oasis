# Genesis — photorealistic reference world
Goal: photographic realism, not a cartoon or low-poly game. Actual indistinguishability from reality is an aspiration, not a guarantee. Build one small, walkable courtyard first and test before expanding to a city.

## Rendering direction
- Keep Hyperfy/Three.js for multiplayer and browser compatibility during this experiment. Current engine already has ACES filmic tone mapping, shadow mapping, ambient occlusion, bloom and HDR loader. The preview branch adds direct rendering fallback when float color buffers are unavailable; verify across browsers.
- Use photogrammetry-inspired geometry, physically based glTF materials (base color, normal, roughness, metalness), real-world dimensions, HDR environment lighting, realistic sun shadows, restrained bloom and accurate color management.
- Source initial CC0 models/textures/HDRIs from Poly Haven (https://polyhaven.com/license); record source URL, license, file hash and dimensions for every imported asset. Use a separate asset store rather than bloating Git. No paid or restricted assets without approval.
- Begin with a landscaped urban courtyard: paved ground, stone facade, glass, trees, seating, realistic daylight. Design must be original, not copied from the movie. Use actual mesh collision, not just a panorama.
- Benchmark compressed GLB textures/geometry; confirm loader support before enabling KTX2 or Draco. Use smaller textures, LOD, instancing and culling for mobile. Keep cinematic quality optional.
- Later evaluate cloud GPU streaming and hybrid rendering only if measured WebGL quality/performance is insufficient. Streaming needs GPU cost, latency, bandwidth and region tests.

## Acceptance targets (provisional, not achieved)
| Mode | Goal |
|---|---|
| Cinematic desktop | >=30 FPS at 1080p on a documented reference device, realistic materials and shadows |
| Mobile | >=30 FPS where supported, touch controls, reduced shadows/texture quality and optional effects |
| Low bandwidth | Initial playable scene transfer <=15 MB; progressively load optional detail |
| Visual review | Compare reference photographs to screenshots under matching lighting; inspect geometry, texture seams, shadows, reflections, scale and temporal stability |
| Multiplayer | Two independent sessions observe avatar motion and world interactions |
| Persistence | Object and setting changes survive restart; restore tested before public beta |

## Preview verification
Run `bash scripts/oasis-preview-check.sh` while the private world is running. This checks health/status and anonymous upload rejection. Additionally run a clean build, visit the private preview with Chrome and Firefox, test mobile emulation and real mobile devices, verify admin login/authorized GLB upload and ordinary avatar movement. Test forged rank/entity packets and cross-user actions in controlled test sessions; inspect logs without exposing tokens. Builder-only uploads and cross-player actions are intentionally restricted during preview; visitor avatar upload and gameplay interactions may need dedicated authorization flows before release.

Do not expose this branch publicly before review. No world assets have been imported or visual benchmark completed yet. Persistence, rate limits, content validation, anti-abuse, dependency review, and licensing remain launch gates.
