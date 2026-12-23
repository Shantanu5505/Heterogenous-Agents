import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js";

const AGENT_COLORS = {
  ALPHA: { accent: 0x3b82f6, glow: 0x38bdf8, x: -3.2 },
  BETA: { accent: 0x8b5cf6, glow: 0xa855f7, x: 0.0 },
  GAMMA: { accent: 0x10b981, glow: 0x34d399, x: 3.2 },
};

function makeHologramTexture(type, colorHex) {
  const canvas = document.createElement("canvas");
  canvas.width = 256;
  canvas.height = 170;
  const ctx = canvas.getContext("2d");

  ctx.fillStyle = "rgba(14, 165, 233, 0.18)";
  ctx.strokeStyle = colorHex;
  ctx.lineWidth = 6;
  ctx.beginPath();
  ctx.roundRect(8, 8, 240, 154, 22);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = "#e0f2fe";
  ctx.strokeStyle = "#e0f2fe";

  if (type === "ALPHA") {
    // Bar chart icon
    ctx.fillRect(58, 92, 26, 40);
    ctx.fillRect(100, 62, 26, 70);
    ctx.fillRect(142, 42, 26, 90);
    ctx.fillRect(184, 72, 22, 60);
  } else if (type === "BETA") {
    // Payment card icon
    ctx.lineWidth = 7;
    ctx.strokeRect(52, 44, 152, 86);
    ctx.fillRect(52, 64, 152, 16);
    ctx.fillRect(70, 100, 42, 12);
  } else {
    // Shield check icon
    ctx.lineWidth = 7;
    ctx.beginPath();
    ctx.moveTo(128, 30);
    ctx.lineTo(184, 52);
    ctx.lineTo(184, 92);
    ctx.quadraticCurveTo(184, 130, 128, 146);
    ctx.quadraticCurveTo(72, 130, 72, 92);
    ctx.lineTo(72, 52);
    ctx.closePath();
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(100, 90);
    ctx.lineTo(120, 110);
    ctx.lineTo(158, 68);
    ctx.stroke();
  }

  return new THREE.CanvasTexture(canvas);
}

export class RobotStage3D {
  constructor(canvas) {
    this.canvas = canvas;
    this.robots = {};
    this.platforms = {};
    this.states = { ALPHA: "idle", BETA: "idle", GAMMA: "idle" };
    this.orb = null;
    this.orbAnim = null;
    this.clock = new THREE.Clock();

    try {
      this._initScene();
      this._animate();
    } catch (err) {
      console.warn("WebGL 3D stage fallback:", err);
    }
  }

  _initScene() {
    const width = this.canvas.clientWidth || 960;
    const height = this.canvas.clientHeight || 335;

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(34, width / height, 0.1, 100);
    this.camera.position.set(0, 1.85, 8.8);
    this.camera.lookAt(0, 0.65, 0);

    this.renderer = new THREE.WebGLRenderer({
      canvas: this.canvas,
      alpha: true,
      antialias: true,
    });
    this.renderer.setSize(width, height, false);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

    // Lighting
    this.scene.add(new THREE.AmbientLight(0xffffff, 1.15));
    const keyLight = new THREE.DirectionalLight(0xffffff, 1.35);
    keyLight.position.set(4, 8, 6);
    this.scene.add(keyLight);

    const rimLight = new THREE.DirectionalLight(0x93c5fd, 0.8);
    rimLight.position.set(-5, 4, -4);
    this.scene.add(rimLight);

    for (const [id, cfg] of Object.entries(AGENT_COLORS)) {
      this._buildRobot(id, cfg);
    }

    // Traveling 3D message orb
    const orbGeo = new THREE.SphereGeometry(0.16, 20, 20);
    const orbMat = new THREE.MeshBasicMaterial({ color: 0x38bdf8 });
    this.orb = new THREE.Mesh(orbGeo, orbMat);
    this.orb.visible = false;
    this.scene.add(this.orb);

    window.addEventListener("resize", () => this._onResize());
  }

