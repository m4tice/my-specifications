import React, { Suspense, useMemo, useRef, useState } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { Environment, Html, Lightformer, OrbitControls, RoundedBox, useGLTF } from '@react-three/drei';
import * as THREE from 'three';
import {
  AlertTriangle,
  ArrowRight,
  Cable,
  Camera,
  ExternalLink,
  Eye,
  EyeOff,
  Layers,
  ScanSearch,
  ShieldAlert,
  Wind,
  X,
} from 'lucide-react';
import {
  COMPONENTS,
  ComponentId,
  LAYER_META,
  WIRING_CONNECTIONS,
  WiringLayer,
} from '../data/buildData';
import { ComponentPrice } from './ComponentPrice';
import { Airflow3D } from './Airflow3D';
import { CableHarness3D } from './CableHarness3D';
import { ComponentShowcaseModal } from './ComponentShowcaseModal';

type CameraPresetId = 'full' | 'mobo' | 'gpu' | 'psu-shift' | 'top';

interface CameraPreset {
  id: CameraPresetId;
  label: string;
  position: [number, number, number];
  target: [number, number, number];
}

const CAMERA_PRESETS: CameraPreset[] = [
  { id: 'full', label: 'Full Tower', position: [4.6, 2.1, 6.2], target: [0, 0, 0] },
  { id: 'mobo', label: 'Motherboard', position: [-0.2, 0.7, 4.2], target: [-0.2, 0.4, -0.5] },
  { id: 'gpu', label: 'GPU & 12V-2x6', position: [1.8, -0.1, 3.6], target: [-0.1, -0.35, 0.2] },
  {
    id: 'psu-shift',
    label: 'SHIFT PSU (Rear)',
    position: [-2.6, -0.9, -4.6],
    target: [-0.9, -1.45, -0.4],
  },
  { id: 'top', label: 'Top Clearance', position: [0.2, 6.4, 1.4], target: [0, 0, 0] },
];

interface CameraRigProps {
  preset: CameraPreset;
  presetVersion: number;
}

const CameraRig: React.FC<CameraRigProps> = ({ preset, presetVersion }) => {
  const { camera } = useThree();
  const controlsRef = useRef<any>(null);
  const animating = useRef(false);
  const desiredPos = useMemo(() => new THREE.Vector3(...preset.position), [preset]);
  const desiredTarget = useMemo(() => new THREE.Vector3(...preset.target), [preset]);

  React.useEffect(() => {
    animating.current = true;
  }, [presetVersion]);

  useFrame((_, delta) => {
    if (!animating.current) return;
    const step = Math.min(1, delta * 5);
    camera.position.lerp(desiredPos, step);
    if (controlsRef.current) {
      controlsRef.current.target.lerp(desiredTarget, step);
      controlsRef.current.update();
    }
    if (camera.position.distanceTo(desiredPos) < 0.04) {
      animating.current = false;
    }
  });

  return (
    <OrbitControls
      ref={controlsRef}
      enableDamping
      dampingFactor={0.08}
      minDistance={2.2}
      maxDistance={26}
      onStart={() => {
        animating.current = false;
      }}
    />
  );
};

const NOOP_RAYCAST: THREE.Object3D['raycast'] = () => {};

interface Aspect14FanModelProps {
  position: [number, number, number];
  rotation?: [number, number, number];
  scale?: [number, number, number];
  selected?: boolean;
  airflowActive?: boolean;
}

const Aspect14FanModel: React.FC<Aspect14FanModelProps> = ({
  position,
  rotation = [0, 0, 0],
  scale = [1, 1, 1],
  selected = false,
  airflowActive = false,
}) => {
  const { scene } = useGLTF('./models/fans.glb');
  const cloned = useMemo(() => scene.clone(true), [scene]);
  const rotor = useMemo(() => cloned.getObjectByName('Aspect14_Rotor'), [cloned]);
  const speedRef = useRef(1.0);

  useFrame((_, delta) => {
    const dt = Math.min(delta, 0.05);
    const targetSpeed = airflowActive ? 2.1 : 1.0;
    speedRef.current += (targetSpeed - speedRef.current) * Math.min(1, dt * 4);
    if (rotor) {
      // Blades pitched to push air +X -> -X (front intake OR rear exhaust) on +X rotation
      rotor.rotation.x += dt * speedRef.current;
    }
  });

  return (
    <group position={position} rotation={rotation} scale={scale}>
      <primitive object={cloned} />
      {selected && (
        <mesh raycast={NOOP_RAYCAST}>
          <boxGeometry args={[0.28, 1.44, 1.44]} />
          <meshBasicMaterial color="#38bdf8" wireframe transparent opacity={0.45} />
        </mesh>
      )}
    </group>
  );
};

useGLTF.preload('./models/fans.glb');

interface MotherboardModelProps {
  selected: boolean;
}

const MotherboardModel: React.FC<MotherboardModelProps> = ({ selected }) => {
  const { scene } = useGLTF('./models/motherboard.glb?v=2');
  const cloned = useMemo(() => scene.clone(true), [scene]);

  return (
    <group>
      <primitive object={cloned} />
      {selected && (
        <mesh position={[0, 0, 0.01]} raycast={NOOP_RAYCAST}>
          <boxGeometry args={[2.46, 3.07, 0.025]} />
          <meshBasicMaterial color="#10b981" wireframe transparent opacity={0.45} />
        </mesh>
      )}
    </group>
  );
};

