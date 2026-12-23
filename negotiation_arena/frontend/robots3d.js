import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js";

const AGENTS = {
  ALPHA: { accent: 0x3b82f6, glow: 0x38bdf8, x: -3.2 },
  BETA: { accent: 0x8b5cf6, glow: 0xa855f7, x: 0.0 },
  GAMMA: { accent: 0x10b981, glow: 0x34d399, x: 3.2 },
};

export class ArenaRobots3D {
  constructor(canvas) {
    this.canvas = canvas;
    this.robots = {};
    this.platforms = {};
    this.states = { ALPHA: "idle", BETA: "idle", GAMMA: "idle" };
    this.clock = new THREE.Clock();
    this.orb = null;
    this.orbAnim = null;

    try {
      this._init();
      this._animate();
    } catch (err) {
      console.warn("WebGL unavailable:", err);
    }
  }

  _init() {
    const w = this.canvas.clientWidth || 960;
    const h = this.canvas.clientHeight || 340;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(34, w / h, 0.1, 100);
    this.camera.position.set(0, 1.85, 8.8);
    this.camera.lookAt(0, 0.65, 0);

    this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, alpha: true, antialias: true });
    this.renderer.setSize(w, h, false);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

    this.scene.add(new THREE.AmbientLight(0xffffff, 1.2));
    const key = new THREE.DirectionalLight(0xffffff, 1.3);
    key.position.set(4, 8, 6);
    this.scene.add(key);

    for (const [id, cfg] of Object.entries(AGENTS)) {
      this._buildRobot(id, cfg);
    }

    this.orb = new THREE.Mesh(
      new THREE.SphereGeometry(0.16, 18, 18),
      new THREE.MeshBasicMaterial({ color: 0x38bdf8 })
    );
    this.orb.visible = false;
    this.scene.add(this.orb);
  }

  _buildRobot(id, cfg) {
    const root = new THREE.Group();
    root.position.set(cfg.x, 0, 0);

    const base = new THREE.Mesh(
      new THREE.CylinderGeometry(1.1, 1.24, 0.16, 48),
      new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.55, roughness: 0.25 })
    );
    base.position.y = -0.55;
    root.add(base);

    const ringMat = new THREE.MeshBasicMaterial({ color: cfg.glow });
    const ring = new THREE.Mesh(new THREE.TorusGeometry(1.05, 0.035, 16, 64), ringMat);
    ring.rotation.x = Math.PI / 2;
    ring.position.y = -0.46;
    root.add(ring);
    this.platforms[id] = ringMat;

    const body = new THREE.Group();
    body.position.y = 0.2;
    const whiteMat = new THREE.MeshStandardMaterial({ color: 0xf8fafc, metalness: 0.18, roughness: 0.18 });
    const darkMat = new THREE.MeshStandardMaterial({ color: 0x0f172a, metalness: 0.4, roughness: 0.25 });
    const eyeMat = new THREE.MeshBasicMaterial({ color: cfg.glow });

    const torso = new THREE.Mesh(new THREE.SphereGeometry(0.55, 32, 24), whiteMat);
    torso.scale.set(1, 1.08, 0.86);
    body.add(torso);

    const head = new THREE.Mesh(new THREE.SphereGeometry(0.68, 32, 24), whiteMat);
    head.scale.set(1.12, 0.94, 0.95);
    head.position.y = 0.96;
    body.add(head);

    const visor = new THREE.Mesh(new THREE.SphereGeometry(0.54, 32, 24), darkMat);
    visor.scale.set(1.08, 0.72, 0.42);
    visor.position.set(0, 0.96, 0.44);
    body.add(visor);

    for (const sx of [-0.2, 0.2]) {
      const eye = new THREE.Mesh(new THREE.TorusGeometry(0.11, 0.032, 12, 24, Math.PI), eyeMat);
      eye.position.set(sx, 0.97, 0.65);
      body.add(eye);
    }

    root.add(body);
    this.scene.add(root);
    this.robots[id] = { body, eyeMat, baseColor: cfg.glow };
  }

  setAgentState(id, state) {
    this.states[id] = state;
    const r = this.robots[id];
    const p = this.platforms[id];
    if (!r || !p) return;
    if (state === "error") { p.color.setHex(0xef4444); r.eyeMat.color.setHex(0xef4444); }
    else if (state === "success") { p.color.setHex(0x22c55e); r.eyeMat.color.setHex(r.baseColor); }
    else { p.color.setHex(r.baseColor); r.eyeMat.color.setHex(r.baseColor); }
  }

  animateTransfer(fromId, toId) {
    if (!this.orb || !AGENTS[fromId] || !AGENTS[toId]) return;
    this.orb.material.color.setHex(AGENTS[fromId].glow);
    this.orb.visible = true;
    this.orbAnim = { startX: AGENTS[fromId].x, endX: AGENTS[toId].x, startTime: performance.now(), duration: 800 };
  }

  _animate() {
    requestAnimationFrame(() => this._animate());
    const t = this.clock.getElapsedTime();
    for (const [id, r] of Object.entries(this.robots)) {
      const phase = id === "ALPHA" ? 0 : id === "BETA" ? 1.5 : 3.0;
      const busy = this.states[id] === "sending" || this.states[id] === "receiving";
      r.body.position.y = 0.2 + Math.sin(t * (busy ? 4.5 : 1.7) + phase) * (busy ? 0.1 : 0.055);
    }
    if (this.orbAnim && this.orb) {
      const p = Math.min((performance.now() - this.orbAnim.startTime) / this.orbAnim.duration, 1);
      this.orb.position.x = this.orbAnim.startX + (this.orbAnim.endX - this.orbAnim.startX) * p;
      this.orb.position.y = 0.85 + Math.sin(p * Math.PI) * 0.55;
      this.orb.position.z = 0.7;
      if (p >= 1) { this.orb.visible = false; this.orbAnim = null; }
    }
    this.renderer.render(this.scene, this.camera);
  }
}
