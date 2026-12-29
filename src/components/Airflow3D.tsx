import React, { useEffect, useMemo, useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { Html } from '@react-three/drei';
import * as THREE from 'three';

const NOOP_RAYCAST: THREE.Object3D['raycast'] = () => {};

interface StreamSpec {
  id: string;
  points: [number, number, number][];
  /** Normalized position [0..1] along curve where air begins absorbing heat */
  heatStart: number;
  /** Peak thermal intensity [0..1]: 0 = cool blue, 0.55 = warm amber, 1.0 = hot exhaust orange-red */
  peakHeat: number;
  /** Speed multiplier along curve */
  speed: number;
  /** Number of animated directional air-packet arrows on this streamline */
  particles: number;
}

const STREAMLINES: StreamSpec[] = [
  // =========================================================================
  // 1. UPPER FRONT INTAKE -> RAM -> CPU DUAL-TOWER PUSH-PULL -> REAR 120MM EXHAUST
  // =========================================================================
  {
    id: 'cpu-core-center',
    points: [
      [2.65, 1.02, 0.08],
      [1.88, 1.00, 0.06],
      [1.05, 0.98, 0.12],
      [0.39, 0.98, 0.18],
      [-0.32, 0.98, 0.22],
      [-1.12, 1.02, 0.26],
      [-2.06, 1.05, 0.30], // Pulled straight through rear 120mm KENOO exhaust fan
      [-2.85, 1.06, 0.30],
    ],
    heatStart: 0.42,
    peakHeat: 0.98,
    speed: 0.50,
    particles: 9,
  },
  {
    id: 'cpu-core-upper',
    points: [
      [2.65, 1.32, -0.14],
      [1.88, 1.24, -0.10],
      [1.02, 1.22, -0.02],
      [0.39, 1.22, 0.10],
      [-0.32, 1.22, 0.16],
      [-1.15, 1.24, 0.24],
      [-2.06, 1.28, 0.28], // Upper blade arc of rear 120mm exhaust fan
      [-2.80, 1.32, 0.28],
    ],
    heatStart: 0.44,
    peakHeat: 0.92,
    speed: 0.48,
    particles: 8,
  },
  {
    id: 'cpu-core-lower',
    points: [
      [2.65, 0.72, 0.24],
      [1.88, 0.74, 0.20],
      [1.02, 0.74, 0.24],
      [0.39, 0.76, 0.28],
      [-0.32, 0.78, 0.30],
      [-1.15, 0.82, 0.32],
      [-2.06, 0.84, 0.32], // Lower blade arc of rear 120mm exhaust fan
      [-2.80, 0.84, 0.32],
    ],
    heatStart: 0.42,
    peakHeat: 0.90,
    speed: 0.48,
    particles: 8,
  },
  {
    id: 'cpu-ram-top-exhaust',
    points: [
      [2.65, 1.42, 0.28],
      [1.88, 1.36, 0.22],
      [0.95, 1.36, 0.06],
      [0.35, 1.42, -0.22],
      [-0.35, 1.56, -0.12],
      [-0.95, 1.92, 0.04],
      [-1.25, 2.65, 0.08],
    ],
    heatStart: 0.48,
    peakHeat: 0.74,
    speed: 0.38,
    particles: 7,
  },
  {
    id: 'cpu-vrm-top-exhaust',
    points: [
      [2.65, 1.16, -0.32],
      [1.88, 1.12, -0.28],
      [0.95, 1.12, -0.32],
      [0.25, 1.16, -0.36],
      [-0.55, 1.32, -0.34],
      [-1.35, 1.88, -0.24],
      [-1.65, 2.65, -0.14],
    ],
    heatStart: 0.46,
    peakHeat: 0.80,
    speed: 0.37,
    particles: 7,
  },

  // =========================================================================
  // 2. LOWER FRONT INTAKE -> GPU 3x STORMFORCE (-Y -> +Y) -> FLOW-THROUGH & REAR
  // =========================================================================
  {
    id: 'gpu-fan3-flowthrough',
    points: [
      [2.65, -0.36, 0.10],
      [1.88, -0.44, 0.08],
      [1.22, -0.62, 0.08],
      [0.92, -0.48, 0.08],
      [0.90, -0.12, 0.08],
      [0.86, 0.34, 0.16],
      [0.42, 1.48, 0.44],
      [-0.20, 2.65, 0.38],
    ],
    heatStart: 0.44,
    peakHeat: 0.88,
    speed: 0.40,
    particles: 9,
  },
  {
    id: 'gpu-fan3-flowthrough-inner',
    points: [
      [2.65, -0.62, -0.16],
      [1.88, -0.68, -0.12],
      [1.18, -0.78, -0.06],
      [0.88, -0.50, -0.04],
      [0.88, -0.06, -0.02],
      [0.82, 0.46, 0.04],
      [0.10, 1.72, 0.16],
      [-0.60, 2.65, 0.18],
    ],
    heatStart: 0.46,
    peakHeat: 0.86,
    speed: 0.39,
    particles: 8,
  },
  {
    id: 'gpu-fan2-heatsink-side',
    points: [
      [2.65, -0.52, 0.34],
      [1.88, -0.58, 0.28],
      [0.95, -0.76, 0.24],
      [0.12, -0.76, 0.16],
      [-0.12, -0.46, 0.10],
      [-0.12, -0.14, 0.28],
      [-0.68, 0.26, 0.62],
      [-1.58, 1.38, 0.42],
      [-1.88, 2.65, 0.26],
    ],
    heatStart: 0.50,
    peakHeat: 0.96,
    speed: 0.37,
    particles: 9,
  },
  {
    id: 'gpu-fan1-rear-exhaust',
    points: [
      [2.65, -0.74, 0.06],
      [1.88, -0.78, 0.06],
      [0.85, -0.88, 0.08],
      [-0.35, -0.86, 0.08],
      [-1.14, -0.54, 0.08],
      [-1.18, -0.18, 0.08],
      [-1.82, -0.14, 0.06],
      [-2.62, -0.10, 0.04],
    ],
    heatStart: 0.54,
    peakHeat: 1.0,
    speed: 0.39,
    particles: 9,
  },
  {
    id: 'gpu-fan1-rear-plume',
    points: [
      [2.65, -0.22, -0.28],
      [1.88, -0.28, -0.24],
      [0.72, -0.68, -0.16],
      [-0.55, -0.76, -0.12],
      [-1.16, -0.48, -0.08],
      [-1.24, -0.10, -0.06],
      [-1.88, 0.18, -0.06],
      [-2.60, 0.32, -0.06],
    ],
    heatStart: 0.54,
    peakHeat: 0.94,
    speed: 0.38,
    particles: 8,
  },

  // =========================================================================
  // 3. ISOLATED PSU BOTTOM INTAKE -> RM750x 140mm FAN -> REAR TRI-MESH EXHAUST
  // =========================================================================
  {
    id: 'psu-bottom-center',
    points: [
      [-1.18, -2.72, -0.05],
      [-1.18, -2.26, -0.05],
      [-1.24, -1.86, -0.08],
      [-1.86, -1.82, -0.14],
      [-2.64, -1.82, -0.16],
    ],
    heatStart: 0.42,
    peakHeat: 0.62,
    speed: 0.44,
    particles: 6,
  },
  {
    id: 'psu-bottom-front',
    points: [
      [-0.92, -2.72, 0.20],
      [-0.98, -2.26, 0.14],
      [-1.14, -1.88, 0.04],
      [-1.86, -1.84, -0.06],
      [-2.64, -1.84, -0.08],
    ],
    heatStart: 0.44,
    peakHeat: 0.58,
    speed: 0.42,
    particles: 5,
  },
  {
    id: 'psu-bottom-rear',
    points: [
      [-1.42, -2.72, -0.28],
      [-1.38, -2.26, -0.24],
      [-1.46, -1.86, -0.26],
      [-1.96, -1.82, -0.28],
      [-2.64, -1.82, -0.30],
    ],
    heatStart: 0.44,
    peakHeat: 0.60,
    speed: 0.42,
    particles: 5,
  },
];

const COLOR_COOL = new THREE.Color('#38bdf8');
const COLOR_TEAL = new THREE.Color('#22d3ee');
const COLOR_AMBER = new THREE.Color('#f59e0b');
const COLOR_HOT = new THREE.Color('#ef4444');

function evaluateThermalColor(t: number, heatStart: number, peakHeat: number, out: THREE.Color) {
  if (t <= heatStart) {
    const k = t / Math.max(0.001, heatStart);
    out.copy(COLOR_COOL).lerp(COLOR_TEAL, k * 0.35);
    return;
  }
  const heatFrac = Math.min(1, (t - heatStart) / Math.max(0.001, 1 - heatStart)) * peakHeat;
  if (heatFrac < 0.45) {
    out.copy(COLOR_TEAL).lerp(COLOR_AMBER, heatFrac / 0.45);
  } else {
    out.copy(COLOR_AMBER).lerp(COLOR_HOT, (heatFrac - 0.45) / 0.55);
  }
}

interface BuiltStream {
  spec: StreamSpec;
  curve: THREE.CatmullRomCurve3;
  tubeGeo: THREE.TubeGeometry;
}

interface Airflow3DProps {
  showLabels?: boolean;
}

export const Airflow3D: React.FC<Airflow3DProps> = ({ showLabels = true }) => {
  const builtStreams = useMemo<BuiltStream[]>(() => {
    const tmpColor = new THREE.Color();
    return STREAMLINES.map((spec) => {
      const vecs = spec.points.map(([x, y, z]) => new THREE.Vector3(x, y, z));
      const curve = new THREE.CatmullRomCurve3(vecs, false, 'catmullrom', 0.45);
      const tubularSegments = 56;
      const radialSegments = 6;
      const tubeGeo = new THREE.TubeGeometry(curve, tubularSegments, 0.014, radialSegments, false);

      // Assign smooth cool -> warm -> hot vertex colors along each streamline ribbon
      const posAttr = tubeGeo.attributes.position;
      const colors = new Float32Array(posAttr.count * 3);
      const ringVerts = radialSegments + 1;
      for (let i = 0; i < posAttr.count; i++) {
        const segIdx = Math.floor(i / ringVerts);
        const t = Math.min(1, segIdx / tubularSegments);
        evaluateThermalColor(t, spec.heatStart, spec.peakHeat, tmpColor);
        colors[i * 3] = tmpColor.r;
        colors[i * 3 + 1] = tmpColor.g;
        colors[i * 3 + 2] = tmpColor.b;
      }
      tubeGeo.setAttribute('color', new THREE.BufferAttribute(colors, 3));

      return { spec, curve, tubeGeo };
    });
  }, []);

  const tubeMat = useMemo(
    () =>
      new THREE.MeshBasicMaterial({
        vertexColors: true,
        transparent: true,
        opacity: 0.28,
        depthWrite: false,
      }),
    []
  );

  // Directional aerodynamic air-packet cone pointing along +Y by default
  const arrowGeo = useMemo(() => {
    const geo = new THREE.ConeGeometry(0.044, 0.16, 10, 1);
    return geo;
  }, []);

  const arrowMat = useMemo(
    () =>
      new THREE.MeshBasicMaterial({
        color: '#ffffff',
        transparent: true,
        opacity: 0.92,
        depthWrite: false,
      }),
    []
  );

  const particleMap = useMemo(() => {
    const entries: { streamIdx: number; phase: number; speed: number }[] = [];
    builtStreams.forEach((bs, streamIdx) => {
      for (let p = 0; p < bs.spec.particles; p++) {
        entries.push({
          streamIdx,
          phase: (p + (streamIdx * 0.37) % 1) / bs.spec.particles,
          speed: bs.spec.speed,
        });
      }
    });
    return entries;
  }, [builtStreams]);

  const instRef = useRef<THREE.InstancedMesh>(null);
  const clockRef = useRef(0);

  // Reusable scratch objects to keep useFrame allocation-free
  const scratch = useMemo(
    () => ({
      pos: new THREE.Vector3(),
      tan: new THREE.Vector3(),
      up: new THREE.Vector3(0, 1, 0),
      quat: new THREE.Quaternion(),
      scale: new THREE.Vector3(),
      mat: new THREE.Matrix4(),
      col: new THREE.Color(),
    }),
    []
  );

  useEffect(() => {
    return () => {
      builtStreams.forEach((bs) => bs.tubeGeo.dispose());
      tubeMat.dispose();
      arrowGeo.dispose();
      arrowMat.dispose();
    };
  }, [builtStreams, tubeMat, arrowGeo, arrowMat]);

  useFrame((_, delta) => {
    const mesh = instRef.current;
    if (!mesh) return;
    clockRef.current += Math.min(delta, 0.05);
    const time = clockRef.current;

    for (let i = 0; i < particleMap.length; i++) {
      const p = particleMap[i];
      const bs = builtStreams[p.streamIdx];
      const t = (p.phase + time * p.speed * 0.72) % 1;

      bs.curve.getPointAt(t, scratch.pos);
      bs.curve.getTangentAt(t, scratch.tan).normalize();
      scratch.quat.setFromUnitVectors(scratch.up, scratch.tan);

      // Smooth fade-in at intake and fade-out at exhaust ends
      const edgeScale = Math.min(1, t * 10, (1 - t) * 10);
      scratch.scale.set(edgeScale, edgeScale * 1.15, edgeScale);
      scratch.mat.compose(scratch.pos, scratch.quat, scratch.scale);
      mesh.setMatrixAt(i, scratch.mat);

      evaluateThermalColor(t, bs.spec.heatStart, bs.spec.peakHeat, scratch.col);
      mesh.setColorAt(i, scratch.col);
    }

    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  });

  return (
    <group name="Airflow_Visualization">
      {builtStreams.map((bs) => (
        <mesh
          key={bs.spec.id}
          geometry={bs.tubeGeo}
          material={tubeMat}
          raycast={NOOP_RAYCAST}
        />
      ))}

      <instancedMesh
        ref={instRef}
        args={[arrowGeo, arrowMat, particleMap.length]}
        raycast={NOOP_RAYCAST}
        frustumCulled={false}
      />

      {showLabels && (
        <>
          <Html position={[2.65, 1.55, 0.05]} center distanceFactor={11}>
            <div className="scene-tag tone-cool">Intake • 2×140mm</div>
          </Html>
          <Html position={[-2.62, 1.25, 0.08]} center distanceFactor={11}>
            <div className="scene-tag tone-hot">Rear Exhaust</div>
          </Html>
          <Html position={[-0.75, 2.72, 0.18]} center distanceFactor={11}>
            <div className="scene-tag tone-warm">Top Mesh Exhaust</div>
          </Html>
          <Html position={[-1.18, -2.78, -0.05]} center distanceFactor={11}>
            <div className="scene-tag tone-cool">PSU Intake</div>
          </Html>
        </>
      )}
    </group>
  );
};
