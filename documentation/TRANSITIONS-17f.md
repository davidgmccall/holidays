# Phase 17f: Seasonal decorative transitions

Starburst, Fireworks, Confetti and Snowflake Sparkle extend the Seasonal IN/OUT menus. Each uses deterministic, bounded Pillow drawing over a crossfade; no new dependencies, assets or retained animation frames. Decorations fade to zero at the endpoints. The existing transition timing, reverse playback, background and neighbor-image semantics remain unchanged.

All prior demo entries are preserved. `config/decorative_transitions_demo.hol` demonstrates both blank-background and neighbor-image transitions. Both comprehensive demo playlists include the new effects.

Verify the renderer, registry, JSON round trips, menu callbacks and full local regression suite before committing. Check visual playback on the desktop and Pi separately.
