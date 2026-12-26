import React, { Suspense, useMemo, useRef, useState } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { Environment, Html, Lightformer, Line, OrbitControls, RoundedBox, useGLTF } from '@react-three/drei';
import * as THREE from 'three';
import {
  AlertTriangle,
  Camera,
  ExternalLink,
  Eye,
  EyeOff,
  Layers,
  ScanSearch,
  ShieldAlert,
} from 'lucide-react';
import {
  COMPONENTS,
  ComponentId,
  LAYER_META,
  WIRING_CONNECTIONS,
  WiringLayer,
} from '../data/buildData';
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

interface SpinningFanProps {
  position: [number, number, number];
  rotation?: [number, number, number];
  radius?: number;
  color?: string;
  rgbRing?: boolean;
}

const SpinningFan: React.FC<SpinningFanProps> = ({
  position,
  rotation = [0, 0, 0],
  radius = 0.56,
  color = '#1e293b',
  rgbRing = false,
}) => {
  const bladesRef = useRef<THREE.Group>(null);
  useFrame((_, delta) => {
    if (bladesRef.current) {
      bladesRef.current.rotation.z -= delta * 2.8;
    }
  });

  return (
    <group position={position} rotation={rotation}>
      <mesh>
        <torusGeometry args={[radius, 0.06, 12, 32]} />
        <meshStandardMaterial
          color={rgbRing ? '#06b6d4' : color}
          emissive={rgbRing ? '#06b6d4' : '#000000'}
          emissiveIntensity={rgbRing ? 0.55 : 0}
          roughness={0.4}
          metalness={0.2}
        />
      </mesh>
      <group ref={bladesRef}>
        <mesh rotation={[Math.PI / 2, 0, 0]}>
          <cylinderGeometry args={[radius * 0.24, radius * 0.24, 0.08, 16]} />
          <meshStandardMaterial color="#334155" roughness={0.4} />
        </mesh>
        {[0, 1, 2, 3, 4, 5, 6].map((i) => (
          <mesh
            key={i}
            rotation={[0, 0, (i * Math.PI * 2) / 7]}
            position={[
              Math.cos((i * Math.PI * 2) / 7) * radius * 0.52,
              Math.sin((i * Math.PI * 2) / 7) * radius * 0.52,
              0,
            ]}
          >
            <boxGeometry args={[radius * 0.55, 0.11, 0.025]} />
            <meshStandardMaterial
              color={rgbRing ? '#67e8f9' : '#475569'}
              transparent={rgbRing}
              opacity={rgbRing ? 0.85 : 1}
              roughness={0.35}
            />
          </mesh>
        ))}
      </group>
    </group>
  );
};

interface MotherboardModelProps {
  selected: boolean;
}

const MotherboardModel: React.FC<MotherboardModelProps> = ({ selected }) => {
  const { scene } = useGLTF('./models/motherboard.glb');
  const cloned = useMemo(() => scene.clone(true), [scene]);

  return (
    <group>
      <primitive object={cloned} />
      {selected && (
        <mesh position={[0, 0, 0.01]}>
          <boxGeometry args={[2.46, 3.07, 0.025]} />
          <meshBasicMaterial color="#10b981" wireframe transparent opacity={0.45} />
        </mesh>
      )}
    </group>
  );
};

useGLTF.preload('./models/motherboard.glb');

interface PsuModelProps {
  selected: boolean;
}

const PsuModel: React.FC<PsuModelProps> = ({ selected }) => {
  const { scene } = useGLTF('./models/psu.glb');
  const cloned = useMemo(() => scene.clone(true), [scene]);

  return (
    <group>
      <primitive object={cloned} />
      {selected && (
        <mesh>
          <boxGeometry args={[1.64, 0.90, 1.54]} />
          <meshBasicMaterial color="#ef4444" wireframe transparent opacity={0.45} />
        </mesh>
      )}
    </group>
  );
};

useGLTF.preload('./models/psu.glb');

interface GpuModelProps {
  selected: boolean;
}

const GpuModel: React.FC<GpuModelProps> = ({ selected }) => {
  const { scene } = useGLTF('./models/gpu.glb');
  const cloned = useMemo(() => scene.clone(true), [scene]);

  return (
    <group>
      <primitive object={cloned} />
      {selected && (
        <mesh>
          <boxGeometry args={[3.42, 0.54, 1.44]} />
          <meshBasicMaterial color="#84cc16" wireframe transparent opacity={0.45} />
        </mesh>
      )}
    </group>
  );
};

useGLTF.preload('./models/gpu.glb');

interface CaseModelProps {
  selected: boolean;
}

