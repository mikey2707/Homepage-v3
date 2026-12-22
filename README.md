# Mikey's Pizzeria & Homelab 84 — Interactive 3D Portfolio & Telemetry Portal

An interactive 3D Neapolitan pizzeria portfolio (`/`), physics-based tearable parchment login (`/login`), and read-only dual-server homelab telemetry portal (`/dashboard`) built with **Blender 4.3**, **Astro 4 SSR (`@astrojs/node`)**, **Three.js**, **GSAP**, and **TailwindCSS**.

---

## 🤖 Hermes Agent — Release Reason & Deployment Instructions

### What Changed in This Update (Blender 3D Pizzeria Overhaul)
The entire 3D pizzeria was rebuilt from scratch in **Blender 4.3** (replacing the old procedural Three.js primitive shapes) to achieve realistic silhouettes, beveled cabinetry, lathed hardware, organic sculpted props, and physically based materials while keeping web performance lean:

- **Rebuilt the Entire Pizzeria in Blender 4.3 (`blender/pizzeria.blend` → `public/models/pizzeria.glb`)**:
  - Exported as a compact `4.4 MB` glTF 2.0 binary (`588` meshes) with embedded WebP textures for fast browser loading.
  - **Wood-Fired Brick Oven**: Cylindrical masonry pedestal with a real recessed arched firewood niche (*legnaia*), gapless tapered wedge stone voussoirs and keystones, 14 organic oak logs, lathed bullnose granite hearth, Biscotto landing shelf on corbels, seamless igloo mosaic dome with an unobstructed arched throat, charred burning logs & glowing ember mound, aluminum peel with sculpted pepperoni pizza, spun-copper flue hood, chimney with spoked red damper wheel, wrought-iron tool stand, brass turning peel, and ribbed galvanized ash bucket (repositioned cleanly to the right of the oven with zero clipping).
  - **Ornate Chalkboard Menu**: Mitered dark-walnut & gold-fillet frame, interlocking 3D brass hanging chains up to the rafters, molded chalk tray with wood/felt eraser and chalk sticks, and a curved gooseneck gallery lamp.
  - **Walk-In Stainless Fridge**: Swivel casters with rubber treads, beveled brushed-stainless carcass with chrome bumper rails, recessed louvered condenser shroud, digital LED controller bezel, insulated door with rubber gasket, chrome strap hinges, swept tubular handle, restored ruled Homelab Ops checklist paper (fixed backface normal orientation so it renders cleanly), sculpted 3D pizza-slice magnet, domed button magnets, and pinned Polaroid.
  - **Marble Counter & POS Register**: Raised-panel walnut base with brass foot rail, kitchen-side stainless prep drawers/doors, bullnose Carrara marble top, curved-front glass display case with turned stainless risers and sculpted Pepperoni & Margherita pizzas, beveled steel cash drawer with brass lock, cast-aluminum swivel pedestal, dual chamfered touchscreens, rounded thermal printer with curled receipt tape, angled NFC tap-to-pay puck, lathed Mason tip jar with folded bills, 4 folded pizza boxes, fluted glass Parmesan & red pepper shakers, and a vintage olive oil tin.
  - **Fully Enclosed Interior**: Replaced the storefront glass with a solid rustic brick wall, raised-panel dark-walnut double entrance doors (with brass handles & kickplates), and an ornate framed **"MIKEY'S PIZZERIA"** wooden signboard above the doors to keep RAM usage and rendering focused purely inside the room.
  - **Architectural & Ambient Details**: Corner brick pilasters, crown molding, stepped baseboards, flush raised-panel right-wall wainscoting, coffered ceiling rafters with iron tie-plates, ornate gallery frames with curved brass status sconces, catenary Italian pennant bunting, sculpted garlic braid & red chili ristra, pitched-blade vintage ceiling fan, spun-metal pendant lamps with Edison bulbs, 3D-tubed **"HOT SLICES"** neon sign, and the framed 1924 **Sourdough Codex**.
- **Realistic Procedural PBR Textures & Shading**:
  - Added 16 procedural PBR texture sets (albedo, roughness, and tangent-space normal maps) generated via `blender/textures.py` using `numpy` and Pillow, paired with Blender Principled BSDF materials (`blender/materials.py`).
  - Added `PMREMGenerator` + `RoomEnvironment` PBR reflections in Three.js (`src/lib/pizza/scene.ts`) so chrome, brass, copper, stainless steel, and marble reflect light naturally.
