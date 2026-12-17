import * as THREE from 'three';
import {
  createChalkboardManager,
  type ChalkboardManager,
  createOvenFireMaterial,
  createFridgeLedTexture,
  createFridgeTodoListTexture,
  createPizzaBoxTexture,
  createRegisterScreenTexture,
  createReceiptPaperTexture,
  createStorefrontWindowTexture,
  createWallArtBlueprintTexture,
  createWallArtCertificateTexture,
  createWallArtPopArtTexture,
  createSecretCodexTexture
} from './materials';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

export interface InteractiveHitbox {
  mesh: THREE.Mesh;
  station?: 'oven' | 'menu' | 'arcade' | 'register' | 'secret';
  title: string;
  subtitle: string;
  color: string;
  url?: string;
}

/**
 * Configure a THREE.CanvasTexture so its UV orientation & color space match
 * Blender's glTF 2.0 exported UVs (origin top-left, flipY = false).
 */
function prepareGltfCanvasTexture(tex: THREE.CanvasTexture): THREE.CanvasTexture {
  tex.flipY = false;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  tex.needsUpdate = true;
  return tex;
}

/**
 * Generate the glowing dual-tube "HOT SLICES" neon sign canvas texture.
 */
function createHotSlicesNeonTexture(): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 180;
  const ctx = canvas.getContext('2d')!;
  ctx.fillStyle = '#060608';
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  // Outer neon border tube (Amber gold)
  ctx.strokeStyle = '#ff9100';
  ctx.lineWidth = 4;
  ctx.shadowColor = '#ff9100';
  ctx.shadowBlur = 12;
  ctx.strokeRect(16, 16, canvas.width - 32, canvas.height - 32);

  // Inner bright core for border
  ctx.strokeStyle = '#fff3e0';
  ctx.lineWidth = 1.5;
  ctx.shadowBlur = 4;
  ctx.strokeRect(16, 16, canvas.width - 32, canvas.height - 32);

  ctx.textAlign = 'center';

  // Outer Neon Red/Crimson Halo
  ctx.fillStyle = '#ff1744';
  ctx.font = '900 52px Impact, "Arial Black", sans-serif';
  ctx.shadowColor = '#ff1744';
  ctx.shadowBlur = 24;
  ctx.fillText('🍕 HOT SLICES 🍕', canvas.width / 2, 108);

  // Inner White-Hot Neon Core
  ctx.fillStyle = '#ffffff';
  ctx.font = '900 50px Impact, "Arial Black", sans-serif';
  ctx.shadowColor = '#ff5252';
  ctx.shadowBlur = 8;
  ctx.fillText('🍕 HOT SLICES 🍕', canvas.width / 2, 108);

  // Sub-text neon underline
  ctx.shadowBlur = 6;
  ctx.fillStyle = '#ffab40';
  ctx.font = 'bold 15px monospace';
  ctx.fillText('FRESH OUT OF THE OVEN • SERVED ALL DAY', canvas.width / 2, 142);

  return prepareGltfCanvasTexture(new THREE.CanvasTexture(canvas));
}

export class PizzaWorld {
  public scene: THREE.Scene;
  public hitboxes: InteractiveHitbox[] = [];
  public animatedUpdaters: ((time: number, delta: number) => void)[] = [];
  private gltfLoader = new GLTFLoader();
  private onModelLoaded?: () => void;

  // Meshes that can highlight on hover (kept hidden per design)
  public ovenHighlightMesh!: THREE.Mesh;
  public menuHighlightMesh!: THREE.Mesh;
  public arcadeHighlightMesh!: THREE.Mesh;
  public registerHighlightMesh!: THREE.Mesh;
  public chalkboardManager!: ChalkboardManager;
  public fridgeLedMaterial!: THREE.MeshStandardMaterial;

  // Environment lighting references for Cozy / Dark Mode control
  public ambientLight!: THREE.AmbientLight;
  public dirLight!: THREE.DirectionalLight;
  public pendantLights: THREE.PointLight[] = [];
  public fridgeLight!: THREE.PointLight;
  private galleryLight!: THREE.PointLight;
  private boardSpot!: THREE.SpotLight;
  private fireLight!: THREE.PointLight;

  public bookmarkIndicators = new Map<
    string,
    {
      bulbMat: THREE.MeshStandardMaterial;
      haloMat: THREE.MeshBasicMaterial;
      hitbox: InteractiveHitbox;
      hostLabel: string;
    }
  >();