const CaseChassisModel: React.FC<CaseModelProps> = ({ selected }) => {
  const { scene } = useGLTF('./models/case.glb');
  const cloned = useMemo(() => scene.clone(true), [scene]);

  return (
    <group>
      <primitive object={cloned} />
      {selected && (
        <mesh>
          <boxGeometry args={[4.52, 4.74, 2.20]} />
          <meshBasicMaterial color="#94a3b8" wireframe transparent opacity={0.35} />
        </mesh>
      )}
    </group>
  );
};

const CaseGlassModel: React.FC = () => {
  const { scene } = useGLTF('./models/case_glass.glb');
  const cloned = useMemo(() => scene.clone(true), [scene]);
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

interface TowerSceneProps {
  selectedId: ComponentId;
  onSelect: (id: ComponentId) => void;
  onInspect: (id: ComponentId) => void;
  explode: number;
  showGlass: boolean;
  showLabels: boolean;
  showWires: boolean;
  activeLayers: Record<WiringLayer, boolean>;
  theme: 'dark' | 'light';
}

const TowerScene: React.FC<TowerSceneProps> = ({
  selectedId,
  onSelect,
  onInspect,
  explode,
  showGlass,
  showLabels,
  showWires,
  activeLayers,
  theme,
}) => {
  const e = explode;
  const isDark = theme === 'dark';

  const highlight = (id: ComponentId, base: string) =>
    selectedId === id ? COMPONENTS[id].accentColor : base;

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
          <CaseChassisModel selected={selectedId === 'case'} />

          {/* Left Clear Tempered Glass Panel (Toggleable, explodes forward) */}
          {showGlass && (
            <group position={[0, 0, e * 5.55]}>
              <CaseGlassModel />
            </group>
          )}

          {/* Right Solid Chalk White Steel Panel (Toggleable, explodes backward to expose SHIFT PSU & cable channel) */}
          {showGlass && (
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
        <SpinningFan
          position={[0, 0.78, 0]}
          rotation={[0, Math.PI / 2, 0]}
          radius={0.62}
          color={highlight('fans', '#334155')}
        />
        <SpinningFan
          position={[0, -0.68, 0]}
          rotation={[0, Math.PI / 2, 0]}
          radius={0.62}
          color={highlight('fans', '#334155')}
        />
        {showLabels && (
          <Html position={[0.1, 1.55, 0]} center distanceFactor={9}>
            <div className="badge standard">2× Aspect 14 PWM</div>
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
          <MotherboardModel selected={selectedId === 'motherboard'} />
        </Suspense>

        {showLabels && (
          <Html position={[-0.75, 1.65, 0.2]} center distanceFactor={9}>
            <div className="badge standard">MAG X870E Tomahawk</div>
          </Html>
        )}
      </group>

      {/* AMD RYZEN 7 9850X3D (Socket AM5 — aligned to motherboard AM5 at local +0.06, +0.62) */}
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
        <RoundedBox args={[0.40, 0.40, 0.05]} radius={0.015}>
          <meshStandardMaterial
            color={highlight('cpu', '#cbd5e1')}
            emissive="#f97316"
            emissiveIntensity={selectedId === 'cpu' ? 0.55 : 0.12}
            metalness={0.7}
            roughness={0.25}
          />
        </RoundedBox>
        {showLabels && e > 0.15 && (
          <Html position={[0, 0.36, 0.1]} center distanceFactor={9}>
            <div className="badge caution">Ryzen 7 9850X3D (AM5)</div>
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
          <Html position={[0, 0.24, 0.1]} center distanceFactor={9}>
            <div className="badge standard">M2_1 • 970 EVO Plus</div>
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
          <Html position={[0, -0.24, 0.1]} center distanceFactor={9}>
            <div className="badge standard">M2_4 • Apacer AS2280P4</div>
          </Html>
        )}
      </group>

      {/* CORSAIR VENGEANCE RGB DDR5 (2x16GB in DIMMA2 + DIMMB2) */}
      <group
        position={[0.315 + e * 1.45, 0.92 + e * 0.35, -0.44 + e * 2.55]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('ram');
        }}
        onDoubleClick={(ev) => {
          ev.stopPropagation();
          onInspect('ram');
        }}
      >
        {[0, 0.19].map((xOff, i) => (
          <group key={i} position={[xOff, 0, 0]}>
            <RoundedBox args={[0.075, 1.34, 0.38]} radius={0.01}>
              <meshStandardMaterial
                color={selectedId === 'ram' ? '#0284c7' : '#1e293b'}
                roughness={0.35}
                metalness={0.5}
              />
            </RoundedBox>
            {/* Top RGB lightbar */}
            <mesh position={[0, 0, 0.2]}>
              <boxGeometry args={[0.06, 1.3, 0.04]} />
              <meshStandardMaterial
                color="#38bdf8"
                emissive="#38bdf8"
                emissiveIntensity={0.85}
              />
            </mesh>
          </group>
        ))}
        {showLabels && (
          <Html position={[0.1, 0.88, 0.25]} center distanceFactor={9}>
            <div className="badge standard">32GB DDR5 (A2/B2)</div>
          </Html>
        )}
      </group>

      {/* THERMALRIGHT PHANTOM SPIRIT 120 SE ARGB (1.25 x 1.10 x 1.54) */}
      <group
        position={[-0.32, 0.98 + e * 1.25, 0.16 + e * 3.45]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('cooler');
        }}
        onDoubleClick={(ev) => {
          ev.stopPropagation();
          onInspect('cooler');
        }}
      >
        {/* Dual Fin Towers */}
        <RoundedBox args={[0.42, 1.24, 1.36]} radius={0.03} position={[-0.32, 0, 0]}>
          <meshStandardMaterial
            color={highlight('cooler', '#94a3b8')}
            metalness={0.78}
            roughness={0.28}
          />
        </RoundedBox>
        <RoundedBox args={[0.42, 1.24, 1.36]} radius={0.03} position={[0.32, 0, 0]}>
          <meshStandardMaterial
            color={highlight('cooler', '#94a3b8')}
            metalness={0.78}
            roughness={0.28}
          />
        </RoundedBox>
        {/* Front ARGB Fan (shifted slightly +Y for 45mm RAM clearance) */}
        <SpinningFan
          position={[0.62, 0.08, 0]}
          rotation={[0, Math.PI / 2, 0]}
          radius={0.54}
          rgbRing
        />
        {/* Middle ARGB Fan */}
        <SpinningFan
          position={[0, 0, 0]}
          rotation={[0, Math.PI / 2, 0]}
          radius={0.54}
          rgbRing
        />
        {showLabels && (
          <Html position={[0, 0.92, 0.45]} center distanceFactor={9}>
            <div className="badge standard">Phantom Spirit 120 SE</div>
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
          <GpuModel selected={selectedId === 'gpu'} />
        </Suspense>
        {showLabels && (
          <Html position={[-0.02, 0.42, 0.72]} center distanceFactor={9}>
            <div className="badge critical">RTX 5070 Ti • 12V-2x6</div>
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
          <PsuModel selected={selectedId === 'psu'} />
        </Suspense>
        {showLabels && (
          <Html position={[0, -0.62, -0.82]} center distanceFactor={9}>
            <div className="badge critical">RM750x SHIFT (Side Type-5 Ports)</div>
          </Html>
        )}
      </group>

      {/* 3D COLOR-CODED WIRING ROUTES */}
      {showWires &&
        e < 0.35 &&
        WIRING_CONNECTIONS.filter((w) => activeLayers[w.layer]).map((w) => (
          <Line
            key={w.id}
            points={w.points3d}
            color={LAYER_META[w.layer].color}
            lineWidth={w.criticality === 'critical' ? 3 : 2}
            dashed={w.criticality !== 'critical'}
            dashSize={0.12}
            gapSize={0.06}
          />
        ))}
    </group>
  );
};

interface Tower3DProps {
  theme: 'dark' | 'light';
}

export const Tower3D: React.FC<Tower3DProps> = ({ theme }) => {
  const [selectedId, setSelectedId] = useState<ComponentId>('psu');
  const [detailId, setDetailId] = useState<ComponentId | null>(null);
  const [preset, setPreset] = useState<CameraPreset>(CAMERA_PRESETS[0]);
  const [presetVersion, setPresetVersion] = useState<number>(0);
  const [explode, setExplode] = useState<number>(0);
  const [showGlass, setShowGlass] = useState<boolean>(true);
  const [showLabels, setShowLabels] = useState<boolean>(true);
  const [showWires, setShowWires] = useState<boolean>(true);
  const [activeLayers, setActiveLayers] = useState<Record<WiringLayer, boolean>>({
    power: true,
    cooling: true,
    data: true,
    'front-panel': true,
  });

  const selectPreset = (p: CameraPreset) => {
    setPreset(p);
    setPresetVersion((v) => v + 1);
  };

  const selectedComp = COMPONENTS[selectedId];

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
              onSelect={setSelectedId}
              onInspect={setDetailId}
              explode={explode}
              showGlass={showGlass}
              showLabels={showLabels && !detailId}
              showWires={showWires}
              activeLayers={activeLayers}
              theme={theme}
            />
          </Canvas>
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
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">{selectedComp.name}</h2>
              <p className="card-subtitle">{selectedComp.category}</p>
            </div>
            <span className="badge standard">{selectedComp.powerDraw}</span>
          </div>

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
                    onClick={() => setSelectedId(id)}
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
                      setSelectedId(id);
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
        onClose={() => setDetailId(null)}
      />
    </div>
  );
};