- **Dimmer, Cozy Eye-Friendly Lighting**:
  - Lowered `toneMappingExposure` (`0.96` → `0.70`, Dark Mode `0.55`), `environmentIntensity` (`0.58` → `0.30`), and interior light/emissive intensities for a comfortable warm evening atmosphere without glare.
- **All Live Three.js Features Preserved**:
  - `src/lib/pizza/world.ts` loads `/models/pizzeria.glb` via `GLTFLoader` and binds all 24 named Blender nodes to their live dynamic `CanvasTexture`s (multi-page chalkboard, live TrueNAS fridge temperature LED, Homelab Ops checklist, POS screen & receipt, pizza box tops, right-wall quick-link posters, neon sign, signboard, and pulsing Sourdough Codex), live online/offline sconce indicators, animated GLSL oven fire, spinning ceiling fan, and clickable station hitboxes.

### Previous Platform Features
1. **3D Interactive Pizzeria (`/`)**:
   - Contextual single bottom HUD bar with station camera flight locking (`GSAP`) and keyboard/arrow page navigation.
2. **Tearable Cloth Login (`/login`)**:
   - Interactive Verlet physics parchment/order-ticket login screen (`TearableClothLogin.astro`) that tears open to reveal the authentication portal.
3. **Read-Only Dual-Server Homelab Dashboard (`/dashboard`)**:
   - Explicitly separates **Server 01 (`truenas` — TrueNAS SCALE, AMD Threadripper 3970X 32c/64t, 251.6 GiB RAM, 55.4 TiB ZFS across 3 pools)** and **Server 02 (`pve01` — Proxmox VE 9.0.5, Intel 2.80 GHz KVM Hypervisor, 64 GiB DDR4, 6 VMs/LXCs including `docker1`)**.
   - Live read-only telemetry for ZFS storage pools (`Vault`, `Library`, `SSD-Locker`), Jellyfin streams, qBittorrent + Gluetun WireGuard VPN bandwidth, Arr automation stack (`Sonarr`, `Radarr`, `Jellyseerr`, `Prowlarr`, `Tdarr`), Proxmox guests, AdGuard DNS, and **Wazuh SIEM / CrowdSec IPS / Nginx Proxy Manager Top Requesting External IPs**.
4. **Security & Performance Hardening**:
   - Zero private LAN IPs (`10.0.0.x`) exposed in client HTML, textures, or JSON responses.
   - Constant-time SHA-256 credential verification, bounded rate limiting, URL-normalized middleware protection on `/dashboard` and `/api/*`, and `escapeHtml()` sanitization.
   - Parallelized telemetry polling (`Promise.all`) with server-side caching and background-tab pause.

### How Hermes Should Deploy (`docker1`)
1. Pull the latest `main` branch in the repository directory on `docker1`:
   ```bash
   git pull origin main
   ```
2. Rebuild and restart the `mikey-homepage` container on port `4321`:
   ```bash
   docker compose up -d --build
   ```
3. Verify container health:
   ```bash
   docker ps --filter "name=mikey-homepage"
   curl -I http://localhost:4321/
   ```

---

## 🎨 Blender 3D Pipeline

The 3D pizzeria is authored programmatically in **Blender 4.3** so geometry, bevels, textures, and shading stay reproducible and version-controlled:

- **`blender/textures.py`**: Generates 16 tileable procedural PBR texture sets (BaseColor, Roughness, Normal) with `numpy` + Pillow. (Generated PNGs under `blender/textures/` are gitignored and packed inside `pizzeria.blend` and `pizzeria.glb`.)
- **`blender/materials.py`**: Builds glTF-2.0-compatible Principled BSDF materials from the procedural texture sets.
- **`blender/geom_helpers.py`**: Reusable `bmesh` builders for beveled boxes, lathed profiles, tubes, mitered ornate frames, UV-mapped planes, and sculpted organic props (Neapolitan pizzas, garlic bulbs, chilis, oak logs).
- **`blender/stations_room.py` & `blender/stations_hero.py`**: Construct the enclosed room, entrance doors/signboard, gallery frames, lighting fixtures, and all 4 interactive stations.
- **`blender/build_pizzeria.py`**: Orchestrates the build, packs textures into `blender/pizzeria.blend`, exports `public/models/pizzeria.glb` (WebP-embedded), and can optionally render Cycles verification views.

To rebuild and re-export the 3D scene after editing any Blender script:

```bash
blender --background --python blender/build_pizzeria.py
```

---

## 🏗️ Architecture & Project Structure