  // Pending telemetry/status caches in case updates arrive before GLB finishes loading
  private pendingFridgeTemp: { tempC: number; tempF: number; statusText: string } | null = null;
  private pendingBookmarkStatus: Record<string, boolean> | null = null;

  constructor(scene: THREE.Scene, onModelLoaded?: () => void) {
    this.scene = scene;
    this.onModelLoaded = onModelLoaded;

    this.initDynamicManagers();
    this.buildInteractiveHitboxes();
    this.buildLighting();
    this.loadBlenderPizzeria();
  }

  private initDynamicManagers() {
    this.ovenHighlightMesh = new THREE.Mesh(
      new THREE.RingGeometry(2.3, 2.45, 32),
      new THREE.MeshBasicMaterial({ visible: false })
    );
    this.ovenHighlightMesh.visible = false;

    this.menuHighlightMesh = new THREE.Mesh(
      new THREE.PlaneGeometry(5.7, 4.5),
      new THREE.MeshBasicMaterial({ visible: false })
    );
    this.menuHighlightMesh.visible = false;

    this.arcadeHighlightMesh = new THREE.Mesh(
      new THREE.RingGeometry(1.5, 1.65, 32),
      new THREE.MeshBasicMaterial({ visible: false })
    );
    this.arcadeHighlightMesh.visible = false;

    this.registerHighlightMesh = new THREE.Mesh(
      new THREE.RingGeometry(1.6, 1.75, 32),
      new THREE.MeshBasicMaterial({ visible: false })
    );
    this.registerHighlightMesh.visible = false;

    // Multi-page 2048x1536 Chalkboard Menu manager
    this.chalkboardManager = createChalkboardManager();
    prepareGltfCanvasTexture(this.chalkboardManager.texture);

    if (typeof window !== 'undefined') {
      window.addEventListener('pizza-chalkboard-page', ((e: CustomEvent) => {
        if (typeof e.detail?.page === 'number') {
          this.chalkboardManager.setPage(e.detail.page);
        }
      }) as EventListener);
    }
  }

  private buildInteractiveHitboxes() {
    const invisibleMat = new THREE.MeshBasicMaterial({ visible: false });

    const addHitbox = (
      size: [number, number, number],
      pos: [number, number, number],
      config: Omit<InteractiveHitbox, 'mesh'>
    ): InteractiveHitbox => {
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(...size), invisibleMat);
      mesh.position.set(...pos);
      this.scene.add(mesh);
      const entry: InteractiveHitbox = { mesh, ...config };
      this.hitboxes.push(entry);
      return entry;
    };

    // 1. Wood-Fired Brick Pizza Oven (Projects)
    addHitbox([4.4, 4.8, 4.4], [-5.5, 2.4, -5.5], {
      station: 'oven',
      title: '🔥 Brick Oven',
      subtitle: 'Projects · Click to inspect',
      color: '#ff4500'
    });

    // 2. Chalkboard Specials Menu (Resume)
    addHitbox([5.7, 4.6, 0.9], [1.5, 5.2, -7.5], {
      station: 'menu',
      title: '📋 Chalkboard Menu',
      subtitle: 'Resume & Skills · Click to view',
      color: '#00e5ff'
    });

    // 3. Walk-In Stainless Fridge (Homelab Ops)
    addHitbox([2.6, 5.4, 2.5], [5.8, 2.7, -5.2], {
      station: 'arcade',
      title: '🧊 Walk-In Fridge',
      subtitle: 'Homelab Ops · Click to inspect',
      color: '#00f0ff'
    });

    // 4. Cashier Counter & POS Register (Contact)
    addHitbox([3.2, 3.4, 2.4], [-3.5, 2.4, 2.1], {
      station: 'register',
      title: '🧾 Cashier Counter',
      subtitle: 'Contact · Click to connect',
      color: '#ffd700'
    });

    // 5. Secret 1924 Sourdough Codex on Left Wall (Tearable Login)
    addHitbox([0.45, 1.8, 1.4], [-7.75, 4.45, -1.2], {
      station: 'secret',
      title: '📜 Sourdough Codex',
      subtitle: 'Secret Recipe · Click to read',
      color: '#f39c12',
      url: '/login'
    });