useGLTF.preload('./models/motherboard.glb?v=2');

interface PsuModelProps {
  selected: boolean;
  airflowActive: boolean;
}

const PsuModel: React.FC<PsuModelProps> = ({ selected, airflowActive }) => {
  const { scene } = useGLTF('./models/psu.glb?v=2');
  const cloned = useMemo(() => scene.clone(true), [scene]);
  const fanParts = useMemo(
    () =>
      ['PSU_Fan_Blades', 'PSU_Fan_Hub', 'PSU_Fan_Hub_Sail']
        .map((n) => cloned.getObjectByName(n))
        .filter((o): o is THREE.Object3D => Boolean(o)),
    [cloned]
  );
  const speedRef = useRef(0.9);

  useFrame((_, delta) => {
    const dt = Math.min(delta, 0.05);
    const target = airflowActive ? 1.8 : 0.9;
    speedRef.current += (target - speedRef.current) * Math.min(1, dt * 4);
    for (const part of fanParts) {
      // Bottom 140mm FDB blades pitched to pull floor air UP (-Y -> +Y) on -Y rotation
      part.rotation.y -= dt * speedRef.current;
    }
  });

  return (
    <group>
      <primitive object={cloned} />
      {selected && (
        <mesh raycast={NOOP_RAYCAST}>
          <boxGeometry args={[1.64, 0.90, 1.54]} />
          <meshBasicMaterial color="#ef4444" wireframe transparent opacity={0.45} />
        </mesh>
      )}
    </group>
  );
};

useGLTF.preload('./models/psu.glb?v=2');

interface GpuModelProps {
  selected: boolean;
  airflowActive: boolean;
}

const GpuModel: React.FC<GpuModelProps> = ({ selected, airflowActive }) => {
  const { scene } = useGLTF('./models/gpu.glb?v=2');
  const cloned = useMemo(() => scene.clone(true), [scene]);
  const rotors = useMemo(
    () =>
      ['GPU_Fan1_Rotor', 'GPU_Fan2_Rotor', 'GPU_Fan3_Rotor']
        .map((n) => cloned.getObjectByName(n))
        .filter((o): o is THREE.Object3D => Boolean(o)),
    [cloned]
  );
  const speedRef = useRef(1.1);

  useFrame((_, delta) => {
    const dt = Math.min(delta, 0.05);
    const target = airflowActive ? 2.4 : 1.1;
    speedRef.current += (target - speedRef.current) * Math.min(1, dt * 4);
    for (const rotor of rotors) {
      // MSI STORMFORCE blades pitched to pull cool air UP (-Y -> +Y) into heatsink & flow-through vent on -Y rotation
      rotor.rotation.y -= dt * speedRef.current;
    }
  });

  return (
    <group>
      <primitive object={cloned} />
      {selected && (
        <mesh raycast={NOOP_RAYCAST}>
          <boxGeometry args={[3.42, 0.54, 1.44]} />
          <meshBasicMaterial color="#84cc16" wireframe transparent opacity={0.45} />
        </mesh>
      )}
    </group>
  );
};

useGLTF.preload('./models/gpu.glb?v=2');

interface CaseModelProps {
  selected: boolean;
  transparentCase: boolean;
}

const CaseChassisModel: React.FC<CaseModelProps> = ({ selected, transparentCase }) => {
  const { scene } = useGLTF('./models/case.glb');
  const cloned = useMemo(() => scene.clone(true), [scene]);

  const origMaterials = useMemo(() => {
    const map = new Map<THREE.Mesh, THREE.Material | THREE.Material[]>();
    cloned.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        const mesh = obj as THREE.Mesh;
        map.set(mesh, mesh.material);
      }
    });
    return map;
  }, [cloned]);

  const ghostMat = useMemo(
    () =>
      new THREE.MeshStandardMaterial({
        color: '#94a3b8',
        transparent: true,
        opacity: 0.13,
        roughness: 0.35,
        metalness: 0.1,
        depthWrite: false,
      }),
    []
  );

  React.useEffect(() => {
    origMaterials.forEach((origMat, mesh) => {
      // Keep top-front I/O ports (USB-A, USB-C, Power Button, Audio Jacks) 100% solid & clickable!
      if (transparentCase && !mesh.name.startsWith('Case_IO_')) {
        mesh.material = ghostMat;
        mesh.raycast = NOOP_RAYCAST;
      } else {
        mesh.material = origMat;
        mesh.raycast = THREE.Mesh.prototype.raycast;
      }
    });
  }, [transparentCase, origMaterials, ghostMat]);

  React.useEffect(() => {
    return () => ghostMat.dispose();
  }, [ghostMat]);

  return (
    <group>
      <primitive object={cloned} />
      {selected && (
        <mesh raycast={NOOP_RAYCAST}>
          <boxGeometry args={[4.52, 4.74, 2.20]} />
          <meshBasicMaterial color="#94a3b8" wireframe transparent opacity={0.35} />
        </mesh>
      )}
    </group>
  );
};