  _buildRobot(id, cfg) {
    const root = new THREE.Group();
    root.position.set(cfg.x, 0, 0);

    // Futuristic Circular Platform
    const baseMat = new THREE.MeshStandardMaterial({
      color: 0xcbd5e1,
      metalness: 0.55,
      roughness: 0.25,
    });
    const base = new THREE.Mesh(new THREE.CylinderGeometry(1.12, 1.25, 0.16, 48), baseMat);
    base.position.y = -0.55;
    root.add(base);

    const ringMat = new THREE.MeshBasicMaterial({ color: cfg.glow });
    const ring = new THREE.Mesh(new THREE.TorusGeometry(1.06, 0.035, 16, 64), ringMat);
    ring.rotation.x = Math.PI / 2;
    ring.position.y = -0.46;
    root.add(ring);
    this.platforms[id] = ringMat;

    // Articulated Robot Body Group (floats smoothly)
    const bodyGroup = new THREE.Group();
    bodyGroup.position.y = 0.2;

    const whiteMat = new THREE.MeshStandardMaterial({
      color: 0xf8fafc,
      metalness: 0.18,
      roughness: 0.18,
    });
    const darkMat = new THREE.MeshStandardMaterial({
      color: 0x0f172a,
      metalness: 0.4,
      roughness: 0.25,
    });
    const accentMat = new THREE.MeshStandardMaterial({
      color: cfg.accent,
      emissive: cfg.glow,
      emissiveIntensity: 0.35,
      roughness: 0.25,
    });

    // Rounded Torso
    const torso = new THREE.Mesh(new THREE.SphereGeometry(0.56, 32, 24), whiteMat);
    torso.scale.set(1.0, 1.08, 0.86);
    torso.position.y = 0.02;
    bodyGroup.add(torso);

    // Chest Trim
    const chestRing = new THREE.Mesh(new THREE.TorusGeometry(0.42, 0.025, 12, 40), accentMat);
    chestRing.rotation.x = Math.PI / 2;
    chestRing.position.y = 0.2;
    bodyGroup.add(chestRing);

    // Head Helmet
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.68, 36, 28), whiteMat);
    head.scale.set(1.12, 0.94, 0.95);
    head.position.y = 0.96;
    bodyGroup.add(head);

    // Head Crest
    const crest = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.12, 0.34), accentMat);
    crest.position.set(0, 1.58, 0);
    bodyGroup.add(crest);

    // Dark Visor Screen
    const visor = new THREE.Mesh(new THREE.SphereGeometry(0.54, 32, 24), darkMat);
    visor.scale.set(1.08, 0.72, 0.42);
    visor.position.set(0, 0.96, 0.44);
    bodyGroup.add(visor);

    // Glowing Eyes
    const eyeMat = new THREE.MeshBasicMaterial({ color: cfg.glow });
    const leftEye = new THREE.Mesh(new THREE.TorusGeometry(0.11, 0.032, 12, 24, Math.PI), eyeMat);
    leftEye.position.set(-0.2, 0.97, 0.65);
    bodyGroup.add(leftEye);

    const rightEye = new THREE.Mesh(new THREE.TorusGeometry(0.11, 0.032, 12, 24, Math.PI), eyeMat);
    rightEye.position.set(0.2, 0.97, 0.65);
    bodyGroup.add(rightEye);

    // Side Ear-pods
    for (const side of [-1, 1]) {
      const ear = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, 0.12, 24), darkMat);
      ear.rotation.z = Math.PI / 2;
      ear.position.set(side * 0.78, 0.96, 0);
      bodyGroup.add(ear);

      const earRing = new THREE.Mesh(new THREE.TorusGeometry(0.14, 0.025, 10, 24), eyeMat);
      earRing.rotation.y = Math.PI / 2;
      earRing.position.set(side * 0.85, 0.96, 0);
      bodyGroup.add(earRing);
    }

    // Arms + Holographic Tablet
    for (const side of [-1, 1]) {
      const arm = new THREE.Mesh(new THREE.CapsuleGeometry(0.13, 0.34, 12, 16), whiteMat);
      arm.position.set(side * 0.62, 0.14, 0.25);
      arm.rotation.z = side * 0.35;
      arm.rotation.x = -0.65;
      bodyGroup.add(arm);

      const hand = new THREE.Mesh(new THREE.SphereGeometry(0.11, 16, 16), darkMat);
      hand.position.set(side * 0.5, -0.02, 0.54);
      bodyGroup.add(hand);
    }

    const holoHex = "#" + cfg.glow.toString(16).padStart(6, "0");
    const holoTex = makeHologramTexture(id, holoHex);
    const holoMat = new THREE.MeshBasicMaterial({
      map: holoTex,
      transparent: true,
      opacity: 0.92,
      side: THREE.DoubleSide,
    });
    const holo = new THREE.Mesh(new THREE.PlaneGeometry(1.05, 0.68), holoMat);
    holo.position.set(0, 0.1, 0.68);
    bodyGroup.add(holo);

    root.add(bodyGroup);
    this.scene.add(root);
    this.robots[id] = { root, bodyGroup, eyeMat, baseColor: cfg.glow };
  }

  _onResize() {
    if (!this.renderer || !this.camera) return;
    const width = this.canvas.clientWidth || 960;
    const height = this.canvas.clientHeight || 335;
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(width, height, false);
  }

  setAgentState(id, state) {
    this.states[id] = state;
    const robot = this.robots[id];
    const plat = this.platforms[id];
    if (!robot || !plat) return;

    if (state === "error") {
      plat.color.setHex(0xef4444);
      robot.eyeMat.color.setHex(0xef4444);
    } else if (state === "success") {
      plat.color.setHex(0x22c55e);
      robot.eyeMat.color.setHex(robot.baseColor);
    } else {
      plat.color.setHex(robot.baseColor);
      robot.eyeMat.color.setHex(robot.baseColor);
    }
  }

  animateTransfer(fromId, toId) {
    if (!this.orb || !AGENT_COLORS[fromId] || !AGENT_COLORS[toId]) return;
    this.orb.material.color.setHex(AGENT_COLORS[fromId].glow);
    this.orb.visible = true;
    this.orbAnim = {
      startX: AGENT_COLORS[fromId].x,
      endX: AGENT_COLORS[toId].x,
      startTime: performance.now(),
      duration: 850,
    };
  }

  _animate() {
    requestAnimationFrame(() => this._animate());
    const t = this.clock.getElapsedTime();

    for (const [id, r] of Object.entries(this.robots)) {
      const state = this.states[id];
      const phase = id === "ALPHA" ? 0 : id === "BETA" ? 1.5 : 3.0;
      const speed = state === "sending" || state === "receiving" ? 4.5 : 1.7;
      const amp = state === "sending" || state === "receiving" ? 0.1 : 0.055;

      r.bodyGroup.position.y = 0.2 + Math.sin(t * speed + phase) * amp;
      if (state === "sending") {
        r.bodyGroup.rotation.y = Math.sin(t * 5) * 0.14;
      } else if (state === "receiving") {
        r.bodyGroup.rotation.y = -Math.sin(t * 5) * 0.14;
      } else {
        r.bodyGroup.rotation.y = Math.sin(t * 0.6 + phase) * 0.05;
      }
    }

    if (this.orbAnim && this.orb) {
      const p = Math.min((performance.now() - this.orbAnim.startTime) / this.orbAnim.duration, 1);
      this.orb.position.x = this.orbAnim.startX + (this.orbAnim.endX - this.orbAnim.startX) * p;
      this.orb.position.y = 0.85 + Math.sin(p * Math.PI) * 0.55;
      this.orb.position.z = 0.7;
      if (p >= 1) {
        this.orb.visible = false;
        this.orbAnim = null;
      }
    }

    this.renderer.render(this.scene, this.camera);
  }
}