```text
Home-page/
├── blender/                           # Blender 4.3 scene generator scripts & packed .blend file
│   ├── build_pizzeria.py              # Main orchestrator, .blend packer, GLB exporter & Cycles previewer
│   ├── geom_helpers.py                # Reusable bmesh shape & organic prop builders
│   ├── materials.py                   # Principled BSDF PBR material library
│   ├── stations_hero.py               # Oven, chalkboard menu, walk-in fridge & counter/POS station
│   ├── stations_room.py               # Enclosed brick room, walnut doors, signboard, rafters & decor
│   ├── textures.py                    # Procedural PBR texture generator (albedo/roughness/normal)
│   └── pizzeria.blend                 # Editable native Blender scene with packed textures
├── data/
│   └── resume.json                    # Portfolio, experience, projects & skills data
├── public/
│   └── models/
│       └── pizzeria.glb               # Exported Blender pizzeria GLB (4.4 MB, WebP-embedded)
├── src/
│   ├── components/
│   │   ├── pizza/
│   │   │   ├── PizzaShopScene.astro   # Three.js canvas mount & render loop
│   │   │   ├── PizzaHUD.astro         # Preloader, lighting/audio toggles & contextual station HUD
│   │   │   └── PizzaModals.astro      # Station modals (Projects, Fridge Telemetry, Cashier Contact)
│   │   └── TearableClothLogin.astro   # Verlet physics tearable parchment login
│   ├── layouts/
│   │   └── Layout.astro               # Base HTML shell & metadata
│   ├── lib/
│   │   ├── auth.ts                    # Session token signing, constant-time auth & rate limiting
│   │   ├── data.ts                    # Resume & portfolio data loader
│   │   └── pizza/
│   │       ├── scene.ts               # Core Three.js scene, PMREM reflections, lighting modes & loop
│   │       ├── camera.ts              # GSAP station flight transitions & OrbitControls locking
│   │       ├── world.ts               # Loads /models/pizzeria.glb, binds live textures, animations & hitboxes
│   │       ├── materials.ts           # Dynamic 2D canvas textures (chalkboard, LED, checklist, posters)
│   │       └── raycaster.ts           # rAF-throttled hover & click station interaction
│   ├── middleware.ts                  # Route protection for /dashboard and private /api/* routes
│   └── pages/
│       ├── index.astro                # 3D Pizzeria Portfolio experience
│       ├── login.astro                # Secret tearable parchment login page
│       ├── dashboard.astro            # Read-only Dual-Server Homelab Telemetry Dashboard
│       └── api/                       # Server-side proxy endpoints (truenas, proxmox, wazuh, etc.)
├── Dockerfile                         # Multi-stage Node 20 Alpine production container
├── docker-compose.yml                 # Container orchestration & runtime environment config
└── astro.config.mjs                   # Astro SSR configuration (@astrojs/node standalone)
```

---

## ⚙️ Environment Variables

Configure these in `.env` (local) or via Portainer / `docker-compose.yml` (`environment:`) in production:

| Variable | Description |
|---|---|
| `AUTH_USERNAME` | Admin username for `/login` |
| `AUTH_PASSWORD` | Admin password for `/login` |
| `AUTH_SECRET` | 32+ character secret for signing session tokens |
| `TRUENAS_URL` / `TRUENAS_API_KEY` | TrueNAS SCALE API endpoint & Bearer key (Server 01) |
| `PROXMOX_URL` / `PROXMOX_TOKEN_ID` / `PROXMOX_TOKEN_SECRET` | Proxmox VE 9 API endpoint & token (Server 02 `pve01`) |
| `PORTAINER_URL` / `PORTAINER_API_KEY` | Portainer API endpoint & key (`docker1` containers & NPM/CrowdSec logs) |
| `JELLYFIN_URL` / `JELLYFIN_API_KEY` | Jellyfin media server URL & API key |
| `QBITTORRENT_URL` / `QBITTORRENT_USERNAME` / `QBITTORRENT_PASSWORD` | qBittorrent WebUI credentials |
| `SONARR_URL` / `SONARR_API_KEY` | Sonarr API v3 URL & key |
| `RADARR_URL` / `RADARR_API_KEY` | Radarr API v3 URL & key |
| `JELLYSEERR_URL` / `JELLYSEERR_API_KEY` | Jellyseerr API URL & key |
| `ADGUARD_URL` / `ADGUARD_USERNAME` / `ADGUARD_PASSWORD` | AdGuard Home URL & credentials |

---

## 🛠️ Local Development

```bash
# Install dependencies
npm install

# Start development server at http://localhost:4321
npm run dev

# Build production bundle
npm run build
```

## License

MIT