    // 6. Right Wall Quick-Link Posters (Jellyfin, Jellyseerr, Tools)
    const wallFrames = [
      {
        key: 'jellyfin',
        z: -3.8,
        title: '🎬 Jellyfin Cinema',
        hostLabel: 'jelly.mikey.host',
        subtitle: 'jelly.mikey.host · ● ONLINE',
        color: '#00a4dc',
        url: 'https://jelly.mikey.host'
      },
      {
        key: 'jellyseerr',
        z: -1.2,
        title: '🍿 Jellyseerr Requests',
        hostLabel: 'jellyseerr.mikey.host',
        subtitle: 'jellyseerr.mikey.host · ● ONLINE',
        color: '#a855f7',
        url: 'https://jellyseerr.mikey.host'
      },
      {
        key: 'tools',
        z: 1.4,
        title: '🛠️ Pizzeria Web Tools',
        hostLabel: 'tools.mikey.host',
        subtitle: 'tools.mikey.host · ● ONLINE',
        color: '#10b981',
        url: 'https://tools.mikey.host'
      }
    ];

    wallFrames.forEach((cfg) => {
      const hitbox = addHitbox([0.45, 2.4, 1.8], [7.75, 5.6, cfg.z], {
        title: cfg.title,
        subtitle: cfg.subtitle,
        color: cfg.color,
        url: cfg.url
      });

      const bulbMat = new THREE.MeshStandardMaterial({
        color: 0x66ffaa,
        emissive: 0x00ff66,
        emissiveIntensity: 1.45,
        roughness: 0.18
      });
      const haloMat = new THREE.MeshBasicMaterial({
        color: 0x00ff66,
        transparent: true,
        opacity: 0.24,
        depthWrite: false
      });

      this.bookmarkIndicators.set(cfg.key, {
        bulbMat,
        haloMat,
        hitbox,
        hostLabel: cfg.hostLabel
      });
    });
  }

  private buildLighting() {
    // 1. Cozy, Dimmed Warm Ambient Base Light (easy on the eyes)
    this.ambientLight = new THREE.AmbientLight(0xffdfc2, 0.22);
    this.scene.add(this.ambientLight);

    // 2. Softened Interior Directional Fill
    this.dirLight = new THREE.DirectionalLight(0xffd7a8, 0.34);
    this.dirLight.position.set(6, 13, 9);
    this.dirLight.castShadow = true;
    this.dirLight.shadow.mapSize.width = 1024;
    this.dirLight.shadow.mapSize.height = 1024;
    this.dirLight.shadow.camera.near = 0.5;
    this.dirLight.shadow.camera.far = 35;
    this.dirLight.shadow.camera.left = -10;
    this.dirLight.shadow.camera.right = 10;
    this.dirLight.shadow.camera.top = 10;
    this.dirLight.shadow.camera.bottom = -10;
    this.dirLight.shadow.bias = -0.0008;
    this.scene.add(this.dirLight);

    // 3. Dimmed Warm Overhead Counter Pendant Light
    const counterLampPoint = new THREE.PointLight(0xffa952, 1.15, 11.0, 1.4);
    counterLampPoint.position.set(0, 6.65, 2.0);
    this.scene.add(counterLampPoint);
    this.pendantLights.push(counterLampPoint);

    // 4. Right Wall Gallery Warm Accent Light
    this.galleryLight = new THREE.PointLight(0xffaa42, 0.85, 8.5, 1.5);
    this.galleryLight.position.set(7.0, 6.9, -1.2);
    this.scene.add(this.galleryLight);

    // 5. Chalkboard Gooseneck Gallery Spot Light
    const boardTarget = new THREE.Object3D();
    boardTarget.position.set(1.5, 5.1, -7.85);
    this.scene.add(boardTarget);

    this.boardSpot = new THREE.SpotLight(0xffebd0, 1.95, 9.0, Math.PI / 3, 0.45);
    this.boardSpot.position.set(1.5, 7.6, -7.05);
    this.boardSpot.target = boardTarget;
    this.scene.add(this.boardSpot);

    // 6. Soft Diffused Cool White Lighting for Walk-In Cooler Station (zero paper glare)
    this.fridgeLight = new THREE.PointLight(0xd4e8f2, 0.30, 6.5, 1.9);
    this.fridgeLight.position.set(4.1, 4.3, -3.5);
    this.scene.add(this.fridgeLight);

    // 7. Flickering Wood-Fired Brick Oven Interior Fire Light
    this.fireLight = new THREE.PointLight(0xff5500, 2.6, 9.0, 1.4);
    this.fireLight.position.set(-5.46, 2.92, -5.46);
    this.scene.add(this.fireLight);

    // 8. Left Wall "HOT SLICES" Red Neon Spill Light with subtle flicker
    const redNeonLight = new THREE.PointLight(0xff1744, 1.25, 6.5);
    redNeonLight.position.set(-7.1, 6.8, -3.2);
    this.scene.add(redNeonLight);

    this.animatedUpdaters.push((time) => {
      if (Math.sin(time * 26.0) > 0.98) {
        redNeonLight.intensity = 0.35;
      } else {
        redNeonLight.intensity = 1.25;
      }
      this.fireLight.intensity = 2.4 + Math.sin(time * 14.0) * 0.42 + Math.cos(time * 8.5) * 0.32;
    });
  }

  private loadBlenderPizzeria() {
    this.gltfLoader.load(
      '/models/pizzeria.glb',
      (gltf) => {
        const root = gltf.scene;
        this.scene.add(root);
        root.updateMatrixWorld(true);

        const byName = new Map<string, THREE.Object3D>();
        root.traverse((obj) => {
          if (obj.name) {
            byName.set(obj.name, obj);
          }

          if ((obj as THREE.Mesh).isMesh) {
            const mesh = obj as THREE.Mesh;
            const n = mesh.name;

            const isNoCast =
              n.startsWith('CeilingFan_') ||
              n.includes('Glass') ||
              n.includes('SconceHalo') ||
              n.includes('Wall_') ||
              n === 'Room_Floor' ||
              n === 'Room_Ceiling';

            mesh.castShadow = !isNoCast;
            mesh.receiveShadow =
              !n.includes('Glass') &&
              !n.includes('SconceHalo') &&
              !n.includes('Bulb');

            const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
            for (const m of mats) {
              if (!m) continue;
              if (m.name === 'Mat_DisplayGlass' || m.name === 'Mat_JarGlass') {
                m.transparent = true;
                m.depthWrite = false;
                m.side = THREE.DoubleSide;
              } else if (
                m.name === 'Mat_OvenInnerVault' ||
                m.name === 'Mat_BuntingGreen' ||
                m.name === 'Mat_BuntingWhite' ||
                m.name === 'Mat_BuntingRed'
              ) {
                m.side = THREE.DoubleSide;
              }
            }
          }
        });

        this.wireDynamicSurfacesAndAnimations(byName);

        if (this.pendingFridgeTemp) {
          this.updateFridgeTemperature(
            this.pendingFridgeTemp.tempC,
            this.pendingFridgeTemp.tempF,
            this.pendingFridgeTemp.statusText
          );
        }
        if (this.pendingBookmarkStatus) {
          this.updateBookmarkStatus(this.pendingBookmarkStatus);
        }

        this.onModelLoaded?.();
      },
      undefined,
      (err) => {
        console.error('Failed to load Blender pizzeria scene (/models/pizzeria.glb):', err);
      }
    );
  }

  private wireDynamicSurfacesAndAnimations(byName: Map<string, THREE.Object3D>) {
    const getMesh = (name: string): THREE.Mesh | null => {
      const obj = byName.get(name);
      return obj && (obj as THREE.Mesh).isMesh ? (obj as THREE.Mesh) : null;
    };

    // 1. Animated Ceiling Fan Blades (`CeilingFan_Blades`)
    const fanBlades = byName.get('CeilingFan_Blades');
    if (fanBlades) {
      this.animatedUpdaters.push((_time, delta) => {
        fanBlades.rotation.y += delta * 2.0;
      });
    }

    // 2. Live Oven Fire Shader Planes & Flickering Ember Bed
    const fireOrigin = byName.get('Oven_FireOrigin');
    if (fireOrigin) {
      const fireMat = createOvenFireMaterial();
      const firePlane1 = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 0.90, 16, 16), fireMat);
      const firePlane2 = new THREE.Mesh(new THREE.PlaneGeometry(0.90, 0.85, 16, 16), fireMat);
      firePlane2.rotation.y = Math.PI / 2;
      fireOrigin.add(firePlane1, firePlane2);

      const worldPos = new THREE.Vector3();
      fireOrigin.getWorldPosition(worldPos);
      this.fireLight.position.copy(worldPos);

      this.animatedUpdaters.push((time) => {
        fireMat.uniforms.uTime.value = time;
      });
    }

    const emberMesh = getMesh('Oven_EmberBed');
    if (emberMesh && emberMesh.material instanceof THREE.MeshStandardMaterial) {
      const emberMat = emberMesh.material;
      this.animatedUpdaters.push((time) => {
        emberMat.emissiveIntensity = 1.25 + Math.sin(time * 6.0) * 0.35;
      });
    }

    // 3. Chalkboard Multi-Page Resume Surface (softened emissive for eye comfort)
    const chalkboardMesh = getMesh('Chalkboard_Surface');
    if (chalkboardMesh) {
      chalkboardMesh.material = new THREE.MeshStandardMaterial({
        map: this.chalkboardManager.texture,
        roughness: 0.82,
        metalness: 0.04,
        emissive: new THREE.Color(0xffffff),
        emissiveMap: this.chalkboardManager.texture,
        emissiveIntensity: 0.34
      });
    }

    // 4. Walk-In Fridge Live LED Telemetry & Ruled Homelab Ops Checklist Paper
    const fridgeLedMesh = getMesh('Fridge_LedScreen');
    if (fridgeLedMesh) {
      const ledTex = prepareGltfCanvasTexture(createFridgeLedTexture());
      this.fridgeLedMaterial = new THREE.MeshStandardMaterial({
        map: ledTex,
        roughness: 0.22,
        emissive: new THREE.Color(0x00ffcc),
        emissiveMap: ledTex,
        emissiveIntensity: 0.62
      });
      fridgeLedMesh.material = this.fridgeLedMaterial;
    }

    const todoPaperMesh = getMesh('Fridge_TodoPaper');
    if (todoPaperMesh) {
      const paperTex = prepareGltfCanvasTexture(createFridgeTodoListTexture());
      todoPaperMesh.material = new THREE.MeshStandardMaterial({
        map: paperTex,
        roughness: 0.94,
        metalness: 0.0,
        emissive: new THREE.Color(0xe6e0d2),
        emissiveMap: paperTex,
        emissiveIntensity: 0.14,
        side: THREE.DoubleSide
      });
    }

    // 5. POS Register Customer Touchscreen & Draped Receipt
    const custScreenMesh = getMesh('Register_CustScreen');
    if (custScreenMesh) {
      const custTex = prepareGltfCanvasTexture(createRegisterScreenTexture());
      custScreenMesh.material = new THREE.MeshStandardMaterial({
        map: custTex,
        emissive: new THREE.Color(0xffffff),
        emissiveMap: custTex,
        emissiveIntensity: 0.58,
        roughness: 0.20
      });
    }

    const receiptMesh = getMesh('Register_ReceiptTape');
    if (receiptMesh) {
      const receiptTex = prepareGltfCanvasTexture(createReceiptPaperTexture());
      receiptMesh.material = new THREE.MeshStandardMaterial({
        map: receiptTex,
        roughness: 0.82,
        side: THREE.DoubleSide
      });
    }

    // 6. Four Stacked Pizza Takeout Box Tops (`PizzaBox_Top_0..3`)
    const boxTex = prepareGltfCanvasTexture(createPizzaBoxTexture());
    const boxTopMat = new THREE.MeshStandardMaterial({
      map: boxTex,
      roughness: 0.84
    });
    for (let i = 0; i < 4; i++) {
      const boxTop = getMesh(`PizzaBox_Top_${i}`);
      if (boxTop) {
        boxTop.material = boxTopMat;
      }
    }

    // 7. Right Wall Quick-Link Posters & Live Status Sconce Bulbs
    const posterConfigs: Array<[string, () => THREE.CanvasTexture]> = [
      ['Art_Jellyfin', createWallArtBlueprintTexture],
      ['Art_Jellyseerr', createWallArtCertificateTexture],
      ['Art_Tools', createWallArtPopArtTexture]
    ];
    for (const [meshName, texFactory] of posterConfigs) {
      const mesh = getMesh(meshName);
      if (mesh) {
        const tex = prepareGltfCanvasTexture(texFactory());
        mesh.material = new THREE.MeshStandardMaterial({
          map: tex,
          roughness: 0.52,
          metalness: 0.04,
          emissive: new THREE.Color(0xffffff),
          emissiveMap: tex,
          emissiveIntensity: 0.20
        });
      }
    }

    for (const [key, ind] of this.bookmarkIndicators.entries()) {
      const bulb = getMesh(`SconceBulb_${key}`);
      if (bulb) bulb.material = ind.bulbMat;
      const halo = getMesh(`SconceHalo_${key}`);
      if (halo) halo.material = ind.haloMat;
    }

    // 8. Secret 1924 Sourdough Codex Parchment with gentle pulsing glow
    const codexMesh = getMesh('Secret_CodexParchment');
    if (codexMesh) {
      const codexTex = prepareGltfCanvasTexture(createSecretCodexTexture());
      const parchmentMat = new THREE.MeshStandardMaterial({
        map: codexTex,
        roughness: 0.65,
        metalness: 0.04,
        emissive: new THREE.Color(0xffe2b8),
        emissiveMap: codexTex,
        emissiveIntensity: 0.24
      });
      codexMesh.material = parchmentMat;

      this.animatedUpdaters.push((time) => {
        parchmentMat.emissiveIntensity = 0.22 + Math.sin(time * 2.2) * 0.09;
      });
    }

    // 9. Framed Interior Wooden Entrance Signboard ("MIKEY'S PIZZERIA") above front doors
    const signMesh = getMesh('Storefront_WindowGlass');
    if (signMesh) {
      const signTex = prepareGltfCanvasTexture(createStorefrontWindowTexture());
      signMesh.material = new THREE.MeshStandardMaterial({
        map: signTex,
        roughness: 0.45,
        metalness: 0.08,
        emissive: new THREE.Color(0xffe4b8),
        emissiveMap: signTex,
        emissiveIntensity: 0.16
      });
    }

    // 10. Vibrant "HOT SLICES" Neon Sign Face
    const neonFace = getMesh('Neon_SignFace');
    if (neonFace) {
      const neonTex = createHotSlicesNeonTexture();
      neonFace.material = new THREE.MeshBasicMaterial({ map: neonTex });
    }
  }

  public update(time: number, delta: number) {
    for (const updater of this.animatedUpdaters) {
      updater(time, delta);
    }
  }

  public updateFridgeTemperature(tempC: number, tempF: number, statusText: string = 'COOLING [OK]') {
    this.pendingFridgeTemp = { tempC, tempF, statusText };
    if (!this.fridgeLedMaterial) return;
    const newTex = prepareGltfCanvasTexture(createFridgeLedTexture(tempC, tempF, statusText));
    if (this.fridgeLedMaterial.map) this.fridgeLedMaterial.map.dispose();
    if (this.fridgeLedMaterial.emissiveMap) this.fridgeLedMaterial.emissiveMap.dispose();
    this.fridgeLedMaterial.map = newTex;
    this.fridgeLedMaterial.emissiveMap = newTex;
    this.fridgeLedMaterial.needsUpdate = true;
  }

  public updateBookmarkStatus(status: Record<string, boolean>) {
    this.pendingBookmarkStatus = status;
    for (const [key, isOnline] of Object.entries(status)) {
      const ind = this.bookmarkIndicators.get(key);
      if (!ind) continue;
      if (isOnline) {
        ind.bulbMat.color.setHex(0x66ffaa);
        ind.bulbMat.emissive.setHex(0x00ff66);
        ind.bulbMat.emissiveIntensity = 1.45;
        ind.haloMat.color.setHex(0x00ff66);
        ind.hitbox.subtitle = `${ind.hostLabel} · ● ONLINE`;
      } else {
        ind.bulbMat.color.setHex(0xff8080);
        ind.bulbMat.emissive.setHex(0xff1744);
        ind.bulbMat.emissiveIntensity = 1.65;
        ind.haloMat.color.setHex(0xff1744);
        ind.hitbox.subtitle = `${ind.hostLabel} · ○ OFFLINE`;
      }
    }
  }

  public setDarkMode(isDark: boolean) {
    if (this.ambientLight) {
      this.ambientLight.intensity = isDark ? 0.10 : 0.22;
      this.ambientLight.color.setHex(isDark ? 0xbfc2ff : 0xffdfc2);
    }
    if (this.dirLight) {
      this.dirLight.intensity = isDark ? 0.12 : 0.34;
      this.dirLight.color.setHex(isDark ? 0x8ca8ff : 0xffd7a8);
    }
    for (const lamp of this.pendantLights) {
      lamp.intensity = isDark ? 0.68 : 1.15;
    }
    if (this.fridgeLight) {
      this.fridgeLight.intensity = isDark ? 0.20 : 0.30;
    }
    if (this.galleryLight) {
      this.galleryLight.intensity = isDark ? 0.50 : 0.85;
    }
  }
}