const CaseGlassModel: React.FC = () => {
  const { scene } = useGLTF('./models/case_glass.glb');
  const cloned = useMemo(() => {
    const c = scene.clone(true);
    // Let pointer clicks pass straight through the clear glass window to internal parts & cables
    c.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        obj.raycast = NOOP_RAYCAST;
      }
    });
    return c;
  }, [scene]);
  return <primitive object={cloned} />;
};

const CaseRightModel: React.FC = () => {
  const { scene } = useGLTF('./models/case_right.glb');
  const cloned = useMemo(() => scene.clone(true), [scene]);
  return <primitive object={cloned} />;
};

useGLTF.preload('./models/case.glb');
useGLTF.preload('./models/case_glass.glb');
useGLTF.preload('./models/case_right.glb');

interface CpuModelProps {
  selected: boolean;
}

const CpuModel: React.FC<CpuModelProps> = ({ selected }) => {
  const { scene } = useGLTF('./models/cpu.glb?v=6');
  const cloned = useMemo(() => scene.clone(true), [scene]);
  return (
    <group>
      <primitive object={cloned} />
      {selected && (
        <mesh raycast={NOOP_RAYCAST}>
          <boxGeometry args={[0.44, 0.44, 0.08]} />
          <meshBasicMaterial color="#f97316" wireframe transparent opacity={0.55} />
        </mesh>
      )}
    </group>
  );
};

interface RamModelProps {
  selected: boolean;
}

const RamModel: React.FC<RamModelProps> = ({ selected }) => {
  const { scene } = useGLTF('./models/ram.glb?v=4');
  const cloned = useMemo(() => scene.clone(true), [scene]);
  return (
    <group>
      <primitive object={cloned} />
      {selected && (
        <mesh raycast={NOOP_RAYCAST}>
          <boxGeometry args={[0.30, 1.42, 0.48]} />
          <meshBasicMaterial color="#38bdf8" wireframe transparent opacity={0.45} />
        </mesh>
      )}
    </group>
  );
};

interface CoolerModelProps {
  selected: boolean;
  airflowActive: boolean;
}

const CoolerModel: React.FC<CoolerModelProps> = ({ selected, airflowActive }) => {
  const { scene } = useGLTF('./models/cooler.glb?v=4');
  const cloned = useMemo(() => scene.clone(true), [scene]);
  const rotors = useMemo(
    () =>
      ['Fan_Front_ARGB_Blades', 'Fan_Middle_ARGB_Blades']
        .map((n) => cloned.getObjectByName(n))
        .filter((o): o is THREE.Object3D => Boolean(o)),
    [cloned]
  );
  const speedRef = useRef(1.0);

  useFrame((_, delta) => {
    const dt = Math.min(delta, 0.05);
    const target = airflowActive ? 2.2 : 1.0;
    speedRef.current += (target - speedRef.current) * Math.min(1, dt * 4);
    for (const rotor of rotors) {
      // TL-C12B-S V2 blades pitched to push air front-to-rear (+X -> -X) through both fin towers on +X rotation
      rotor.rotation.x += dt * speedRef.current;
    }
  });

  return (
    <group>
      <primitive object={cloned} />
      {selected && (
        <mesh position={[0.12, 0, 0]} raycast={NOOP_RAYCAST}>
          <boxGeometry args={[1.42, 1.30, 1.58]} />
          <meshBasicMaterial color="#06b6d4" wireframe transparent opacity={0.38} />
        </mesh>
      )}
    </group>
  );
};

useGLTF.preload('./models/cpu.glb?v=6');
useGLTF.preload('./models/ram.glb?v=4');
useGLTF.preload('./models/cooler.glb?v=4');

interface TowerSceneProps {
  selectedId: ComponentId;
  selectedWireId: string | null;
  onSelect: (id: ComponentId) => void;
  onSelectWire: (wireId: string) => void;
  onInspect: (id: ComponentId) => void;
  explode: number;
  showGlass: boolean;
  transparentCase: boolean;
  showAirflow: boolean;
  showLabels: boolean;
  showWires: boolean;
  activeLayers: Record<WiringLayer, boolean>;
  theme: 'dark' | 'light';
}

