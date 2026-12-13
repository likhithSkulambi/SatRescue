import { useEffect, useRef, useState } from "react";
import * as THREE from "three";

/** Optional Three.js 3D Satellite, Earth, Coverage Cone & Subscriber Link Visualizer. */
export function SatelliteOrbit3D({ satellite, subscribers = [] }) {
  const mountRef = useRef(null);
  const [webglError, setWebglError] = useState(false);

  useEffect(() => {
    const container = mountRef.current;
    if (!container || !satellite) return;

    let renderer;
    let animId;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      setWebglError(true);
      return;
    }

    const width = container.clientWidth || 480;
    const height = 320;
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 100);
    camera.position.set(0, 2.2, 5.2);
    camera.lookAt(0, 0, 0);

    // Lighting
    scene.add(new THREE.AmbientLight(0xffffff, 0.7));
    const dirLight = new THREE.DirectionalLight(0x38bdf8, 1.3);
    dirLight.position.set(5, 4, 6);
    scene.add(dirLight);

    const R_EARTH = 1.45;
    // Scaled orbital radius (log-compressed visually so LEO/MEO/GEO all fit gracefully)
    const visualAlt =
      satellite.altitude_km <= 2000
        ? 0.45 + (satellite.altitude_km / 2000) * 0.45
        : satellite.altitude_km <= 15000
        ? 1.15
        : 1.75;
    const R_SAT = R_EARTH + visualAlt;

    const toCartesian = (latDeg, lonDeg, radius) => {
      const phi = THREE.MathUtils.degToRad(90 - latDeg);
      const theta = THREE.MathUtils.degToRad(lonDeg + 180);
      return new THREE.Vector3(
        -radius * Math.sin(phi) * Math.cos(theta),
        radius * Math.cos(phi),
        radius * Math.sin(phi) * Math.sin(theta)
      );
    };

    const globeGroup = new THREE.Group();
    scene.add(globeGroup);

    // Earth sphere + wireframe graticule
    const earthGeom = new THREE.SphereGeometry(R_EARTH, 32, 24);
    const earthMat = new THREE.MeshPhongMaterial({
      color: 0x0f2942,
      emissive: 0x071424,
      shininess: 22,
    });
    globeGroup.add(new THREE.Mesh(earthGeom, earthMat));

    const wireMat = new THREE.MeshBasicMaterial({
      color: 0x1e4e79,
      wireframe: true,
      transparent: true,
      opacity: 0.35,
    });
    globeGroup.add(new THREE.Mesh(new THREE.SphereGeometry(R_EARTH + 0.005, 18, 12), wireMat));

    // Orbit ring tilted by inclination
    const ringGeom = new THREE.RingGeometry(R_SAT - 0.015, R_SAT + 0.015, 72);
    const ringMat = new THREE.MeshBasicMaterial({
      color: 0x22d3ee,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.45,
    });
    const ringMesh = new THREE.Mesh(ringGeom, ringMat);
    ringMesh.rotation.x = THREE.MathUtils.degToRad(90 - satellite.inclination_deg);
    globeGroup.add(ringMesh);

    // Satellite node
    const satPos = toCartesian(satellite.latitude_deg, satellite.longitude_deg, R_SAT);
    const satMesh = new THREE.Mesh(
      new THREE.OctahedronGeometry(0.11),
      new THREE.MeshStandardMaterial({ color: 0x22d3ee, emissive: 0x0891b2 })
    );
    satMesh.position.copy(satPos);
    globeGroup.add(satMesh);

    // Sub-satellite point & nadir beam
    const subPos = toCartesian(satellite.latitude_deg, satellite.longitude_deg, R_EARTH + 0.02);
    const nadirLineGeom = new THREE.BufferGeometry().setFromPoints([satPos, subPos]);
    globeGroup.add(new THREE.Line(nadirLineGeom, new THREE.LineBasicMaterial({ color: 0x38bdf8 })));

    // Subscribers & active links
    subscribers.forEach((sub) => {
      const sp = toCartesian(sub.latitude, sub.longitude, R_EARTH + 0.02);
      const isOk = sub.communication_status === "Reliable" || sub.communication_status === "Marginal";
      const dotColor =
        sub.emergency_status === "SOS Active"
          ? 0xef4444
          : isOk
          ? 0x10b981
          : 0x64748b;
      const dot = new THREE.Mesh(
        new THREE.SphereGeometry(0.032, 8, 8),
        new THREE.MeshBasicMaterial({ color: dotColor })
      );
      dot.position.copy(sp);
      globeGroup.add(dot);

      if (isOk) {
        const lg = new THREE.BufferGeometry().setFromPoints([sp, satPos]);
        globeGroup.add(
          new THREE.Line(
            lg,
            new THREE.LineBasicMaterial({
              color: sub.communication_status === "Reliable" ? 0x10b981 : 0xf59e0b,
              transparent: true,
              opacity: 0.65,
            })
          )
        );
      }
    });

    // Center camera gently toward India longitude (~77 E)
    globeGroup.rotation.y = -THREE.MathUtils.degToRad(77 + 90);

    const animate = () => {
      globeGroup.rotation.y += 0.0025;
      renderer.render(scene, camera);
      animId = requestAnimationFrame(animate);
    };
    animate();

    return () => {
      cancelAnimationFrame(animId);
      renderer.dispose();
    };
  }, [satellite, subscribers]);

  if (webglError) {
    return (
      <div className="h-[320px] rounded-xl border border-navy-700 bg-navy-950 flex flex-col items-center justify-center p-6 text-center text-xs text-slate-400">
        <div className="font-semibold text-cyan-400 mb-1">3D WebGL Context Unavailable</div>
        <p>Using 2D Leaflet / SVG coverage map for visualization. All orbital calculations remain active.</p>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <div ref={mountRef} className="w-full h-[320px] rounded-xl border border-slate-200 dark:border-navy-700 bg-navy-950 overflow-hidden" />
      <p className="text-[11px] text-slate-500 dark:text-slate-400">
        Visual Scale Note: Orbital altitude visually compressed for 3D display; simplified circular Keplerian ground-track motion (distinct from SGP4/SDP4 precision orbital propagation).
      </p>
    </div>
  );
}
