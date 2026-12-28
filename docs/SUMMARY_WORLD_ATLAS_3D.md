# Summary: `World Atlas 3D` Open Telemetry Workspace

- **Role:** Local-first, open-data 3D planetary telemetry viewer built inside HumanityAI Studio (`$0.00` proprietary map-tile lock-in).
- **Data Architecture:** Aggregates live public open-telemetry feeds into a local SQLite cache (`cache_world_atlas.sqlite`) with explicit provenance and offline replay support.
- **Active Open-Data Layers:**
  - **Live Aviation (ADS-B):** Real-time aircraft positions, altitude, heading, and callsign telemetry.
  - **Maritime & Ports (AIS):** Global vessel traffic and port corridor overlays.
  - **Orbital Satellites:** Real-time orbital tracks and elevation passes from public ephemerides.
  - **Earth & Geophysical Layers:** Vector landmass geometry (`world_land.json`) and open atmospheric/seismic telemetry feeds.
- **License & Philosophy:** Open-source tooling with zero hidden tracking, local caching, and verifiable data pipelines aligned with HumanityAI's public-goods mission.