const TowerScene: React.FC<TowerSceneProps> = ({
  selectedId,
  selectedWireId,
  onSelect,
  onSelectWire,
  onInspect,
  explode,
  showGlass,
  transparentCase,
  showAirflow,
  showLabels,
  showWires,
  activeLayers,
  theme,
}) => {
  const e = explode;
  const isDark = theme === 'dark';

  const activeWire = useMemo(
    () => (selectedWireId ? WIRING_CONNECTIONS.find((w) => w.id === selectedWireId) ?? null : null),
    [selectedWireId]
  );

  const isPartSelected = (id: ComponentId) => {
    if (activeWire) {
      return activeWire.from.componentId === id || activeWire.to.componentId === id;
    }
    return selectedId === id;
  };

  const highlight = (id: ComponentId, base: string) =>
    isPartSelected(id) ? COMPONENTS[id].accentColor : base;

  return (
    <group>
      {/* Studio PBR Lighting & Procedural Reflection Environment (100% offline) */}
      <ambientLight intensity={isDark ? 0.55 : 0.85} />
      <directionalLight position={[6, 8, 6]} intensity={isDark ? 1.35 : 1.45} />
      <directionalLight position={[-6, -2, -5]} intensity={0.65} color="#38bdf8" />
      <pointLight position={[0, 1.5, 2.5]} intensity={0.75} color="#e0f2fe" />
      <Environment resolution={256}>
        <Lightformer form="rect" intensity={2.2} position={[3, 4, 5]} scale={[6, 4, 1]} color="#ffffff" />
        <Lightformer form="rect" intensity={1.4} position={[-5, 2, 3]} scale={[5, 5, 1]} color="#bae6fd" />
        <Lightformer form="rect" intensity={1.0} position={[0, 6, -2]} scale={[8, 3, 1]} color="#f8fafc" />
      </Environment>

      {/* Floor blueprint grid */}
      <gridHelper
        args={[26, 52, isDark ? '#1e3a5f' : '#cbd5e1', isDark ? '#0f2038' : '#e2e8f0']}
        position={[0, -2.4, 0]}
      />

      {/* FRACTAL DESIGN NORTH CHALK WHITE TG CLEAR (Blender GLB — 447 x 215 x 469 mm) */}
      <group
        position={[0, 0, -e * 0.8]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('case');
        }}
        onDoubleClick={(ev) => {
          ev.stopPropagation();
          onInspect('case');
        }}
      >
        <Suspense
          fallback={
            <RoundedBox args={[4.47, 4.69, 2.15]} radius={0.03}>
              <meshStandardMaterial color="#e8edf2" wireframe transparent opacity={0.35} />
            </RoundedBox>
          }
        >
          <CaseChassisModel
            selected={isPartSelected('case')}
            transparentCase={transparentCase}
          />

          {/* Left Clear Tempered Glass Panel (hidden in Transparent Case X-Ray mode) */}
          {showGlass && !transparentCase && (
            <group position={[0, 0, e * 5.55]}>
              <CaseGlassModel />
            </group>
          )}

          {/* Right Solid Chalk White Steel Panel (hidden in Transparent Case X-Ray mode) */}
          {showGlass && !transparentCase && (
            <group position={[0, 0, -e * 3.8]}>
              <CaseRightModel />
            </group>
          )}
        </Suspense>
      </group>

      {/* 2x FRACTAL ASPECT 14 PWM FRONT INTAKE FANS */}
      <group
        position={[1.88 + e * 2.1, 0.25, 0.05 - e * 0.8]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('fans');
        }}
        onDoubleClick={(ev) => {
          ev.stopPropagation();
          onInspect('fans');
        }}
      >
        <Suspense fallback={null}>
          <Aspect14FanModel
            position={[0, 0.73, 0]}
            selected={isPartSelected('fans')}
            airflowActive={showAirflow}
          />
          <Aspect14FanModel
            position={[0, -0.73, 0]}
            selected={isPartSelected('fans')}
            airflowActive={showAirflow}
          />
        </Suspense>
        {showLabels && (
          <Html position={[0.1, 1.62, 0]} center distanceFactor={11}>
            <div className="scene-tag tone-cool">2× Aspect 14</div>
          </Html>
        )}
      </group>

      {/* TEMPORARY KENOO 120MM REAR EXHAUST FAN (Scaled 120mm Aspect 14 placeholder, Molex PATA powered) */}
      <group
        position={[-2.06 - e * 1.4, 1.05, 0.30]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('rear-fan');
        }}
        onDoubleClick={(ev) => {
          ev.stopPropagation();
          onInspect('rear-fan');
        }}
      >
        <Suspense fallback={null}>
          <Aspect14FanModel
            position={[0, 0, 0]}
            scale={[1.0, 0.857, 0.857]}
            selected={isPartSelected('rear-fan')}
            airflowActive={showAirflow}
          />
        </Suspense>
        {showLabels && (
          <Html position={[-0.15, 0.84, 0]} center distanceFactor={11}>
            <div className="scene-tag tone-warm">KENOO 120mm Exhaust (Temp)</div>
          </Html>
        )}
      </group>

      {/* MSI MAG X870E TOMAHAWK WIFI MOTHERBOARD (Blender GLB — 243.84 x 304.8 mm) */}
      <group
        position={[-0.38, 0.36, -0.66 + e * 1.65]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('motherboard');
        }}
        onDoubleClick={(ev) => {
          ev.stopPropagation();
          onInspect('motherboard');
        }}
      >
        <Suspense
          fallback={
            <RoundedBox args={[2.44, 3.05, 0.07]} radius={0.02}>
              <meshStandardMaterial color="#111827" roughness={0.55} metalness={0.35} />
            </RoundedBox>
          }
        >
          <MotherboardModel selected={isPartSelected('motherboard')} />
        </Suspense>

        {showLabels && (
          <Html position={[-1.02, 1.66, 0.12]} center distanceFactor={11}>
            <div className="scene-tag tone-neutral">X870E Tomahawk</div>
          </Html>
        )}
      </group>

      {/* AMD RYZEN 7 9850X3D (Blender GLB — 40 x 40 mm Socket AM5) */}
      <group
        position={[-0.32, 0.98 + e * 0.55, -0.59 + e * 2.65]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('cpu');
        }}
        onDoubleClick={(ev) => {
          ev.stopPropagation();
          onInspect('cpu');
        }}
      >
        <Suspense
          fallback={
            <RoundedBox args={[0.40, 0.40, 0.05]} radius={0.015}>
              <meshStandardMaterial color="#cbd5e1" metalness={0.7} roughness={0.25} />
            </RoundedBox>
          }
        >
          <CpuModel selected={isPartSelected('cpu')} />
        </Suspense>
        {showLabels && e > 0.15 && (
          <Html position={[0, 0.36, 0.1]} center distanceFactor={11}>
            <div className="scene-tag tone-warm">Ryzen 7 9850X3D</div>
          </Html>
        )}
      </group>

      {/* SAMSUNG 970 EVO PLUS 1TB NVME (in M2_1 under Shield Frozr 01.) */}
      <group
        position={[-0.66 - e * 1.15, 0.27 + e * 0.15, -0.52 + e * 2.55]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('ssd');
        }}
        onDoubleClick={(ev) => {
          ev.stopPropagation();
          onInspect('ssd');
        }}
      >
        <RoundedBox args={[0.84, 0.21, 0.04]} radius={0.01}>
          <meshStandardMaterial
            color={highlight('ssd', '#6b21a8')}
            emissive="#a855f7"
            emissiveIntensity={selectedId === 'ssd' ? 0.6 : 0.2}
            roughness={0.35}
          />
        </RoundedBox>
        {showLabels && e > 0.1 && (
          <Html position={[0, 0.24, 0.1]} center distanceFactor={11}>
            <div className="scene-tag tone-neutral">M2_1 • 970 EVO Plus</div>
          </Html>
        )}
      </group>

      {/* APACER AS2280P4 256GB NVME (in M2_4 under Shield Frozr 04.) */}
      <group
        position={[-0.60 - e * 1.15, -0.74 - e * 0.35, -0.54 + e * 2.55]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('ssd2');
        }}
        onDoubleClick={(ev) => {
          ev.stopPropagation();
          onInspect('ssd2');
        }}
      >
        <RoundedBox args={[0.84, 0.20, 0.04]} radius={0.01}>
          <meshStandardMaterial
            color={highlight('ssd2', '#581c87')}
            emissive="#a855f7"
            emissiveIntensity={selectedId === 'ssd2' ? 0.6 : 0.18}
            roughness={0.35}
          />
        </RoundedBox>
        {showLabels && e > 0.1 && (
          <Html position={[0, -0.24, 0.1]} center distanceFactor={11}>
            <div className="scene-tag tone-neutral">M2_4 • AS2280P4</div>
          </Html>
        )}
      </group>

      {/* CORSAIR VENGEANCE RGB DDR5 (Blender GLB — 2x16GB CMH16GX5M1E6000Z36 in DIMMA2 + DIMMB2) */}
      <group
        position={[0.41 + e * 1.45, 0.92 + e * 0.35, -0.44 + e * 2.55]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('ram');
        }}
        onDoubleClick={(ev) => {
          ev.stopPropagation();
          onInspect('ram');
        }}
      >
        <Suspense
          fallback={
            <RoundedBox args={[0.26, 1.38, 0.45]} radius={0.01}>
              <meshStandardMaterial color="#1e293b" roughness={0.35} metalness={0.5} />
            </RoundedBox>
          }
        >
          <RamModel selected={isPartSelected('ram')} />
        </Suspense>
        {showLabels && (
          <Html position={[0.18, 0.90, 0.28]} center distanceFactor={11}>
            <div className="scene-tag tone-cool">32GB DDR5</div>
          </Html>
        )}
      </group>

      {/* THERMALRIGHT PHANTOM SPIRIT 120 SE ARGB (Blender GLB — 135 x 125 x 154 mm) */}
      <group
        position={[-0.32, 0.98 + e * 1.25, 0.18 + e * 3.45]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('cooler');
        }}
        onDoubleClick={(ev) => {
          ev.stopPropagation();
          onInspect('cooler');
        }}
      >
        <Suspense
          fallback={
            <RoundedBox args={[1.25, 1.24, 1.54]} radius={0.03}>
              <meshStandardMaterial color="#94a3b8" metalness={0.78} roughness={0.28} />
            </RoundedBox>
          }
        >
          <CoolerModel selected={isPartSelected('cooler')} airflowActive={showAirflow} />
        </Suspense>
        {showLabels && (
          <Html position={[0.04, 0.94, 0.62]} center distanceFactor={11}>
            <div className="scene-tag tone-cool">Phantom Spirit 120 SE</div>
          </Html>
        )}
      </group>

      {/* MSI GEFORCE RTX 5070 TI 16G GAMING TRIO OC (Blender GLB — 338 x 140 x 50 mm, seated in PCI_E1) */}
      <group
        position={[-0.12 + e * 0.35, -0.18 - e * 1.35, 0.08 + e * 3.55]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('gpu');
        }}
        onDoubleClick={(ev) => {
          ev.stopPropagation();
          onInspect('gpu');
        }}
      >
        <Suspense
          fallback={
            <RoundedBox args={[3.38, 0.5, 1.4]} radius={0.04}>
              <meshStandardMaterial color="#18181b" roughness={0.35} metalness={0.65} />
            </RoundedBox>
          }
        >
          <GpuModel selected={isPartSelected('gpu')} airflowActive={showAirflow} />
        </Suspense>
        {showLabels && (
          <Html position={[-0.02, 0.36, 0.76]} center distanceFactor={11}>
            <div className="scene-tag tone-hot">RTX 5070 Ti</div>
          </Html>
        )}
      </group>

      {/* CORSAIR RM750x SHIFT PSU (Blender GLB — 160 x 150 x 86 mm, Side Type-5 Ports facing -Z) */}
      <group
        position={[-1.18 - e * 1.4, -1.82 - e * 0.35, -0.05 - e * 2.9]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('psu');
        }}
        onDoubleClick={(ev) => {
          ev.stopPropagation();
          onInspect('psu');
        }}
      >
        <Suspense
          fallback={
            <RoundedBox args={[1.6, 0.86, 1.5]} radius={0.03}>
              <meshStandardMaterial color="#18181b" roughness={0.45} metalness={0.4} />
            </RoundedBox>
          }
        >
          <PsuModel selected={isPartSelected('psu')} airflowActive={showAirflow} />
        </Suspense>
        {showLabels && (
          <Html position={[0.0, -0.58, -0.82]} center distanceFactor={11}>
            <div className="scene-tag tone-warm">RM750x SHIFT</div>
          </Html>
        )}
      </group>

      {/* 3D CABLE HARNESS (Blender Master Assembly Harness; hidden on Explode) */}
      {showWires && e <= 0.02 && (
        <Suspense fallback={null}>
          <CableHarness3D
            activeLayers={activeLayers}
            selectedId={selectedId}
            selectedWireId={selectedWireId}
            onSelectWire={onSelectWire}
          />
        </Suspense>
      )}

      {/* 3D PHYSICAL AIRFLOW DEMONSTRATION (hidden on Explode) */}
      {showAirflow && e <= 0.05 && <Airflow3D showLabels={showLabels} />}
    </group>
  );
};

interface Tower3DProps {
  theme: 'dark' | 'light';
}

export const Tower3D: React.FC<Tower3DProps> = ({ theme }) => {
  const [selectedId, setSelectedId] = useState<ComponentId>('psu');
  const [selectedWireId, setSelectedWireId] = useState<string | null>(null);
  const [detailId, setDetailId] = useState<ComponentId | null>(null);
  const [preset, setPreset] = useState<CameraPreset>(CAMERA_PRESETS[0]);
  const [presetVersion, setPresetVersion] = useState<number>(0);
  const [explode, setExplode] = useState<number>(0);
  const [showGlass, setShowGlass] = useState<boolean>(true);
  const [transparentCase, setTransparentCase] = useState<boolean>(false);
  const [showAirflow, setShowAirflow] = useState<boolean>(false);
  const [showLabels, setShowLabels] = useState<boolean>(true);
  const [showWires, setShowWires] = useState<boolean>(true);
  const [activeLayers, setActiveLayers] = useState<Record<WiringLayer, boolean>>({
    power: true,
    cooling: true,
    data: true,
    'front-panel': true,
  });

  const handleSelectComponent = (id: ComponentId) => {
    setSelectedId(id);
    setSelectedWireId(null);
  };

  const handleSelectWire = (wireId: string) => {
    setSelectedWireId((prev) => (prev === wireId ? null : wireId));
  };

  const selectPreset = (p: CameraPreset) => {
    setPreset(p);
    setPresetVersion((v) => v + 1);
  };

  const selectedComp = COMPONENTS[selectedId];
  const selectedWire = selectedWireId
    ? WIRING_CONNECTIONS.find((w) => w.id === selectedWireId) ?? null
    : null;

  return (
    <div className="workspace">
      <section className="stage-panel" aria-label="3D PC Tower Internals Viewer">
        <div className="stage-toolbar">
          <div className="toolbar-group">
            {CAMERA_PRESETS.map((p) => (
              <button
                key={p.id}
                type="button"
                className={`chip ${preset.id === p.id ? 'active' : ''}`}
                onClick={() => selectPreset(p)}
              >
                <Camera size={12} />
                {p.label}
              </button>
            ))}
          </div>

          <div className="toolbar-group">
            <label className="slider-control">
              <Layers size={13} />
              Explode ({Math.round(explode * 100)}%)
              <input
                type="range"
                min={0}
                max={1.5}
                step={0.02}
                value={explode}
                onChange={(e) => setExplode(Number(e.target.value))}
              />
            </label>

            <button
              type="button"
              className={`chip ${showGlass ? 'active' : ''}`}
              onClick={() => setShowGlass((g) => !g)}
            >
              {showGlass ? <Eye size={12} /> : <EyeOff size={12} />}
              Glass
            </button>

            <button
              type="button"
              className={`chip ${transparentCase ? 'active' : ''}`}
              onClick={() => setTransparentCase((t) => !t)}
              title="Make the case cover transparent to inspect cable routing while keeping Front I/O & Fans visible"
            >
              {transparentCase ? <Eye size={12} /> : <EyeOff size={12} />}
              Transparent Case
            </button>

            <button
              type="button"
              className={`chip ${showAirflow ? 'active' : ''}`}
              onClick={() => setShowAirflow((a) => !a)}
              title="Demonstrate physical airflow paths and load-speed fan rotation across all 8 fans"
            >
              <Wind size={12} />
              Airflow
            </button>

            <button
              type="button"
              className={`chip ${showWires ? 'active' : ''}`}
              onClick={() => setShowWires((w) => !w)}
            >
              Cables
            </button>

            <button
              type="button"
              className={`chip ${showLabels ? 'active' : ''}`}
              onClick={() => setShowLabels((l) => !l)}
            >
              Labels
            </button>
          </div>
        </div>

        {/* Layer filter sub-bar for 3D cables */}
        <div
          className="stage-toolbar"
          style={{ padding: '7px 14px', background: 'var(--bg-panel)' }}
        >
          <div className="toolbar-group">
            <span style={{ fontSize: 11.5, color: 'var(--text-muted)', fontWeight: 600 }}>
              3D Cable Layers:
            </span>
            {(Object.keys(LAYER_META) as WiringLayer[]).map((layer) => (
              <button
                key={layer}
                type="button"
                className={`chip ${activeLayers[layer] ? 'active' : ''}`}
                onClick={() =>
                  setActiveLayers((prev) => ({ ...prev, [layer]: !prev[layer] }))
                }
              >
                <span className="dot" style={{ backgroundColor: LAYER_META[layer].color }} />
                {LAYER_META[layer].label}
              </button>
            ))}
          </div>
        </div>

        <div className="canvas-3d-wrap">
          <Canvas camera={{ position: [4.6, 2.1, 6.2], fov: 42 }} dpr={[1, 2]}>
            <color attach="background" args={[theme === 'dark' ? '#08101d' : '#f8fafc']} />
            <CameraRig preset={preset} presetVersion={presetVersion} />
            <TowerScene
              selectedId={selectedId}
              selectedWireId={selectedWireId}
              onSelect={handleSelectComponent}
              onSelectWire={handleSelectWire}
              onInspect={setDetailId}
              explode={explode}
              showGlass={showGlass}
              transparentCase={transparentCase}
              showAirflow={showAirflow}
              showLabels={showLabels && !detailId}
              showWires={showWires}
              activeLayers={activeLayers}
              theme={theme}
            />
          </Canvas>
          {showAirflow && (
            <div
              style={{
                position: 'absolute',
                top: 12,
                left: 12,
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                padding: '6px 11px',
                borderRadius: 8,
                fontSize: 11.5,
                fontWeight: 600,
                background: theme === 'dark' ? 'rgba(8, 16, 29, 0.82)' : 'rgba(255, 255, 255, 0.9)',
                border: '1px solid var(--border)',
                color: 'var(--text)',
                backdropFilter: 'blur(6px)',
                pointerEvents: 'none',
              }}
            >
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                <span className="dot" style={{ backgroundColor: '#38bdf8' }} /> Cool Intake
              </span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                <span className="dot" style={{ backgroundColor: '#f59e0b' }} /> Warming
              </span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                <span className="dot" style={{ backgroundColor: '#ef4444' }} /> Hot Exhaust
              </span>
              <span style={{ opacity: 0.65 }}>| Positive Pressure (9 Active Fans)</span>
            </div>
          )}
          <button
            type="button"
            className="viewport-detail-btn"
            onClick={() => setDetailId(selectedId)}
            title={`Open 3D showroom detail for ${selectedComp.name}`}
          >
            <ScanSearch size={14} />
            View Detail: {selectedComp.shortName}
          </button>
          <div className="viewport-hint">
            Left-drag: Orbit • Right-drag: Pan • Scroll: Zoom • Click: Select • Double-click any 3D part: View Detail
          </div>
        </div>
      </section>

      {/* RIGHT INSPECTOR PANEL */}
      <aside className="inspector-panel">
        {selectedWire && (
          <div className="card" style={{ borderColor: LAYER_META[selectedWire.layer].color }}>
            <div className="card-header">
              <div>
                <h2 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  <Cable size={15} style={{ color: LAYER_META[selectedWire.layer].color }} />
                  {selectedWire.label}
                </h2>
                <p className="card-subtitle">
                  {LAYER_META[selectedWire.layer].label} • {selectedWire.voltage}
                </p>
              </div>
              <button
                type="button"
                className="chip"
                onClick={() => setSelectedWireId(null)}
                title="Close cable details"
              >
                <X size={12} />
              </button>
            </div>

            <div className="kv-list" style={{ marginBottom: 10 }}>
              <div className="kv-row">
                <span className="kv-label">From Component</span>
                <button
                  type="button"
                  className="chip"
                  onClick={() => handleSelectComponent(selectedWire.from.componentId)}
                >
                  {COMPONENTS[selectedWire.from.componentId].shortName}
                </button>
              </div>
              <div className="kv-row">
                <span className="kv-label">From Port</span>
                <span className="kv-value">{selectedWire.from.port}</span>
              </div>
              <div className="kv-row" style={{ justifyContent: 'center', opacity: 0.65 }}>
                <ArrowRight size={13} />
              </div>
              <div className="kv-row">
                <span className="kv-label">To Component</span>
                <button
                  type="button"
                  className="chip"
                  onClick={() => handleSelectComponent(selectedWire.to.componentId)}
                >
                  {COMPONENTS[selectedWire.to.componentId].shortName}
                </button>
              </div>
              <div className="kv-row">
                <span className="kv-label">To Port</span>
                <span className="kv-value">{selectedWire.to.port}</span>
              </div>
              <div className="kv-row">
                <span className="kv-label">Cable Type</span>
                <span className="kv-value">{selectedWire.cableType}</span>
              </div>
              {selectedWire.boxCableNumber && (
                <div className="kv-row">
                  <span className="kv-label">Box Cable #</span>
                  <span className="kv-value">{selectedWire.boxCableNumber}</span>
                </div>
              )}
              {selectedWire.partNumber && (
                <div className="kv-row">
                  <span className="kv-label">Part Number</span>
                  <span className="kv-value" style={{ fontFamily: 'var(--font-mono)' }}>
                    {selectedWire.partNumber}
                  </span>
                </div>
              )}
            </div>

            <div className="callout info" style={{ marginTop: 0, marginBottom: 8 }}>
              <div>{selectedWire.instructions}</div>
            </div>

            {selectedWire.doNotDo && (
              <div className="callout danger" style={{ marginTop: 0 }}>
                <ShieldAlert size={15} />
                <div>{selectedWire.doNotDo}</div>
              </div>
            )}
          </div>
        )}

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">{selectedComp.name}</h2>
              <p className="card-subtitle">{selectedComp.category}</p>
            </div>
            <span className="badge standard">{selectedComp.powerDraw}</span>
          </div>

          <ComponentPrice pricing={selectedComp.pricing} variant="card" />

          {selectedComp.statusNote && (
            <div className="callout warning" style={{ marginTop: 0, marginBottom: 10 }}>
              <AlertTriangle size={15} />
              <div>{selectedComp.statusNote}</div>
            </div>
          )}

          <div className="kv-list">
            <div className="kv-row">
              <span className="kv-label">Dimensions</span>
              <span className="kv-value">{selectedComp.dimensionsMm}</span>
            </div>
            {selectedComp.keySpecs.map((kv) => (
              <div key={kv.label} className="kv-row">
                <span className="kv-label">{kv.label}</span>
                <span className="kv-value">{kv.value}</span>
              </div>
            ))}
          </div>

          {selectedComp.safetyNotes.length > 0 && (
            <div className="callout danger">
              <ShieldAlert size={16} />
              <div>
                <strong>Safety &amp; Wiring:</strong>
                <ul style={{ margin: '4px 0 0', paddingLeft: 16 }}>
                  {selectedComp.safetyNotes.map((n) => (
                    <li key={n}>{n}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          <div style={{ marginTop: 12, display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' }}>
            <button
              type="button"
              className="detail-action-btn"
              onClick={() => setDetailId(selectedId)}
            >
              <ScanSearch size={14} />
              View Detail (3D Showroom)
            </button>
            <a href={selectedComp.manualUrl} target="_blank" rel="noreferrer" style={{ fontSize: 12 }}>
              {selectedComp.manualLabel}{' '}
              <ExternalLink size={12} style={{ verticalAlign: 'middle' }} />
            </a>
          </div>
        </div>

        {/* Quick Component Picker */}
        <div className="card">
          <div className="card-header" style={{ marginBottom: 8 }}>
            <div>
              <h3 className="card-title">Tower Components</h3>
              <p className="card-subtitle">Click to highlight or open 3D showroom detail</p>
            </div>
          </div>
          <div className="wire-list">
            {(Object.keys(COMPONENTS) as ComponentId[]).map((id) => {
              const comp = COMPONENTS[id];
              return (
                <div
                  key={id}
                  className={`wire-item-row ${selectedId === id ? 'selected' : ''}`}
                >
                  <button
                    type="button"
                    className="wire-item-main"
                    onClick={() => handleSelectComponent(id)}
                  >
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
                      <span className="dot" style={{ backgroundColor: comp.accentColor }} />
                      <span>{comp.shortName}</span>
                    </span>
                  </button>
                  <button
                    type="button"
                    className="wire-item-detail-btn"
                    onClick={() => {
                      handleSelectComponent(id);
                      setDetailId(id);
                    }}
                    title={`View ${comp.name} in 3D Showroom`}
                  >
                    <ScanSearch size={12} />
                    View Detail
                  </button>
                </div>
              );
            })}
          </div>
        </div>
      </aside>

      <ComponentShowcaseModal
        componentId={detailId}
        onSelectComponent={(id) => {
          handleSelectComponent(id);
          setDetailId(id);
        }}
        onClose={() => setDetailId(null)}
      />
    </div>
  );
};
